"""Quality gate del modelo: decide si un candidato puede promoverse.

Compara las métricas del candidato (entrenado en CI) contra:
  1. mínimos absolutos de negocio (configs/quality_gate.yaml),
  2. el campeón vigente (métricas versionadas en la rama main), con tolerancia de no regresión,
  3. opcionalmente, los artefactos versionados en el propio commit (reproducibilidad).

Sale con código 1 si alguna regla falla, lo que bloquea el pull request.
Escribe un resumen en Markdown (se publica en el "Job Summary" de GitHub Actions).

Uso:
    python scripts/quality_gate.py --candidate build/candidate/metrics.json \
        --champion build/champion_metrics.json --committed model/artifacts/metrics.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def get(metrics: dict, dotted: str) -> float:
    node = metrics
    for part in dotted.split("."):
        node = node[part]
    return float(node)


def evaluate(candidate: dict, champion: dict | None, committed: dict | None, cfg: dict) -> tuple[bool, list[dict]]:
    rows = []
    for metric, minimum in cfg["absolute_minimums"].items():
        value = get(candidate, metric)
        rows.append({"regla": "mínimo absoluto", "metrica": metric, "candidato": value, "referencia": f">= {minimum}", "ok": value >= minimum})
    if champion is not None:
        tol = cfg["non_regression"]["tolerance"]
        for metric in cfg["non_regression"]["metrics"]:
            value, ref = get(candidate, metric), get(champion, metric)
            rows.append({"regla": "no regresión vs campeón", "metrica": metric, "candidato": value,
                         "referencia": f"{ref} (−{tol})", "ok": value >= ref - tol})
    if committed is not None:
        tol = cfg["reproducibility"]["tolerance"]
        for metric in cfg["non_regression"]["metrics"]:
            value, ref = get(candidate, metric), get(committed, metric)
            rows.append({"regla": "reproducibilidad (artefacto versionado)", "metrica": metric, "candidato": value,
                         "referencia": f"{ref} (±{tol})", "ok": abs(value - ref) <= tol})
    return all(r["ok"] for r in rows), rows


def to_markdown(passed: bool, rows: list[dict]) -> str:
    lines = [f"## Quality gate del modelo: {'✅ APROBADO' if passed else '❌ RECHAZADO'}", "",
             "| Regla | Métrica | Candidato | Referencia | Resultado |", "|---|---|---:|---|---|"]
    lines += [f"| {r['regla']} | `{r['metrica']}` | {r['candidato']:.4f} | {r['referencia']} | {'✅' if r['ok'] else '❌'} |" for r in rows]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Quality gate del modelo ACN")
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--champion", type=Path, help="métricas del modelo vigente en main")
    parser.add_argument("--committed", type=Path, help="métricas versionadas en este commit (reproducibilidad)")
    parser.add_argument("--config", type=Path, default=ROOT / "configs" / "quality_gate.yaml")
    parser.add_argument("--report", type=Path, help="ruta para guardar el reporte JSON")
    args = parser.parse_args()

    load = lambda p: json.loads(p.read_text(encoding="utf-8")) if p and p.exists() else None  # noqa: E731
    cfg = yaml.safe_load(args.config.read_text(encoding="utf-8"))
    passed, rows = evaluate(load(args.candidate), load(args.champion), load(args.committed), cfg)
    md = to_markdown(passed, rows)
    print(md)
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as fh:
            fh.write(md)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps({"aprobado": passed, "reglas": rows}, indent=2, ensure_ascii=False), encoding="utf-8")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
