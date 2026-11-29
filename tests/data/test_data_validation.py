"""Validación automática de datos (se ejecuta en CI antes de entrenar).

Cubre: esquema, nulos, dominio de etiquetas, rangos de longitud, duplicados, etiquetas
contradictorias, balance de clases (sesgo de representación), fuga train/test, integridad de la
base de conocimiento y coincidencia con el manifiesto versionado (data/DATA_VERSION.json).

Los umbrales se fijaron a partir del perfil real de los datos (Fase III, nov-2026):
longitud 27-109 caracteres, 1.75 % de textos duplicados en train, 120 ejemplos por clase.
"""

from __future__ import annotations

import csv
import json
import sys
from collections import Counter

import pytest

from app.services.classifier import INTENT_LABELS_ES, SENSITIVE_INTENTS

EXPECTED_COLUMNS = ["text", "label", "core_id"]
MIN_LEN, MAX_LEN = 10, 500
MAX_DUPLICATE_RATIO = 0.03
MAX_CLASS_IMBALANCE = 1.5  # clase mayor / clase menor
MIN_PER_CLASS_TEST = 20


def _rows(root, name):
    with (root / "data" / name).open(encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        return reader.fieldnames, list(reader)


@pytest.fixture(scope="module", params=["intents_train.csv", "intents_test.csv"])
def dataset(request, root):
    cols, rows = _rows(root, request.param)
    return request.param, cols, rows


def test_esquema(dataset):
    _, cols, rows = dataset
    assert cols == EXPECTED_COLUMNS
    assert rows, "dataset vacío"


def test_sin_nulos_ni_vacios(dataset):
    _, _, rows = dataset
    assert all(r[c] and r[c].strip() for r in rows for c in EXPECTED_COLUMNS)


def test_dominio_de_etiquetas(dataset):
    _, _, rows = dataset
    assert {r["label"] for r in rows} == set(INTENT_LABELS_ES)
    assert SENSITIVE_INTENTS <= {r["label"] for r in rows}


def test_rango_de_longitud(dataset):
    _, _, rows = dataset
    lengths = [len(r["text"]) for r in rows]
    assert MIN_LEN <= min(lengths) and max(lengths) <= MAX_LEN


def test_duplicados_acotados_y_sin_contradicciones(dataset):
    _, _, rows = dataset
    texts = [r["text"].strip().lower() for r in rows]
    dup_ratio = 1 - len(set(texts)) / len(texts)
    assert dup_ratio <= MAX_DUPLICATE_RATIO, f"duplicados {dup_ratio:.2%}"
    labels_by_text: dict[str, set] = {}
    for t, r in zip(texts, rows, strict=True):
        labels_by_text.setdefault(t, set()).add(r["label"])
    assert not [t for t, labs in labels_by_text.items() if len(labs) > 1], "mismo texto con etiquetas distintas"


def test_balance_de_clases(dataset):
    """Sesgo de representación: ninguna categoría (incluidas fraude y queja) queda subrepresentada."""
    name, _, rows = dataset
    counts = Counter(r["label"] for r in rows)
    assert max(counts.values()) / min(counts.values()) <= MAX_CLASS_IMBALANCE
    if "test" in name:
        assert min(counts.values()) >= MIN_PER_CLASS_TEST


def test_sin_fuga_entre_train_y_test(root):
    _, train = _rows(root, "intents_train.csv")
    _, test = _rows(root, "intents_test.csv")
    assert not {r["core_id"] for r in train} & {r["core_id"] for r in test}, "frases núcleo compartidas"
    assert not {r["text"].strip().lower() for r in train} & {r["text"].strip().lower() for r in test}


def test_datos_sin_pii_evidente(dataset):
    """Los datos de entrenamiento no deben contener tarjetas completas ni correos reales."""
    import re

    _, _, rows = dataset
    card = re.compile(r"\b(?:\d[ -]?){15,16}\b")
    email = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
    assert not [r["text"] for r in rows if card.search(r["text"]) or email.search(r["text"])]


def test_base_de_conocimiento_integra(root):
    kb = json.loads((root / "data" / "knowledge_base" / "nexabank_kb.json").read_text(encoding="utf-8"))
    ids = [a["id"] for a in kb["articles"]]
    assert len(ids) == len(set(ids)), "IDs de artículo duplicados"
    assert {a["category"] for a in kb["articles"]} <= set(INTENT_LABELS_ES)
    for name in ("retrieval_eval.json", "retrieval_eval_holdout.json"):
        expected = {q["expected"] for q in json.loads((root / "data" / name).read_text(encoding="utf-8"))["queries"]}
        assert expected <= set(ids), f"{name} referencia artículos inexistentes"


def test_manifiesto_de_datos_vigente(root):
    sys.path.insert(0, str(root / "training"))
    from data_manifest import MANIFEST, build_manifest

    assert MANIFEST.exists(), "falta data/DATA_VERSION.json (python training/data_manifest.py)"
    stored = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert stored["data_sha256"] == build_manifest()["data_sha256"], "datos modificados sin regenerar el manifiesto"
