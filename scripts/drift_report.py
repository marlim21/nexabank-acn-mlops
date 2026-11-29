"""Reporte de drift del ACN: compara un lote "actual" contra la línea base del modelo.

Señales SIN etiquetas (disponibles en producción):
  - PSI de la distribución de motivos predichos (drift de predicción / prior shift).
  - PSI de la longitud de los mensajes (drift de datos de entrada).
  - Tasa de palabras fuera de vocabulario (OOV) del vectorizador (vocabulario nuevo).
  - Confianza media y % de confianza baja (degradación del modelo).
Señal CON etiquetas (cuando el equipo de calidad etiqueta una muestra): accuracy y recall sensible
del lote, para confirmar concept drift.

Línea base = conjunto de prueba independiente (data/intents_test.csv), no el de entrenamiento,
porque la confianza en datos de entrenamiento está inflada.

Umbrales PSI (práctica estándar en riesgo de crédito): < 0.10 estable, 0.10-0.25 moderado, > 0.25 significativo.

Uso:
    python scripts/drift_report.py --current build/lote.csv --out monitoring/reports/drift
    python scripts/drift_report.py --current build/lote.csv --fail-on-drift   # exit 2 si hay drift
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.services.classifier import SENSITIVE_INTENTS  # noqa: E402
from app.services.preprocessing import mask_pii, normalize_text  # noqa: E402

ARTIFACTS = ROOT / "model" / "artifacts"
PSI_MODERATE, PSI_SIGNIFICANT = 0.10, 0.25
OOV_DELTA_WARN = 0.05           # +5 puntos de OOV frente a la línea base
CONF_DROP_WARN = 0.05           # caída de 5 puntos en confianza media
LOW_CONF_DELTA_WARN = 0.10      # +10 puntos en % de confianza baja
LENGTH_BINS = [0, 40, 55, 70, 85, 100, 130, 10_000]
EPS = 1e-4


def psi(expected: np.ndarray, actual: np.ndarray) -> float:
    e = np.clip(expected / expected.sum(), EPS, None)
    a = np.clip(actual / actual.sum(), EPS, None)
    return float(np.sum((a - e) * np.log(a / e)))


def level(value: float) -> str:
    return "significativo" if value > PSI_SIGNIFICANT else "moderado" if value > PSI_MODERATE else "estable"


def read(path: Path) -> tuple[list[str], list[str] | None]:
    with path.open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    label_col = next((c for c in ("label", "label_simulada") if rows and c in rows[0]), None)
    return [r["text"] for r in rows], ([r[label_col] for r in rows] if label_col else None)


def profile(model, classes: list[str], texts: list[str], threshold: float) -> dict:
    masked = [mask_pii(t) for t in texts]
    proba = model.predict_proba(masked)
    pred = np.array(classes)[proba.argmax(axis=1)]
    conf = proba.max(axis=1)
    vocab = model.named_steps["features"].transformer_list[0][1].vocabulary_
    tokens = [tok for t in masked for tok in re.findall(r"\w+", normalize_text(t))]
    counts = Counter(pred)
    return {
        "n": len(texts),
        "pred": pred,
        "intent_counts": np.array([counts.get(c, 0) for c in classes], dtype=float),
        "length_hist": np.histogram([len(t) for t in texts], bins=LENGTH_BINS)[0].astype(float),
        "oov_rate": float(np.mean([tok not in vocab for tok in tokens])) if tokens else 0.0,
        "mean_conf": float(conf.mean()),
        "low_conf_rate": float((conf < threshold).mean()),
        "sensitive_rate": float(np.mean([p in SENSITIVE_INTENTS for p in pred])),
    }


def labelled_quality(pred: np.ndarray, labels: list[str]) -> dict:
    y = np.array(labels)
    st, sp = np.isin(y, list(SENSITIVE_INTENTS)), np.isin(pred, list(SENSITIVE_INTENTS))
    return {"accuracy": round(float((pred == y).mean()), 4),
            "sensitive_recall": round(float((st & sp).sum() / st.sum()), 4) if st.any() else None}


def build_report(current_path: Path, reference_path: Path) -> dict:
    metadata = json.loads((ARTIFACTS / "model_metadata.json").read_text(encoding="utf-8"))
    model = joblib.load(ARTIFACTS / "intent_classifier.joblib")
    classes, threshold = list(model.classes_), float(metadata["confidence_threshold"])
    ref_texts, ref_labels = read(reference_path)
    cur_texts, cur_labels = read(current_path)
    ref, cur = profile(model, classes, ref_texts, threshold), profile(model, classes, cur_texts, threshold)

    psi_intent, psi_length = psi(ref["intent_counts"], cur["intent_counts"]), psi(ref["length_hist"], cur["length_hist"])
    checks = [
        {"señal": "PSI motivos predichos", "linea_base": 0.0, "actual": round(psi_intent, 4), "estado": level(psi_intent)},
        {"señal": "PSI longitud de mensaje", "linea_base": 0.0, "actual": round(psi_length, 4), "estado": level(psi_length)},
        {"señal": "Tasa OOV", "linea_base": round(ref["oov_rate"], 4), "actual": round(cur["oov_rate"], 4),
         "estado": "alerta" if cur["oov_rate"] - ref["oov_rate"] > OOV_DELTA_WARN else "estable"},
        {"señal": "Confianza media", "linea_base": round(ref["mean_conf"], 4), "actual": round(cur["mean_conf"], 4),
         "estado": "alerta" if ref["mean_conf"] - cur["mean_conf"] > CONF_DROP_WARN else "estable"},
        {"señal": "% confianza baja", "linea_base": round(ref["low_conf_rate"], 4), "actual": round(cur["low_conf_rate"], 4),
         "estado": "alerta" if cur["low_conf_rate"] - ref["low_conf_rate"] > LOW_CONF_DELTA_WARN else "estable"},
        {"señal": "% escalamientos (fraude+queja)", "linea_base": round(ref["sensitive_rate"], 4), "actual": round(cur["sensitive_rate"], 4),
         "estado": "informativo"},
    ]
    drift = any(c["estado"] in {"significativo", "alerta"} for c in checks)
    shift = {c: round(float(cur["intent_counts"][i] / cur["n"] - ref["intent_counts"][i] / ref["n"]), 4) for i, c in enumerate(classes)}
    report = {
        "generado": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "lote_actual": str(current_path.relative_to(ROOT) if current_path.is_relative_to(ROOT) else current_path),
        "linea_base": str(reference_path.relative_to(ROOT)),
        "modelo": {"version": metadata.get("model_version"), "data_version": metadata.get("data_version")},
        "n_linea_base": ref["n"], "n_actual": cur["n"],
        "veredicto": "DRIFT" if drift else "ESTABLE",
        "senales": checks,
        "cambio_participacion_por_motivo": dict(sorted(shift.items(), key=lambda kv: -abs(kv[1]))),
    }
    if ref_labels and cur_labels:
        report["calidad_con_etiquetas"] = {"linea_base": labelled_quality(ref["pred"], ref_labels),
                                            "actual": labelled_quality(cur["pred"], cur_labels)}
    return report


def to_markdown(r: dict) -> str:
    icon = {"estable": "🟢", "informativo": "ℹ️", "moderado": "🟡", "alerta": "🔴", "significativo": "🔴"}
    out = [f"# Reporte de drift — {r['veredicto']}", "",
           f"- Generado: {r['generado']}  ·  Modelo v{r['modelo']['version']} (datos {r['modelo']['data_version']})",
           f"- Lote actual: `{r['lote_actual']}` (n={r['n_actual']})  ·  Línea base: `{r['linea_base']}` (n={r['n_linea_base']})", "",
           "| Señal | Línea base | Actual | Estado |", "|---|---:|---:|---|"]
    out += [f"| {c['señal']} | {c['linea_base']} | {c['actual']} | {icon[c['estado']]} {c['estado']} |" for c in r["senales"]]
    out += ["", "**Mayores cambios de participación por motivo (actual − línea base):**", ""]
    out += [f"- `{k}`: {v:+.1%}" for k, v in list(r["cambio_participacion_por_motivo"].items())[:4]]
    if "calidad_con_etiquetas" in r:
        q = r["calidad_con_etiquetas"]
        out += ["", "**Calidad con etiquetas (muestra etiquetada):**", "",
                "| Métrica | Línea base | Actual |", "|---|---:|---:|",
                f"| Accuracy | {q['linea_base']['accuracy']} | {q['actual']['accuracy']} |",
                f"| Recall sensible | {q['linea_base']['sensitive_recall']} | {q['actual']['sensitive_recall']} |"]
    out += ["", "Acción si hay drift: ver runbook RB-04 en docs/operacion.md (validar, etiquetar muestra, reentrenar vía PR)."]
    return "\n".join(out) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Reporte de drift del ACN")
    parser.add_argument("--current", type=Path, required=True)
    parser.add_argument("--reference", type=Path, default=ROOT / "data" / "intents_test.csv")
    parser.add_argument("--out", type=Path, help="prefijo de salida (.json y .md)")
    parser.add_argument("--fail-on-drift", action="store_true")
    args = parser.parse_args()
    report = build_report(args.current.resolve(), args.reference.resolve())
    md = to_markdown(report)
    print(md)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.with_suffix(".json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        args.out.with_suffix(".md").write_text(md, encoding="utf-8")
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as fh:
            fh.write(md)
    return 2 if args.fail_on_drift and report["veredicto"] == "DRIFT" else 0


if __name__ == "__main__":
    sys.exit(main())
