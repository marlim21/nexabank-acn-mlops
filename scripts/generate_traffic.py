"""Genera tráfico SIMULADO contra un ambiente para poblar métricas, dashboard y auditoría.

Envía mensajes de un CSV (p. ej. data/intents_test.csv o un lote de scripts/simulate_production_batch.py)
y registra decisiones del agente simuladas (aprobada/editada/rechazada) con proporciones configurables.
Uso: python scripts/generate_traffic.py --url http://localhost:8001 --csv data/intents_test.csv --n 300
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import urllib.request


def post(url: str, payload: dict) -> dict:
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True)
    parser.add_argument("--csv", default="data/intents_test.csv")
    parser.add_argument("--n", type=int, default=300)
    parser.add_argument("--aceptacion", type=float, default=0.7)
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()
    rng = random.Random(args.seed)
    with open(args.csv, encoding="utf-8") as fh:
        texts = [r["text"] for r in csv.DictReader(fh)]
    counts = {"aprobada": 0, "editada": 0, "rechazada": 0}
    for i in range(args.n):
        s = post(f"{args.url}/api/v1/suggest", {"mensaje": texts[i % len(texts)]})
        r = rng.random()
        decision = "aprobada" if r < args.aceptacion else "editada" if r < args.aceptacion + (1 - args.aceptacion) / 2 else "rechazada"
        post(f"{args.url}/api/v1/feedback", {"id_sugerencia": s["id_sugerencia"], "decision": decision})
        counts[decision] += 1
    print(json.dumps({"url": args.url, "solicitudes": args.n, "decisiones": counts}, ensure_ascii=False))


if __name__ == "__main__":
    main()
