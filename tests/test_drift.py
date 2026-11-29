"""Pruebas del monitor de drift: PSI y detección en escenarios simulados reproducibles."""

import sys

import numpy as np
import pytest


@pytest.fixture(scope="module")
def drift(root):
    sys.path.insert(0, str(root / "scripts"))
    import drift_report
    import simulate_production_batch

    return drift_report, simulate_production_batch


def test_psi_identico_es_cero(drift):
    dr, _ = drift
    x = np.array([10.0, 20.0, 30.0])
    assert dr.psi(x, x) == pytest.approx(0.0, abs=1e-9)
    assert dr.psi(x, np.array([30.0, 20.0, 10.0])) > dr.PSI_SIGNIFICANT


@pytest.mark.parametrize("scenario,expected", [("estable", "ESTABLE"), ("ola_fraude", "DRIFT")])
def test_escenarios_simulados(drift, tmp_path, scenario, expected):
    dr, sim = drift
    path = tmp_path / f"{scenario}.csv"
    rows = sim.generate(scenario, 400, 2026)
    path.write_text("text,label_simulada\n" + "\n".join(f'"{t}",{lab}' for t, lab in rows) + "\n", encoding="utf-8")
    report = dr.build_report(path, dr.ROOT / "data" / "intents_test.csv")
    assert report["veredicto"] == expected
