"""Pruebas de monitoreo y auditoría: endpoint /metrics y bitácora JSON sin datos del cliente."""

import json
import logging


def _metric(text: str, name: str, **labels) -> float:
    total = 0.0
    for line in text.splitlines():
        if line.startswith(name) and all(f'{k}="{v}"' in line for k, v in labels.items()):
            total += float(line.rsplit(" ", 1)[1])
    return total


def test_metrics_expone_formato_prometheus(client):
    r = client.get("/metrics")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/plain")
    for name in ("acn_http_requests_total", "acn_model_loaded", "acn_build_info", "acn_predictions_total"):
        assert name in r.text


def test_metrics_no_aparece_en_openapi(client):
    assert "/metrics" not in client.get("/openapi.json").json()["paths"]


def test_build_info_incluye_versiones(client):
    text = client.get("/metrics").text
    assert _metric(text, "acn_model_loaded") == 1.0
    line = next(ln for ln in text.splitlines() if ln.startswith("acn_build_info{"))
    assert 'model_version="' in line and 'data_version="' in line and 'git_sha="' in line


def test_prediccion_incrementa_contadores(client):
    before = client.get("/metrics").text
    client.post("/api/v1/suggest", json={"mensaje": "Me robaron la tarjeta y veo compras que no hice"})
    after = client.get("/metrics").text
    assert _metric(after, "acn_predictions_total", endpoint="suggest") == _metric(before, "acn_predictions_total", endpoint="suggest") + 1
    assert _metric(after, "acn_http_requests_total", route="/api/v1/suggest", status="200") >= 1


def test_ruta_desconocida_no_dispara_cardinalidad(client):
    client.get("/no-existe-123")
    text = client.get("/metrics").text
    assert "no-existe-123" not in text


def test_auditoria_json_sin_texto_del_cliente(client, caplog):
    secreto = "Mi tarjeta 4152313412345678 fue clonada en Monterrey"
    with caplog.at_level(logging.INFO, logger="acn.audit"):
        d = client.post("/api/v1/suggest", json={"mensaje": secreto}, headers={"X-Request-ID": "audit-test-1"}).json()
        client.post("/api/v1/feedback", json={"id_sugerencia": d["id_sugerencia"], "decision": "editada"})
    events = [json.loads(r.getMessage()) for r in caplog.records if r.name == "acn.audit"]
    emitted = next(e for e in events if e["event"] == "sugerencia_emitida")
    decision = next(e for e in events if e["event"] == "decision_agente")
    assert emitted["request_id"] == "audit-test-1"
    for key in ("model_version", "data_version", "app_version", "git_sha", "intent", "confianza", "fuentes"):
        assert key in emitted
    assert decision["decision"] == "editada" and decision["id_sugerencia"] == d["id_sugerencia"]
    raw = " ".join(r.getMessage() for r in caplog.records)
    assert "4152" not in raw and "Monterrey" not in raw


def test_encabezados_de_trazabilidad(client):
    r = client.post("/api/v1/classify", json={"texto": "Olvidé mi contraseña de la app"})
    assert r.headers["X-ACN-App-Version"] and r.headers["X-ACN-Model-Version"]
    assert r.headers["X-ACN-Model-Version"] == client.get("/api/v1/model/info").json()["version_modelo"]


def test_series_inicializadas_en_cero(client):
    """INC-02: todas las combinaciones conocidas existen desde el arranque (evita cocientes distorsionados)."""
    text = client.get("/metrics").text
    assert 'acn_predictions_total{endpoint="summarize",intent="consulta_saldo",sensitive="false"}' in text
    assert 'acn_feedback_total{decision="rechazada"}' in text
