# Reporte de drift — ESTABLE

- Generado: 2026-11-29T15:56:19+00:00  ·  Modelo v1.1.0 (datos 8c3bdae2f381)
- Lote actual: `build/lote_estable.csv` (n=400)  ·  Línea base: `data/intents_test.csv` (n=300)

| Señal | Línea base | Actual | Estado |
|---|---:|---:|---|
| PSI motivos predichos | 0.0 | 0.05 | 🟢 estable |
| PSI longitud de mensaje | 0.0 | 0.0298 | 🟢 estable |
| Tasa OOV | 0.1519 | 0.1597 | 🟢 estable |
| Confianza media | 0.4999 | 0.4975 | 🟢 estable |
| % confianza baja | 0.3233 | 0.3275 | 🟢 estable |
| % escalamientos (fraude+queja) | 0.23 | 0.245 | ℹ️ informativo |

**Mayores cambios de participación por motivo (actual − línea base):**

- `bloqueo_tarjeta`: -3.3%
- `tarjeta_credito`: +2.8%
- `banca_digital`: -2.6%
- `actualizacion_datos`: +2.5%

**Calidad con etiquetas (muestra etiquetada):**

| Métrica | Línea base | Actual |
|---|---:|---:|
| Accuracy | 0.7933 | 0.76 |
| Recall sensible | 0.8667 | 0.9444 |

Acción si hay drift: ver runbook RB-04 en docs/operacion.md (validar, etiquetar muestra, reentrenar vía PR).
