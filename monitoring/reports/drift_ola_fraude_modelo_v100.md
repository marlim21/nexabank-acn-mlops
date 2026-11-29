# Reporte de drift — DRIFT

- Generado: 2026-11-29T15:51:24+00:00  ·  Modelo v1.0.0 (datos 8c3bdae2f381)
- Lote actual: `build/lote_ola.csv` (n=400)  ·  Línea base: `data/intents_test.csv` (n=300)

| Señal | Línea base | Actual | Estado |
|---|---:|---:|---|
| PSI motivos predichos | 0.0 | 0.564 | 🔴 significativo |
| PSI longitud de mensaje | 0.0 | 0.0455 | 🟢 estable |
| Tasa OOV | 0.1519 | 0.1644 | 🟢 estable |
| Confianza media | 0.3539 | 0.3788 | 🟢 estable |
| % confianza baja | 0.4433 | 0.3575 | 🟢 estable |
| % escalamientos (fraude+queja) | 0.21 | 0.27 | ℹ️ informativo |

**Mayores cambios de participación por motivo (actual − línea base):**

- `aclaracion_cargo`: +18.2%
- `posible_fraude`: +12.4%
- `consulta_saldo`: -7.7%
- `queja_servicio`: -6.4%

**Calidad con etiquetas (muestra etiquetada):**

| Métrica | Línea base | Actual |
|---|---:|---:|
| Accuracy | 0.7733 | 0.78 |
| Recall sensible | 0.85 | 0.7299 |

Acción si hay drift: ver runbook RB-04 en docs/operacion.md (validar, etiquetar muestra, reentrenar vía PR).
