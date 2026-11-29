# Reporte de drift — ESTABLE

- Generado: 2026-11-29T15:51:22+00:00  ·  Modelo v1.0.0 (datos 8c3bdae2f381)
- Lote actual: `build/lote_estable.csv` (n=400)  ·  Línea base: `data/intents_test.csv` (n=300)

| Señal | Línea base | Actual | Estado |
|---|---:|---:|---|
| PSI motivos predichos | 0.0 | 0.0333 | 🟢 estable |
| PSI longitud de mensaje | 0.0 | 0.0298 | 🟢 estable |
| Tasa OOV | 0.1519 | 0.1597 | 🟢 estable |
| Confianza media | 0.3539 | 0.3487 | 🟢 estable |
| % confianza baja | 0.4433 | 0.46 | 🟢 estable |
| % escalamientos (fraude+queja) | 0.21 | 0.2375 | ℹ️ informativo |

**Mayores cambios de participación por motivo (actual − línea base):**

- `bloqueo_tarjeta`: -2.6%
- `aclaracion_cargo`: -2.3%
- `consulta_saldo`: +2.1%
- `actualizacion_datos`: +2.0%

**Calidad con etiquetas (muestra etiquetada):**

| Métrica | Línea base | Actual |
|---|---:|---:|
| Accuracy | 0.7733 | 0.7625 |
| Recall sensible | 0.85 | 0.9333 |

Acción si hay drift: ver runbook RB-04 en docs/operacion.md (validar, etiquetar muestra, reentrenar vía PR).
