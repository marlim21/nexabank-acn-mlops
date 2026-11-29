# Bitácora de optimización basada en datos

Cada iteración documenta su hallazgo, la evidencia, la hipótesis, el cambio aplicado, la comparación entre el antes y el después, y la decisión. Todas las cifras salen de ejecuciones reales registradas en MLflow (experimento `acn-intent-classifier`) y en `monitoring/reports/`. Las fechas son de noviembre de 2026.

---

## OPT-01 · Recall de casos sensibles (fraude y queja): modelo v1.0.0 → v1.1.0

**Hallazgo.**
- En la Fase II, 8 de 30 casos de fraude del conjunto de prueba se clasificaban como `aclaracion_cargo`.
- En la Fase III, el monitor de drift con el escenario simulado `ola_fraude` mostró que el **recall sensible cae de 0.85 a 0.73**.
- Un fraude que no se escala es el error más costoso del sistema: incumple la política de la Fase I, que exige escalamiento humano obligatorio, y tiene impacto regulatorio y reputacional.

**Evidencia.**
- `monitoring/reports/drift_ola_fraude_modelo_v100.md`: PSI de motivos 0.564 y recall sensible de 0.7299.
- La matriz de confusión de la Fase II (`model/artifacts/confusion_matrix.csv` en la v1.0.0).
- En la corrida `v1.0.0-baseline-fase2` de MLflow, el recall sensible fuera de muestra (OOF) en entrenamiento es de 0.74.

**Hipótesis evaluadas.** El conjunto de prueba **no** se usó para elegir; solo predicciones *out-of-fold* (OOF) de entrenamiento.

| # | Hipótesis | Resultado OOF | Resultado en prueba | Decisión |
|---|---|---|---|---|
| H1 | Escalar cuando P(fraude) + P(queja) ≥ τ, aunque la clase principal no sea sensible | Para subir el recall de 0.74 a 0.89 se necesita τ = 0.20, y la precisión baja de 0.84 a 0.58 | Con τ = 0.25: recall 0.85 → 0.867, precisión 0.81 → 0.78 | **Descartada.** El modelo v1.0.0 tiene confianza media de 0.35, así que un umbral sobre probabilidades poco calibradas sobre-escala mucho para una ganancia pequeña |
| H2 | Aprendizaje sensible al costo: peso ×w en fraude y queja, elegido junto con C por OOF | Con C = 2, w = 2: F1 macro de 0.802 (dentro de 0.01 del mejor) y recall sensible OOF de 0.74 → 0.79 | Ver la tabla siguiente | **Aceptada** |

**Cambio aplicado (PR `feature/opt-recall-sensible`).**
- `configs/params.yaml` agrega `sensitive_weight_grid: [1, 2, 3]` y `f1_tolerance: 0.01`.
- Regla de selección: entre las configuraciones con F1 macro OOF ≥ mejor − 0.01, se elige la de mayor recall sensible OOF.
- `configs/quality_gate.yaml` agrega el guardarraíl `sensitive_precision ≥ 0.70` para no saturar a los supervisores.

**Antes y después (conjunto de prueba independiente, n = 300).**

| Métrica | v1.0.0 | v1.1.0 | Δ |
|---|---:|---:|---:|
| Accuracy | 0.7733 | 0.7933 | +2.0 pts |
| F1 macro | 0.7623 | 0.7849 | +2.3 pts |
| Recall sensible (fraude + queja) | 0.8500 | 0.8667 | +1.7 pts |
| Precisión sensible | 0.81* | 0.7536 | −5.6 pts |
| Tasa de escalamiento | 0.21* | 0.23 | +2 pts |
| Recall@3 del recuperador en holdout (con pista del clasificador) | 0.7727 | 0.8182 | +4.5 pts |
| Confianza media | 0.3539 | 0.4999 | +14.6 pts |
| Umbral de confianza calibrado (OOF) | 0.30 | 0.40 | — |

\* Calculadas con el mismo código sobre el artefacto v1.0.0 (en la v1.0.0, `metrics.json` no reportaba esas dos métricas).

**Escenario de drift `ola_fraude` (simulado, n = 400):** el recall sensible pasa de 0.7299 a 0.7518 (+2.2 pts). La mejora es real pero **insuficiente**. La brecha restante viene de los mensajes con vocabulario nuevo ("NexaPay", pagos QR), que el modelo nunca vio.

**Decisión.**
1. Se promueve la v1.1.0. Mejora todas las métricas de calidad y la métrica de riesgo principal, y supera el quality gate.
2. Se acepta el *trade-off* de 2 puntos más de escalamientos. Un escalamiento de más le cuesta minutos a un supervisor; un fraude no escalado cuesta dinero del cliente y genera riesgo regulatorio.
3. **Siguiente iteración (OPT-02, pendiente):**
   - etiquetar una muestra del tráfico real con el vocabulario nuevo;
   - agregarla al entrenamiento como `data_version` nueva;
   - reentrenar vía PR.
   - El quality gate y el monitor de drift dirán si el recall sensible del lote vuelve a ≥ 0.85.

**Trazabilidad.**

| Elemento | Referencia |
|---|---|
| Corridas de MLflow | `v1.0.0-baseline-fase2` y `v1.1.0-peso-sensible` |
| Datos | `data_version` 8c3bdae2f381 (sin cambios) |
| Reportes de drift | `monitoring/reports/drift_*_modelo_v100.*` y `drift_*_modelo_v110.*` |
