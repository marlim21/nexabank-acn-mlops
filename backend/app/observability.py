"""Observabilidad del ACN: métricas Prometheus y bitácora de auditoría.

Métricas (expuestas en GET /metrics):
  - Operación: solicitudes, latencia, errores, modelo cargado.
  - Modelo: predicciones por motivo, distribución de confianza, confianza baja, escalamientos.
  - Negocio / gobernanza: decisiones del agente (aprobada / editada / rechazada).
  - Versión: acn_build_info con app_version, model_version, data_version y git_sha.

Auditoría: cada inferencia y cada decisión humana se registran como una línea JSON en el logger
"acn.audit" (stdout -> recolector de logs del clúster). NUNCA se registra el texto del cliente,
solo metadatos: quién/qué/cuándo/con qué versión de modelo y datos.
"""

from __future__ import annotations

import contextvars
import json
import logging
from datetime import datetime, timezone

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest

request_id_var: contextvars.ContextVar[str] = contextvars.ContextVar("request_id", default="-")

HTTP_REQUESTS = Counter("acn_http_requests_total", "Solicitudes HTTP", ["method", "route", "status"])
HTTP_LATENCY = Histogram("acn_http_request_duration_seconds", "Latencia de solicitudes HTTP", ["route"],
                         buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5))
MODEL_LOADED = Gauge("acn_model_loaded", "1 si el modelo está cargado y listo")
BUILD_INFO = Gauge("acn_build_info", "Versión desplegada", ["app_version", "model_version", "data_version", "git_sha", "environment"])
PREDICTIONS = Counter("acn_predictions_total", "Predicciones del clasificador", ["endpoint", "intent", "sensitive"])
CONFIDENCE = Histogram("acn_prediction_confidence", "Confianza de la clase predicha", ["endpoint"],
                       buckets=(0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0))
LOW_CONFIDENCE = Counter("acn_low_confidence_total", "Predicciones bajo el umbral de confianza", ["endpoint"])
ESCALATIONS = Counter("acn_escalations_total", "Casos escalados a supervisor (fraude/queja)", ["endpoint"])
RETRIEVAL_EMPTY = Counter("acn_retrieval_empty_total", "Sugerencias sin artículos recuperados")
FEEDBACK = Counter("acn_feedback_total", "Decisiones del agente sobre sugerencias", ["decision"])

audit_logger = logging.getLogger("acn.audit")


def render_metrics() -> tuple[bytes, str]:
    return generate_latest(), CONTENT_TYPE_LATEST


def set_build_info(settings, metadata: dict | None) -> None:
    metadata = metadata or {}
    BUILD_INFO.labels(
        app_version=settings.app_version,
        model_version=metadata.get("model_version", "n/a"),
        data_version=metadata.get("data_version", "n/a"),
        git_sha=settings.git_sha,
        environment=settings.environment,
    ).set(1)
    MODEL_LOADED.set(1 if metadata else 0)


def init_series(intents: list[str], sensitive: set[str]) -> None:
    """Crea en 0 todas las series conocidas. Sin esto, la primera observación de una serie nueva
    se pierde en increase()/rate() de Prometheus y los cocientes salen distorsionados (INC-02)."""
    for endpoint in ("suggest", "classify", "summarize"):
        for intent in intents:
            PREDICTIONS.labels(endpoint=endpoint, intent=intent, sensitive=str(intent in sensitive).lower())
        LOW_CONFIDENCE.labels(endpoint=endpoint)
        ESCALATIONS.labels(endpoint=endpoint)
        CONFIDENCE.labels(endpoint=endpoint)
    for decision in ("aprobada", "editada", "rechazada"):
        FEEDBACK.labels(decision=decision)


def record_prediction(endpoint: str, motive: dict) -> None:
    PREDICTIONS.labels(endpoint=endpoint, intent=motive["intent"], sensitive=str(motive["sensible"]).lower()).inc()
    CONFIDENCE.labels(endpoint=endpoint).observe(motive["confianza"])
    if motive.get("confianza_baja"):
        LOW_CONFIDENCE.labels(endpoint=endpoint).inc()
    if motive["sensible"]:
        ESCALATIONS.labels(endpoint=endpoint).inc()


def audit(event: str, context: dict, **fields) -> None:
    """Escribe un evento de auditoría como JSON (una línea). `context` aporta versiones y entorno."""
    record = {
        "ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
        "event": event,
        "request_id": request_id_var.get(),
        **context,
        **fields,
    }
    audit_logger.info(json.dumps(record, ensure_ascii=False, sort_keys=False))
