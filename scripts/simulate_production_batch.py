"""Genera lotes SIMULADOS de tráfico de producción para ejercitar el monitoreo de drift.

No hay tráfico real (NexaBank es ficticia), así que se simulan dos escenarios reproducibles y
etiquetados como simulación. Los textos se generan con las frases núcleo del conjunto de prueba
(no vistas en entrenamiento), igual que el tráfico real tendría redacciones nuevas:

  estable      -> misma mezcla de motivos que la línea base, redacciones nuevas.
  ola_fraude   -> 30 % de posible fraude + 20 % de aclaraciones, y 25 % de mensajes sobre un
                  producto nuevo ("NexaPay", pagos QR/CoDi) que no existe en los datos de entrenamiento.

Uso: python scripts/simulate_production_batch.py --scenario ola_fraude --n 400 --out build/lote.csv
"""

from __future__ import annotations

import argparse
import csv
import random
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "training"))
from generate_dataset import CORES, render  # noqa: E402

NEW_PRODUCT = [  # vocabulario fuera de distribución: producto lanzado después del entrenamiento
    ("posible_fraude", "Me llegó un cobro por NexaPay con QR que yo no autoricé"),
    ("posible_fraude", "Alguien vinculó mi cuenta a NexaPay sin mi permiso y sacó dinero"),
    ("banca_digital", "No puedo activar NexaPay en mi celular, el QR no lo reconoce"),
    ("transferencias", "Mandé un pago por CoDi y el comercio dice que no le llegó"),
    ("aclaracion_cargo", "El cobro con QR en la tienda me salió doble en NexaPay"),
    ("banca_digital", "La app NexaPay me pide un token que nunca me llega"),
]
MIX = {
    "estable": None,  # uniforme, como la línea base
    "ola_fraude": {"posible_fraude": 0.30, "aclaracion_cargo": 0.20},
}


def test_cores() -> dict[str, list[str]]:
    with (ROOT / "data" / "intents_test.csv").open(encoding="utf-8") as fh:
        ids = {r["core_id"] for r in csv.DictReader(fh)}
    cores = defaultdict(list)
    for cid in sorted(ids):
        label, idx = cid.rsplit(":", 1)
        cores[label].append(CORES[label][int(idx)])
    return cores


def generate(scenario: str, n: int, seed: int) -> list[tuple[str, str]]:
    rng = random.Random(seed)
    cores = test_cores()
    labels = sorted(cores)
    rows = []
    n_new = int(n * 0.25) if scenario == "ola_fraude" else 0
    for _ in range(n_new):
        label, text = rng.choice(NEW_PRODUCT)
        rows.append((render(text, rng), label))
    mix = MIX[scenario]
    rest = [lab for lab in labels if not mix or lab not in mix]
    for _ in range(n - n_new):
        if mix and rng.random() < sum(mix.values()):
            r, acc, label = rng.random() * sum(mix.values()), 0.0, None
            for lab, w in mix.items():
                acc += w
                if r <= acc:
                    label = lab
                    break
        else:
            label = rng.choice(rest)
        rows.append((render(rng.choice(cores[label]), rng), label))
    rng.shuffle(rows)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenario", choices=sorted(MIX), default="estable")
    parser.add_argument("--n", type=int, default=400)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    rows = generate(args.scenario, args.n, args.seed)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        # label_simulada solo existe porque es una simulación: sirve para medir el concept drift a posteriori.
        writer.writerow(["text", "label_simulada"])
        writer.writerows(rows)
    print(f"{args.scenario}: {len(rows)} mensajes -> {args.out}")


if __name__ == "__main__":
    main()
