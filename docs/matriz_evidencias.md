# Matriz de evidencias y trazabilidad académica — Fase III

**Proyecto:** Asistente Cognitivo NexaBank (ACN) · **Repositorio:** https://github.com/marlim21/nexabank-acn-mlops
**Elaborado por:** Martin Limon · Noviembre 2026

**Estados:**
- ✅ = generada y guardada.
- 🟡 = la genera el autor (requiere su sesión o su voz).
- ⏳ = se genera en el último paso del entregable.

**Rutas:** `06_Evidencias/…` es la carpeta del ZIP; `repo:` indica una ruta dentro del repositorio.

## Criterio 1 · Implementación del pipeline de IA (MLOps/GitOps)

| Evidencia auténtica requerida | Cómo obtenerla | Ubicación en la entrega | Estado |
|---|---|---|---|
| Ejecución exitosa del pipeline completo (4 etapas) | Corrida de CI-CD en `main` tras un merge | `06_Evidencias/ci/03_pipeline_main_4_etapas_ok.png`, `03b_pipeline_main_log_extracto.txt` | ✅ |
| Ejecución **fallida**: quality gate bloquea un modelo peor | PR #6 (C = 0.01), control negativo | `06_Evidencias/ci/02_pr6_quality_gate_rechazado.png`, `02b_pr6_quality_gate_log.txt` | ✅ |
| Historial de commits, ramas y PRs | GitHub → Pull requests / `git log --graph` | `06_Evidencias/ci/04_pull_requests.png`, `06_Evidencias/ci/05_git_log_graph.txt` | ✅ |
| Resultados de pruebas automatizadas (112+, datos y modelo) | Artefacto `resultados-pruebas` (JUnit) de CI; `pytest` local | `06_Evidencias/ci/06_pytest_local.txt` | ✅ |
| Validación de datos (17 controles) y versión de datos | `pytest tests/data`, `data/DATA_VERSION.json` | repo: `tests/data/`, `data/DATA_VERSION.json` | ✅ |
| Reproducibilidad (CI Linux = métricas versionadas) | Regla de reproducibilidad del quality gate | `06_Evidencias/ci/03b_pipeline_main_log_extracto.txt` | ✅ |
| Versión de la imagen del contenedor (GHCR, multi-arquitectura) | Página del paquete en GHCR | `06_Evidencias/gitops/03_ghcr_imagen.png` | ✅ |
| Despliegue automático a staging (commit del bot) | Commit `deploy(staging): imagen sha-…` | `06_Evidencias/ci/05_git_log_graph.txt` | ✅ |
| Promoción a producción por PR | `scripts/promote.sh` → PR #8 y siguiente | `06_Evidencias/gitops/04_argocd_estado_y_prod_promovido.txt` | ✅ |
| Rollback por `git revert` | PR #11 y historial de Argo CD | `06_Evidencias/gitops/05_rollback_antes.txt`, `05_rollback_despues.txt` | ✅ |
| Interfaz de Argo CD con las apps *Synced/Healthy* | Inicio de sesión en la UI (ver la instrucción al final) | `06_Evidencias/gitops/01_argocd_ui.png` | 🟡 |

## Criterio 2 · Monitoreo, auditoría y optimización

| Evidencia auténtica requerida | Cómo obtenerla | Ubicación en la entrega | Estado |
|---|---|---|---|
| Dashboard de monitoreo con tráfico | Grafana tras `scripts/generate_traffic.py` (tráfico simulado) | `06_Evidencias/monitoreo/01_grafana_dashboard.png`, `01b_…_staging_ola_fraude.png` | ✅ |
| Reglas de alerta cargadas | Prometheus → Alerts | `06_Evidencias/monitoreo/02_prometheus_alertas.png` | ✅ |
| Descubrimiento por pod (después de INC-02) | Prometheus → Targets | `06_Evidencias/monitoreo/03_prometheus_targets.png` | ✅ |
| Métricas `/metrics` y `acn_build_info` | `curl /metrics` en staging | `06_Evidencias/gitops/02_staging_smoke_test_sha-c058af1.txt` | ✅ |
| Eventos de auditoría (sin texto del cliente) | Logs `acn.audit` del pod (800 eventos) | `06_Evidencias/auditoria/01_eventos_auditoria_staging.jsonl`, `02_traza_de_una_sugerencia.json` | ✅ |
| Reporte de drift estable y con drift | `scripts/drift_report.py` | repo: `monitoring/reports/drift_*` | ✅ |
| Registro de experimentos y comparación de modelos | MLflow UI | `06_Evidencias/mlflow/01_mlflow_comparacion_v100_vs_v110.png`, `02_mlflow_experimento.png` | ✅ |
| Optimización: hallazgo → hipótesis → antes/después → decisión | OPT-01 | repo: `docs/optimizacion.md`; PR #5 | ✅ |
| Incidentes reales con causa raíz | INC-01 (arquitectura arm64), INC-02 (métricas) | `06_Evidencias/incidentes/`, PRs #7 y #9 | ✅ |

## Criterio 3 · Portfolio técnico-estratégico

| Evidencia auténtica requerida | Cómo obtenerla | Ubicación en la entrega | Estado |
|---|---|---|---|
| Portfolio de 13 secciones con narrativa de negocio y técnica | `docs/portfolio.md` → PDF | `03_Portfolio/Portfolio_ACN_Fase_III.pdf` | ⏳ |
| Visuales: arquitectura, flujo MLOps, tablero, experimentos, antes/después, cronología | Capturas de `06_Evidencias` y diagramas | Dentro del PDF | ⏳ |
| Documento técnico de operación | `docs/operacion.md` → PDF | `02_Documento_Operacion/Documento_Tecnico_Operacion.pdf` | ⏳ |

## Criterio 4 · Presentación profesional y preparación para la industria

| Evidencia auténtica requerida | Cómo obtenerla | Ubicación en la entrega | Estado |
|---|---|---|---|
| Deck de 11 diapositivas con notas del presentador | `docs/presentacion_guion.md` → .pptx | `04_Presentacion/Presentacion_ACN_Fase_III.pptx` | ⏳ |
| Guion con tiempos (10 min) | `docs/presentacion_guion.md` → PDF | `04_Presentacion/Guion_Presentacion.pdf` | ⏳ |
| Simulación de entrevista (23 preguntas y respuestas) | `docs/entrevista.md` → PDF | `05_Simulacion_Entrevista/Simulacion_Entrevista.pdf` | ⏳ |
| **Grabación de la presentación y de la simulación** | El autor graba (Zoom/OBS) la exposición y responde al menos 8 preguntas | `05_Simulacion_Entrevista/enlace_grabacion.txt` | 🟡 |
| Registro de práctica de la entrevista | Tabla al final de `entrevista.md` | Dentro del PDF | 🟡 |

## Trazabilidad de decisiones (cronología)

| Fecha | Evento | Evidencia |
|---|---|---|
| 29-nov | Línea base heredada de la Fase II (tag `v2.0.0`) | Commit `78224b9` |
| 29-nov | PR #1: pipeline de entrenamiento, MLflow, validación de datos y quality gate | PR #1 |
| 29-nov | PR #2 y #3: observabilidad y auditoría; Kubernetes + Argo CD | PRs #2 y #3 |
| 29-nov | PR #4: monitor de drift → hallazgo: recall sensible de 0.73 | PR #4, `monitoring/reports` |
| 29-nov | PR #5: OPT-01 → modelo v1.1.0 (H1 descartada, H2 aceptada) | PR #5, MLflow |
| 29-nov | PR #6: control negativo rechazado por el gate | Corrida fallida |
| 29-nov | Lección de proceso: PRs apilados cerrados al borrar ramas → reabiertos | Comentarios en #2 y #4 |
| 29-nov | PR #7: INC-01, imagen multi-arquitectura | PR #7 |
| 29-nov | PR #8: primera promoción a producción | PR #8, historial de Argo CD |
| 29-nov | PR #9: INC-02 (métricas) y v3.2.0 | PR #9 |
| 29-nov | Promoción de v3.2.0 y rollback por `git revert` | PRs de promoción y revert |

## Instrucciones para las evidencias que debe generar el autor

**Captura de la interfaz de Argo CD:**

```bash
kubectl -n argocd port-forward svc/argocd-server 8443:443
kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath='{.data.password}' | base64 -d; echo
```

Abrir https://localhost:8443 (aceptar el certificado autofirmado), entrar con el usuario `admin` y la contraseña anterior, y capturar:
1. La vista *Applications* con las 4 apps.
2. El árbol de `acn-prod`.
3. *History and rollback* de `acn-prod`.

**Grabación:** 8 a 12 minutos con el guion de `docs/presentacion_guion.md`, seguidos de al menos 8 preguntas de `docs/entrevista.md`. Pegar el enlace en `05_Simulacion_Entrevista/enlace_grabacion.txt`.
