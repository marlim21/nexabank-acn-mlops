# Reporte de drift — DRIFT

- Generado: 2026-11-29T15:56:20+00:00  ·  Modelo v1.1.0 (datos 8c3bdae2f381)
- Lote actual: `build/lote_ola.csv` (n=400)  ·  Línea base: `data/intents_test.csv` (n=300)

| Señal | Línea base | Actual | Estado |
|---|---:|---:|---|
| PSI motivos predichos | 0.0 | 0.584 | 🔴 significativo |
| PSI longitud de mensaje | 0.0 | 0.0455 | 🟢 estable |
| Tasa OOV | 0.1519 | 0.1644 | 🟢 estable |
| Confianza media | 0.4999 | 0.5441 | 🟢 estable |
| % confianza baja | 0.3233 | 0.205 | 🟢 estable |
| % escalamientos (fraude+queja) | 0.23 | 0.2875 | ℹ️ informativo |

**Mayores cambios de participación por motivo (actual − línea base):**

- `aclaracion_cargo`: +19.1%
- `posible_fraude`: +12.8%
- `consulta_saldo`: -7.3%
- `queja_servicio`: -7.1%

**Calidad con etiquetas (muestra etiquetada):**

| Métrica | Línea base | Actual |
|---|---:|---:|
| Accuracy | 0.7933 | 0.7825 |
| Recall sensible | 0.8667 | 0.7518 |

Acción si hay drift: ver runbook RB-04 en docs/operacion.md (validar, etiquetar muestra, reentrenar vía PR).
