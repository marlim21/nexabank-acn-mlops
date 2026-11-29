# Portfolio técnico-estratégico — Asistente Cognitivo NexaBank

**De un business case a un sistema de IA operable, auditable y mejorable con datos**
**Martin Limon** · Maestría en Inteligencia Artificial (Tecmilenio) · Noviembre 2026

> Formato recomendado: **PDF de 13 secciones**, una por página, para enviar a reclutadores y líderes. Va acompañado del deck de presentación de 10 minutos. El repositorio público es la evidencia viva: https://github.com/marlim21/nexabank-acn-mlops
> NexaBank es una empresa ficticia; los datos son sintéticos. Todas las cifras provienen de ejecuciones reales del proyecto.

## 1. El problema: el costo de atención crece con el volumen

**Mensaje central:** la documentación manual consume el 30 % de cada interacción y el costo escala casi 1:1 con el volumen.

| Dato | Valor |
|---|---|
| Agentes en el centro de contacto | 300 |
| Costo anual de atención | ~$66 M MXN |
| Tiempo por interacción | 10 min (7 de atención + 3 de documentación) |
| Meta | −28.5 % del tiempo por interacción, sin despidos |

*Evidencia visual sugerida:* barra apilada del tiempo por interacción (atención y documentación).
*Criterio:* 3, enfoque de negocio.

## 2. Para quién y por qué tiene valor

**Mensaje central:** el agente gana tiempo, el banco absorbe crecimiento y el cliente recibe respuestas consistentes. Todo sin ceder el control humano.

| Indicador (Fase I, escenario base) | Valor |
|---|---|
| Inversión | $7.5 M MXN |
| ROI a 3 años | 296 % |
| Payback | 1.4 años |
| VAN | $15.1 M MXN |

En el escenario pesimista, el VAN es ≈ 0. **Conclusión estratégica: la adopción pesa más que la tecnología.**

*Evidencia visual sugerida:* tabla de escenarios y tornado de sensibilidad (02_Modelo_Financiero.xlsx).
*Criterio:* 3, profundidad estratégica.

## 3. Situación inicial (Fase II)

**Mensaje central:** había una aplicación funcional, pero todavía no un sistema operable.

| Había | Faltaba |
|---|---|
| API FastAPI, frontend y Docker | Versionado de datos y experimentos |
| Clasificador con F1 0.762 | Quality gate y despliegue continuo |
| RAG con fuentes citadas | Ambientes (staging y prod) y rollback |
| 100 pruebas, 96 % de cobertura | Monitoreo del modelo y de negocio, auditoría |
| CI básico | Un ciclo de mejora basado en datos |

*Criterio:* 3, narrativa con punto de partida claro.

## 4. La solución: pipeline MLOps + GitOps de costo $0

**Mensaje central:** cada pieza responde a un riesgo concreto, sin sobrearquitectura.

```mermaid
flowchart LR
    PR[Pull request] --> CI[CI: pruebas · datos · entrenamiento · quality gate · imagen]
    CI --> ML[(MLflow)]
    CI --> REG[(GHCR)]
    CI -->|tag| GIT[(Git: overlays)]
    GIT --> ARGO[Argo CD]
    ARGO --> STG[staging] & PRD[prod]
    STG & PRD --> MON[Prometheus · Grafana · drift]
    MON -->|hallazgos| PR
```

| Riesgo | Control |
|---|---|
| Promover un modelo peor | Quality gate en CI |
| No poder reproducir una versión | MLflow + manifiesto de datos + dependencias fijadas |
| Despliegues manuales e inconsistentes | GitOps con Argo CD (`selfHeal`) |
| Degradación silenciosa | Prometheus, 7 alertas y reporte de drift |
| Falta de rendición de cuentas | Auditoría JSON por versión, PRs |

*Criterio:* 1 y 3.

## 5. Cómo funciona técnicamente

**Mensaje central:** NLP clásico bien hecho, más IA generativa opcional y acotada.

- **Inferencia:** enmascarado de datos → clasificador TF-IDF + regresión logística (10 motivos) → RAG guiado por motivo → borrador extractivo con fuentes → escalamiento obligatorio de fraude y queja → aprobación humana.
- **Entrenamiento:** parámetros en `params.yaml`; selección por validación cruzada agrupada y *out-of-fold* (el conjunto de prueba se usa solo para reportar).
- **Infraestructura:**
  - Kubernetes (kind) con Kustomize: staging con 1 réplica; producción con 2 réplicas y PDB.
  - Contenedor sin root, FS de solo lectura y probes.

*Evidencia visual sugerida:* captura de la consola del agente con una sugerencia de fraude escalada, y el diagrama de secuencia del documento de operación.
*Criterio:* 3, profundidad técnica.

## 6. Calidad automatizada: el pipeline de CI/CD

**Mensaje central:** ningún modelo llega a un ambiente sin pasar 4 etapas automáticas.

| Etapa | Qué valida | Evidencia |
|---|---|---|
| 1 · Calidad | ruff, 112 pruebas (unitarias, API, casos extremos, modelo, observabilidad, drift), 17 validaciones de datos y build de manifiestos | Corridas de Actions y JUnit |
| 2 · Modelo | Reentrenamiento, MLflow, quality gate (mínimos, no regresión y reproducibilidad) | Resumen del gate en Actions |
| 3 · Contenedor | Build, healthcheck, integración contra el contenedor y publicación multi-arquitectura | Imagen `sha-xxxxxxx` en GHCR |
| 4 · GitOps | Commit del tag en el overlay de staging | Commit del bot `deploy(staging)` |

**Prueba de que el gate funciona:** el PR #6 (C = 0.01) fue **rechazado** porque la accuracy bajó de 0.793 a 0.763.

![Pipeline CI-CD en main: 4 etapas en verde](img/ci_ok.png)

![PR #6: quality gate rechaza el modelo degradado](img/ci_gate_rechazado.png)
*Evidencia visual sugerida:* captura de una corrida verde y de la corrida roja del PR #6.
*Criterio:* 1.

## 7. Despliegue, operación y rollback con GitOps

**Mensaje central:** el clúster es igual a Git: desplegar es hacer merge y revertir es hacer `git revert`.

- **Staging:** se actualiza solo en cada merge a `main`.
- **Producción:** solo cambia por PR de promoción (`scripts/promote.sh`) con checklist.
- **Rollback demostrado:** con el `git revert` del PR de promoción (#11), Argo CD volvió de v3.2.0 a v3.1.0 en **19 s**, sin tocar el clúster.
- **Incidente real INC-01:**

| Paso | Detalle |
|---|---|
| Síntoma | ErrImagePull: `no match for platform` |
| Causa raíz | La imagen era solo amd64 y el nodo es arm64 |
| Corrección | Imagen multi-arquitectura publicada por PR |
| Prevención | CI verifica el manifiesto |

*Evidencia visual sugerida:* UI de Argo CD con las tres apps *Synced/Healthy*, historial de sincronizaciones y la línea de tiempo del incidente.
*Criterio:* 1 y 2.

## 8. Monitoreo y auditoría

**Mensaje central:** monitoreo en tres capas en un solo tablero: operación, modelo y negocio.

| Capa | Métricas | Alertas |
|---|---|---|
| Operación | Disponibilidad, p95 < 250 ms, 5xx | Servicio caído, modelo no cargado, errores, latencia |
| Modelo | Distribución de motivos, confianza, % de confianza baja, escalamientos | Confianza baja > 60 %, escalamientos > 35 % |
| Negocio | Tasa de aceptación y de edición (*automation bias*) | Aceptación < 50 % |

**Auditoría:** cada sugerencia y decisión genera un evento JSON con versión de app, modelo, datos y commit, **sin texto del cliente** (verificado por una prueba).

![Dashboard de Grafana con tráfico simulado en staging y prod](img/grafana.png)
*Evidencia visual sugerida:* captura del dashboard de Grafana y de un evento de auditoría.
*Criterio:* 2.

## 9. Drift: detectar el problema antes que el cliente

**Mensaje central:** el monitor distingue un mes normal de una ola de fraude sin necesidad de etiquetas.

| Lote simulado (n = 400) | Veredicto | PSI de motivos | Recall sensible |
|---|---|---:|---:|
| Estable | ESTABLE | 0.033 | 0.93 |
| Ola de fraude + producto nuevo | **DRIFT** | **0.564** | **0.73** |

**Hallazgo honesto:** la señal de vocabulario nuevo (OOV) no detectó "NexaPay"; sí lo detectó el PSI de motivos. Por eso conviene tener varias señales.
*Evidencia visual sugerida:* gráfica de barras del cambio de participación por motivo y el issue automático de drift.
*Criterio:* 2.

## 10. Optimización basada en datos: OPT-01

**Mensaje central:** atacar el error más costoso (un fraude no escalado), probar hipótesis y elegir con datos.

| Métrica (test, n = 300) | v1.0.0 | v1.1.0 |
|---|---:|---:|
| Accuracy | 0.773 | **0.793** |
| F1 macro | 0.762 | **0.785** |
| Recall sensible | 0.850 | **0.867** |
| Recall@3 holdout | 0.773 | **0.818** |
| Precisión sensible | 0.810 | 0.754 |

**Hipótesis:**
- **H1 (umbral sobre probabilidad), descartada:** la precisión bajaba a 0.58 por cada pequeña ganancia de recall.
- **H2 (pesos de costo, elegidos solo por OOF), aceptada.**

**Trade-off:** +2 pts de escalamientos a cambio de menos fraudes sin escalar. **Siguiente paso, OPT-02:** reentrenar con vocabulario nuevo etiquetado.

![MLflow: comparación de corridas v1.0.0 y v1.1.0](img/mlflow.png)
*Evidencia visual sugerida:* comparación de corridas en MLflow (gráfica de coordenadas paralelas) y la tabla antes/después.
*Criterio:* 2.

## 11. Resultados e interpretación

**Mensaje central:** los resultados son sólidos en ingeniería y prudentes en negocio.

| Comprobado | Por validar en el piloto |
|---|---|
| Pipeline automatizado de extremo a extremo (PR → staging → prod) | Reducción real del tiempo por interacción (−28.5 %) |
| Reproducibilidad exacta en otra plataforma (CI Linux) | Desempeño con lenguaje real de clientes |
| Gate que bloquea regresiones (PR #6) | Tasa de aceptación real y equidad por segmento |
| Drift detectado; mejora medida (v1.1.0) | Costo real en nube |

*Criterio:* 3, interpretación con rigor.

## 12. Impacto, límites y siguientes pasos

**Mensaje central:** la plataforma convierte los supuestos del *business case* en métricas vigiladas.

- **Impacto:** el riesgo principal de la Fase I (la adopción) ahora se mide (KPI de aceptación) y el riesgo de modelo tiene controles (gate, drift, auditoría). Costo incremental de infraestructura: $0.
- **Límites:** datos sintéticos, clúster local, sin autenticación, estado en memoria.
- **Siguientes pasos:**

| Plazo | Acción |
|---|---|
| 0–3 meses | Piloto con datos anonimizados, OPT-02 |
| 3–6 meses | AKS con el mismo GitOps, OIDC, Sealed Secrets y Redis |
| 6+ meses | Canary por tasa de aceptación y embeddings semánticos |

*Criterio:* 3 y 4.

## 13. Cronología de decisiones (evidencia del proceso)

| Hito | Decisión o evento | Evidencia |
|---|---|---|
| Fase I | Business case: RAG con humano en el ciclo; adopción como riesgo principal | 01_Business_Case.pdf |
| Fase II | API, frontend, Docker y 100 pruebas; despliegue en nube documentado, no ejecutado | Repo nexabank-acn-fase2 |
| Fase III · PR #1 | Pipeline de entrenamiento, MLflow, validación de datos y quality gate | PR #1 y Actions |
| PR #2 / #3 | Observabilidad y auditoría; Kubernetes + Argo CD | PRs #2 y #3 |
| PR #4 | Monitor de drift: hallazgo del recall sensible de 0.73 | `monitoring/reports` |
| PR #5 | OPT-01: H1 descartada, H2 aceptada → v1.1.0 | `docs/optimizacion.md`, MLflow |
| PR #6 | Control negativo: el gate rechaza C = 0.01 | Corrida fallida |
| Proceso | PRs apilados cerrados por borrar ramas: reabiertos y lección documentada | Comentarios en #2 y #4 |
| PR #7 | INC-01: imagen multi-arquitectura | PR #7 y evidencia del incidente |
| PR #8 | Primera promoción a producción | Historial de Argo CD |
| PR #9 | INC-02: métricas (series en 0, raspado por pod) y v3.2.0 | PR #9, *targets* de Prometheus |
| PR #10 / #11 | Promoción de v3.2.0 y rollback por `git revert` en 19 s | `06_Evidencias/gitops/05_rollback_*` |
