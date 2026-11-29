"""Manifiesto de versión de datos (alternativa ligera a DVC para datasets sintéticos pequeños).

Calcula SHA-256, número de filas y distribución de clases de cada archivo de datos y un hash
global (`data_version`). El manifiesto se versiona en Git (data/DATA_VERSION.json), se registra
en cada corrida de MLflow y se valida en CI: si alguien cambia los datos sin regenerar el
manifiesto, la prueba de datos falla.

Uso:
    python training/data_manifest.py          # regenera data/DATA_VERSION.json
    python training/data_manifest.py --check  # falla si el manifiesto no coincide
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
MANIFEST = DATA / "DATA_VERSION.json"
TRACKED = [
    "intents_train.csv",
    "intents_test.csv",
    "knowledge_base/nexabank_kb.json",
    "retrieval_eval.json",
    "retrieval_eval_holdout.json",
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def describe(rel: str) -> dict:
    path = DATA / rel
    entry: dict = {"sha256": sha256(path), "bytes": path.stat().st_size}
    if path.suffix == ".csv":
        with path.open(encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        entry["rows"] = len(rows)
        entry["class_counts"] = dict(sorted(Counter(r["label"] for r in rows).items()))
    return entry


def build_manifest() -> dict:
    files = {rel: describe(rel) for rel in TRACKED}
    combined = hashlib.sha256("".join(files[k]["sha256"] for k in TRACKED).encode()).hexdigest()
    return {"data_version": combined[:12], "data_sha256": combined, "files": files,
            "nota": "Datos sintéticos (NexaBank es ficticia), regenerables con training/generate_dataset.py"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Solo verifica; no escribe")
    args = parser.parse_args()
    manifest = build_manifest()
    if args.check:
        current = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}
        if current.get("data_sha256") != manifest["data_sha256"]:
            print("ERROR: los datos cambiaron y data/DATA_VERSION.json no se regeneró", file=sys.stderr)
            return 1
        print(f"OK data_version={manifest['data_version']}")
        return 0
    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Manifiesto escrito: data_version={manifest['data_version']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
