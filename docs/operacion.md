# Documento técnico de operación — Asistente Cognitivo NexaBank (ACN)

**Fase III · MLOps, GitOps, monitoreo, auditoría y optimización**
**Elaborado por:** Martin Limon · Maestría en Inteligencia Artificial (Tecmilenio) · Noviembre 2026

> NexaBank es una empresa ficticia; todos los datos son sintéticos. Las cifras de este documento provienen de
> ejecuciones reales del repositorio `marlim21/nexabank-acn-mlops` (CI de GitHub Actions, MLflow, Argo CD y
> scripts de monitoreo). Cuando algo es una simulación o una propuesta, se indica de forma explícita.

## 1. Resumen ejecutivo

El ACN apoya a los 300 agentes del centro de contacto de NexaBank. Para cada mensaje:

- clasifica el motivo de contacto;
- recupera artículos autorizados de la base de conocimiento (RAG);
- sugiere una respuesta y resume el caso para el CRM;
- escala siempre fraude y quejas a un humano.

El *business case* de la Fase I fija como meta **−28.5 % de tiempo por interacción**, con un ROI de 296 % a 3 años. Esa meta depende de dos cosas: que el modelo sea confiable y que los agentes lo adopten.

En la Fase III, el ACN pasó de ser una aplicación contenerizada a un **sistema operable**. Tiene seis piezas:

1. **Pipeline automatizado.** Cada pull request corre lint, 112 pruebas, 17 validaciones de datos, reentrenamiento registrado en MLflow, un *quality gate* de negocio, construcción de la imagen y pruebas de integración contra el contenedor.
2. **GitOps.** Git es la única fuente de verdad. Argo CD sincroniza los ambientes staging y producción en Kubernetes. Producción solo cambia con un PR de promoción, y el rollback es un `git revert`.
3. **Monitoreo.** Prometheus y Grafana cubren tres capas: operación (disponibilidad, latencia, errores), modelo (confianza, distribución de motivos, escalamientos) y negocio (tasa de aceptación). Hay 7 alertas, cada una con su runbook.
4. **Auditoría.** Cada sugerencia y cada decisión humana dejan un evento JSON con la versión de app, modelo, datos y commit. El texto del cliente no se registra.
5. **Drift.** Un reporte semanal (PSI, OOV y confianza) abre un issue si detecta cambios.
6. **Optimización basada en datos.** El monitor de drift reveló que el recall de casos sensibles cae a 0.73 en una ola de fraude simulada. La iteración OPT-01 produjo el modelo v1.1.0:

| Métrica | v1.0.0 | v1.1.0 |
|---|---:|---:|
| Accuracy | 0.773 | 0.793 |
| F1 macro | 0.762 | 0.785 |
| Recall de casos sensibles | 0.850 | 0.867 |
| Recall@3 del recuperador en holdout | 0.773 | 0.818 |

Costo de infraestructura de la Fase III: **$0**. Se usó GitHub (repositorio público), GHCR, kind local y software libre.

## 2. Problema, alcance y objetivos

| Elemento | Descripción |
|---|---|
| Problema de negocio | Cada interacción toma 10 min (7 de atención y 3 de documentación). El costo es de ~$66 M MXN al año y crece casi 1:1 con el volumen |
| Usuario | Agente del centro de contacto (*human-in-the-loop*); secundarios: supervisor, equipo de gobernanza de IA y equipo de ML |
| Objetivo de la Fase III | Operar el ACN de forma automatizada, trazable, monitoreada y mejorable con datos |
| Dentro del alcance | CI/CD, versionado de datos, modelo e imagen, registro de experimentos, GitOps con Argo CD en Kubernetes local, monitoreo, alertas, auditoría, drift y una iteración de optimización |
| Fuera del alcance | Despliegue en nube pública (documentado en la Fase II, no ejecutado), tráfico real, autenticación de usuarios e integración con el CRM real |

**Objetivos medibles de la Fase III:**

| # | Objetivo | Criterio de aceptación | Resultado |
|---|---|---|---|
| O1 | Ningún modelo llega a staging sin validación | Quality gate obligatorio en CI; un PR con modelo degradado queda bloqueado | Cumplido: el PR #6 fue rechazado por el gate |
| O2 | El despliegue es declarativo y reversible | Los ambientes se sincronizan desde Git; el rollback se hace con `git revert` | Cumplido: promociones por PR (#8, #10) y rollback por revert (#11) en **19 s** desde el merge hasta producción lista |
| O3 | Detectar degradación sin etiquetas | El monitor de drift distingue el escenario estable de la ola de fraude | Cumplido: PSI de 0.033 contra 0.564 |
| O4 | Mejorar el modelo con evidencia | Iteración documentada con antes y después, y quality gate aprobado | Cumplido: OPT-01 (v1.1.0) |

## 3. Arquitectura de la solución

```mermaid
flowchart LR
    DEV([Desarrollador]) -->|rama feature/* + PR| GH[(GitHub<br/>nexabank-acn-mlops)]
    GH --> CI[GitHub Actions · CI-CD<br/>1 lint · pruebas · datos<br/>2 entrenamiento · MLflow · quality gate<br/>3 imagen · integración]
    CI -->|parámetros, métricas, artefactos| ML[(MLflow)]
    CI -->|imagen sha-xxxxxxx y versión| REG[(GHCR)]
    CI -->|4 commit del tag| STG[k8s/overlays/staging]
    DEV -->|scripts/promote.sh → PR aprobado| PRD[k8s/overlays/prod]
    subgraph KIND[Clúster Kubernetes · kind]
      ARGO[Argo CD<br/>app of apps] -->|sync + selfHeal| S[acn-staging<br/>1 réplica]
      ARGO -->|sync + selfHeal| P[acn-prod<br/>2 réplicas + PDB]
      ARGO --> MON[monitoring<br/>Prometheus · Grafana]
      MON -->|scrape /metrics| S & P
    end
    STG & PRD -. observa la rama main .-> ARGO
    REG -->|pull| S & P
    CRON[Action semanal de drift] -->|PSI · OOV · confianza| ISSUE[Issue automático]
```

**Decisiones de arquitectura:**

| Decisión | Elección | Por qué | Alternativa descartada |
|---|---|---|---|
| Orquestación | Kubernetes (kind) | Es el estándar de la industria; da probes, rolling updates, PDB y namespaces por ambiente, con costo $0 | Azure Container Apps: costo y riesgo de plazo (queda como trabajo futuro) |
| Entrega continua | GitOps con Argo CD (*pull*) | El clúster converge a lo que dice Git: auditoría y rollback nativos, y `selfHeal` corrige cambios manuales | `kubectl apply` desde CI (*push*): exige credenciales del clúster en CI y no corrige la deriva de configuración |
| Configuración por ambiente | Kustomize con base y overlays | Sin plantillas; cada ambiente declara solo sus diferencias | Helm: más complejo para 2 ambientes |
| Experimentos y modelos | MLflow (backend SQLite y artefactos) | Estándar abierto que compara corridas, parámetros y artefactos | W&B: servicio externo |
| Versión de datos | Manifiesto SHA-256 en Git | Los datos son sintéticos, pesan KB y se regeneran con una semilla | DVC: requiere un remoto accesible desde CI (trabajo futuro) |
| Monitoreo | Prometheus + Grafana | Estándar abierto; métricas del modelo junto a las de operación | Servicios SaaS: tienen costo |

## 4. Flujo de datos, entrenamiento, registro, despliegue e inferencia

```mermaid
sequenceDiagram
    autonumber
    participant D as Desarrollador
    participant G as GitHub (PR)
    participant C as CI-CD
    participant M as MLflow
    participant R as GHCR
    participant A as Argo CD
    participant K as Kubernetes
    D->>G: rama + PR (código, params.yaml o datos)
    G->>C: dispara el pipeline
    C->>C: ruff + pytest + validación de datos + kustomize build
    C->>C: train.py --out build/candidate
    C->>M: parámetros, métricas, data_version, commit, artefactos
    C->>C: quality_gate.py (mínimos + no regresión + reproducibilidad)
    C->>C: docker build + healthcheck + pruebas de integración
    D->>G: revisión y merge a main
    C->>R: push de la imagen sha-xxxxxxx y la versión
    C->>G: commit del tag en overlays/staging
    A->>G: detecta el cambio
    A->>K: sincroniza acn-staging (rolling update)
    D->>G: scripts/promote.sh → PR a prod → merge
    A->>K: sincroniza acn-prod
```

**Inferencia (`POST /api/v1/suggest`):**

1. Validación con Pydantic (422 si no es válida).
2. Enmascarado de datos personales.
3. Clasificación del motivo con su confianza.
4. Si el motivo es fraude o queja, escalamiento obligatorio.
5. Recuperación TF-IDF guiada por la categoría.
6. Borrador extractivo con fuentes citadas.
7. Métricas Prometheus y evento de auditoría.
8. El agente aprueba, edita o rechaza; la decisión se registra con `POST /feedback`, que genera su propio evento de auditoría.

## 5. Componentes, responsabilidades, dependencias e interfaces

| Componente | Ubicación | Responsabilidad | Interfaces | Depende de |
|---|---|---|---|---|
| API ACN | `backend/app` | Inferencia, validación, métricas y auditoría | REST `/api/v1/*`, `/health`, `/metrics` | Artefactos del modelo, base de conocimiento |
| Clasificador | `model/artifacts/intent_classifier.joblib` | Motivo de contacto (10 clases) | `predict_proba` | scikit-learn 1.9.1 (versión fijada) |
| Pipeline de entrenamiento | `training/train.py`, `configs/params.yaml` | Entrenar, evaluar y registrar | CLI `--out`, `--no-mlflow` | Datos, MLflow |
| Versión de datos | `training/data_manifest.py`, `data/DATA_VERSION.json` | Hash y perfil de los datos | CLI `--check` | — |
| Quality gate | `scripts/quality_gate.py`, `configs/quality_gate.yaml` | Aprobar o rechazar candidatos | Código de salida 0/1, resumen en Markdown | Métricas del candidato y del campeón |
| CI-CD | `.github/workflows/ci.yml` | Automatizar las etapas 1 a 4 | Eventos PR y push | GitHub Actions, GHCR |
| Manifiestos | `k8s/base`, `k8s/overlays/{staging,prod}` | Estado deseado por ambiente | Kustomize | Imagen en GHCR |
| Argo CD | `argocd/` | Sincronizar Git con el clúster | UI, CLI `argocd` | Repositorio público |
| Monitoreo | `k8s/monitoring` | Recolección, dashboard y alertas | Prometheus `:9090`, Grafana `:3000` | `/metrics` |
| Drift | `scripts/drift_report.py`, `.github/workflows/drift.yml` | Detectar cambios de distribución | JSON/Markdown e issue | Modelo y línea base |

## 6. Seguridad, privacidad, control de accesos y gestión de secretos

| Riesgo o control | Implementación | Evidencia |
|---|---|---|
| Datos personales en logs | Solo se registran metadatos; el texto se enmascara antes de inferir | Prueba `test_auditoria_json_sin_texto_del_cliente` |
| Secretos | `ANTHROPIC_API_KEY` solo como Secret de Kubernetes `acn-secrets`, creado fuera de Git (`secretRef optional`); en CI se usa solo `GITHUB_TOKEN` | `.gitignore` con `.env`; ningún secreto en el repo |
| Mínimo privilegio en CI | `permissions: contents: read` por defecto; `packages: write` solo en el job de imagen y `contents: write` solo en el job GitOps | `.github/workflows/ci.yml` |
| Contenedor endurecido | Usuario 10001 sin root, FS de solo lectura, sin escalamiento, `capabilities: drop ALL`, seccomp, sin token de cuenta de servicio | `k8s/base/deployment.yaml` |
| Alcance de Argo CD | El AppProject limita el repositorio de origen y los namespaces destino | `argocd/apps/project.yaml` |
| Cambios a producción | Solo mediante PR de promoción con checklist; `selfHeal` revierte cambios manuales | `scripts/promote.sh`, historial de PRs |
| Integridad del modelo | El SHA-256 del `.joblib` se verifica antes de deserializar | `assistant.py::_load_classifier` |
| Pendiente antes de producción real | Autenticación (Entra ID u OIDC), Sealed Secrets o External Secrets, protección de rama con revisor distinto del autor, TLS, NetworkPolicies | Sección 12 |

Cumplimiento regulatorio (Fase I): LFPDPPP, minimización de datos y *human-in-the-loop*. La IA no envía nada al cliente ni ejecuta transacciones.

## 7. Estrategia de monitoreo

### 7.1 KPIs de negocio

| KPI | Definición | Fuente | Meta | Línea base / estado |
|---|---|---|---|---|
| Reducción del tiempo por interacción | (10 min − tiempo con ACN) / 10 min | Piloto de 90 días (CRM y telefonía) | −28.5 % en régimen pleno | Pendiente del piloto; no medible con datos sintéticos |
| Tasa de aceptación de sugerencias | aprobadas / total de decisiones | `acn_feedback_total` | ≥ 70 % | Instrumentada; sin tráfico real |
| Tasa de edición | editadas / total | `acn_feedback_total` | Vigilar: alta = baja calidad; muy baja = *automation bias* | Instrumentada |
| Cobertura de escalamiento | casos sensibles escalados / casos sensibles | Recall sensible (muestra etiquetada) | ≥ 0.85 | 0.867 en test (v1.1.0) |

### 7.2 SLIs y SLOs

| SLI | Medición | SLO | Ventana | Línea base medida |
|---|---|---|---|---|
| Disponibilidad | `up{job="acn"}` y `/health` 200 | ≥ 99.5 % | 30 días | — (clúster local) |
| Latencia de `/suggest` | p95 de `acn_http_request_duration_seconds` | < 250 ms | 5 min | p95 local < 250 ms (prueba `test_latencia_p95`) |
| Errores | 5xx / total | < 1 % (alerta en 5 %) | 5 min | 0 en las pruebas |
| Modelo disponible | `acn_model_loaded` | 1 | continuo | 1 |
| Calidad del modelo | Accuracy y F1 macro en una muestra etiquetada mensual | ≥ 0.75 / ≥ 0.74 | mensual | 0.793 / 0.785 |

### 7.3 Calidad de datos, data drift y concept drift

| Señal | Tipo | Cómo se mide | Umbral | Dónde |
|---|---|---|---|---|
| Esquema, nulos, duplicados, balance, fuga y PII | Calidad de datos | `tests/data` (17 validaciones) | Falla = el PR queda bloqueado | CI, etapa 1 |
| Versión de datos | Trazabilidad | SHA-256 contra el manifiesto | Distinto = falla | CI, etapa 2 |
| PSI de motivos predichos | Drift de predicción | `drift_report.py` | > 0.10 moderado, > 0.25 significativo | Action semanal |
| PSI de longitud del mensaje | Drift de entrada | `drift_report.py` | Igual | Action semanal |
| Tasa OOV | Vocabulario nuevo | Tokens fuera del vocabulario | +5 pts | Action semanal |
| Confianza media y % de confianza baja | Degradación | `drift_report.py` y `acn_prediction_confidence` | −5 pts / +10 pts | Action y Prometheus |
| Accuracy y recall sensible de la muestra etiquetada | Concept drift | `drift_report.py` con etiquetas | < 0.75 / < 0.85 | Revisión mensual |

**Resultados reales del monitor (lotes simulados, n = 400):**

| Lote | Modelo | Veredicto | PSI de motivos | Recall sensible |
|---|---|---|---:|---:|
| estable | v1.0.0 | ESTABLE | 0.033 | 0.933 |
| ola_fraude | v1.0.0 | **DRIFT** | 0.564 | **0.730** |
| estable | v1.1.0 | ESTABLE | 0.050 | 0.944 |
| ola_fraude | v1.1.0 | **DRIFT** | 0.584 | 0.752 |

**Limitación observada:** la tasa OOV casi no cambió con el producto nuevo "NexaPay" (+1.3 pts), porque el vectorizador de caracteres absorbe el vocabulario nuevo. La señal que sí lo detectó fue el PSI de motivos predichos.

### 7.4 Equidad, sesgo y explicabilidad

- **Sesgo de representación:** la validación de datos exige un balance de clases ≤ 1.5:1 (los datos actuales están en 1:1). No hay atributos demográficos en el texto, así que no se puede medir equidad por segmento con datos sintéticos. En el piloto se propone medirla por región y canal sobre una muestra etiquetada.
- **Explicabilidad:** cada sugerencia cita sus fuentes (IDs de artículo) y muestra la confianza y las alternativas. El modelo lineal permite inspeccionar sus coeficientes.
- **Automation bias:** se vigila la tasa de aceptación; si la edición cae a casi 0, se activa una auditoría por muestreo.

## 8. Auditoría y trazabilidad

| Pregunta | Dónde se responde |
|---|---|
| ¿Quién cambió qué y cuándo? | Historial de Git y PRs (autor, revisión, fecha y CI asociado) |
| ¿Por qué? | Descripción del PR y `docs/optimizacion.md` (hallazgo → decisión) |
| ¿Con qué datos? | `data/DATA_VERSION.json` (`data_version` 8c3bdae2f381), etiqueta en MLflow y `model_metadata.json` |
| ¿Con qué modelo y parámetros? | Corrida de MLflow (parámetros, métricas, artefactos, `params.yaml`), `model_metadata.json` (SHA-256, commit) |
| ¿Qué versión corre en cada ambiente? | `k8s/overlays/*/kustomization.yaml` (tag), historial de Argo CD y `acn_build_info` en Grafana |
| ¿Qué sugirió la IA y qué decidió el agente? | Eventos `sugerencia_emitida` y `decision_agente` en `acn.audit` (request_id, id_sugerencia, intent, confianza, fuentes y versiones) |

Ejemplo de evento de auditoría (formato real que emite la API):

```json
{"ts": "2026-11-29T16:05:12.318+00:00", "event": "sugerencia_emitida", "request_id": "a1b2c3d4e5f6",
 "app_version": "3.1.0", "model_version": "1.1.0", "data_version": "8c3bdae2f381", "git_sha": "<commit>",
 "env": "staging", "id_sugerencia": "…", "intent": "posible_fraude", "confianza": 0.62,
 "confianza_baja": false, "escalamiento": true, "fuentes": ["KB-007", "KB-005"], "modo_generacion": "extractivo"}
```

**Retención propuesta:** 13 meses para eventos de auditoría (revisión anual) y 7 días para métricas en Prometheus local. En producción, las métricas se enviarían a almacenamiento de largo plazo.

## 9. Alertas, umbrales, responsables y respuesta a incidentes

| Alerta | Condición | Severidad | Responsable | Runbook |
|---|---|---|---|---|
| ACNServicioCaido | `up == 0` por 1 min | Crítica | Guardia de plataforma | RB-01 |
| ACNModeloNoCargado | `acn_model_loaded == 0` por 1 min | Crítica | Guardia de ML | RB-02 |
| ACNTasaErroresAlta | 5xx > 5 % por 5 min | Crítica | Guardia de plataforma | RB-03 |
| ACNLatenciaP95Alta | p95 de `/suggest` > 250 ms por 10 min | Advertencia | Plataforma | RB-03 |
| ACNConfianzaBajaElevada | > 60 % de confianza baja en 30 min (línea base 44 %) | Advertencia | Equipo de ML | RB-04 |
| ACNEscalamientosAtipicos | > 35 % de escalamientos en 1 h (línea base 21–23 %) | Advertencia | ML y Operaciones de fraude | RB-04 |
| ACNAceptacionBaja | Aceptación < 50 % en 1 día con ≥ 20 decisiones | Advertencia | Gobernanza de IA y Operaciones | RB-05 |
| Drift semanal | PSI > 0.25 o alerta de OOV o confianza | Issue automático | Equipo de ML | RB-04 |

**Procedimiento de incidentes:**

1. **Detectar:** alerta o issue.
2. **Clasificar severidad:** SEV1 si el servicio está caído o si los casos sensibles no se escalan; SEV2 si hay degradación.
3. **Mitigar primero:** rollback por Git (RB-06). Si falla el ACN, los agentes siguen operando sin asistente, como lo hacían antes del proyecto.
4. **Diagnosticar:** logs, métricas y auditoría con `request_id`.
5. **Corregir:** vía PR, con quality gate.
6. **Post-mortem** sin culpables en 5 días hábiles, con acciones registradas como issues.

## 10. Plan de optimización sustentado en resultados

| Paso | OPT-01 (ejecutada) | OPT-02 (siguiente) |
|---|---|---|
| Hallazgo | 8 de 30 fraudes se clasifican como aclaración; el recall sensible cae a 0.73 en la ola de fraude | La brecha en la ola de fraude persiste (0.75) por el vocabulario nuevo (NexaPay, QR) |
| Evidencia | `drift_ola_fraude_modelo_v100.md`, matriz de confusión, recall OOF de 0.74 | `drift_ola_fraude_modelo_v110.md` |
| Hipótesis | H1, escalar por umbral de P(sensible): **descartada** (sube 1.7 pts y la precisión baja a 0.58 OOF). H2, pesos de costo: **aceptada** | Reentrenar con una muestra etiquetada del vocabulario nuevo sube el recall del lote a ≥ 0.85 |
| Cambio aplicado | `sensitive_weight_grid`, selección por OOF y guardarraíl de precisión ≥ 0.70 | Nueva `data_version`, reentrenamiento vía PR |
| Antes / después | Accuracy 0.773→0.793 · F1 0.762→0.785 · Recall sensible 0.850→0.867 · Precisión sensible 0.81→0.75 · Recall@3 holdout 0.773→0.818 | Por medir |
| Decisión | Promover la v1.1.0 y aceptar el *trade-off* de +2 pts de escalamientos | Pendiente |

Detalle completo en `docs/optimizacion.md`. Además, el control negativo (PR #6, C = 0.01) muestra que el gate **rechaza** un cambio que baja la accuracy de 0.793 a 0.763.

## 11. Runbook operativo

**Arranque del entorno (una sola vez):**

```bash
brew install kind kubectl argocd && colima start --cpu 4 --memory 8
bash scripts/bootstrap_cluster.sh          # kind + Argo CD + app raíz
kubectl -n argocd get applications         # acn-staging, acn-prod, acn-monitoring: Synced / Healthy
```

**Validación de un ambiente:**

```bash
kubectl -n acn-staging port-forward svc/acn 8001:8000 &
curl -s localhost:8001/health                                   # {"status":"ok","modelo_cargado":true,...}
curl -s localhost:8001/api/v1/model/info | jq .version_modelo   # "1.1.0"
curl -s localhost:8001/metrics | grep acn_build_info
```

**Despliegue:**
- **Staging:** automático al hacer merge en `main` (CI etapa 4 → Argo CD).
- **Producción:** `bash scripts/promote.sh`, que abre el PR. Se revisa el checklist, se hace merge y Argo CD sincroniza `acn-prod`.

**RB-01 · Servicio caído.**
1. `kubectl -n <ns> get pods` y `describe` (ImagePullBackOff, CrashLoopBackOff).
2. `kubectl -n <ns> logs deploy/acn`.
3. Si el problema empezó tras un cambio, ir a RB-06.

**RB-02 · Modelo no cargado.**
1. Revisar en `/health` el campo `detalle`: hash distinto o artefacto ausente.
2. Verificar que la imagen corresponde a un commit que pasó el quality gate.
3. Ir a RB-06.

**RB-03 · Errores o latencia.**
1. Revisar en Grafana la ruta afectada y los recursos.
2. Escalar réplicas por PR en el overlay.
3. Si el problema empezó tras un cambio, ir a RB-06.

**RB-04 · Drift o degradación.**
1. Revisar el reporte de drift y el panel de distribución de motivos.
2. Pedir a Calidad una muestra etiquetada de ~200 casos.
3. Si el recall sensible es < 0.85 o la accuracy < 0.75: crear una rama de reentrenamiento con los datos nuevos, regenerar el manifiesto y abrir un PR. El gate decide.
4. Mientras tanto, reforzar con Operaciones la revisión manual de casos dudosos.

**RB-05 · Aceptación baja.**
1. Separar por motivo (`decision_agente` por `intent`).
2. Revisar los artículos de la base de conocimiento y el umbral de confianza.
3. Reforzar la capacitación (riesgo de adopción, Fase I).

**RB-06 · Rollback.**

```bash
git revert <commit del merge de promoción> && git push    # o un PR de revert
# Argo CD sincroniza la versión anterior; verificar:
kubectl -n acn-prod get deploy acn -o jsonpath='{.spec.template.spec.containers[0].image}'
# Emergencia (no persistente: selfHeal lo revertirá si Git no cambia):
argocd app rollback acn-prod <ID de historial>
```

**Reentrenamiento:**

```bash
git switch -c feature/reentreno-<fecha>
# actualizar datos -> python training/data_manifest.py
python training/train.py           # registra en MLflow y escribe model/artifacts
python scripts/quality_gate.py --candidate model/artifacts/metrics.json --champion <métricas de main>
git commit -am "..." && git push && gh pr create
```

**Recuperación ante falla total del clúster:** el estado completo está en Git. Basta `kind delete cluster --name acn && bash scripts/bootstrap_cluster.sh`; Argo CD recrea los tres ambientes.

## 12. Limitaciones, riesgos y trabajo futuro

| Riesgo o limitación | Prob. | Impacto | Mitigación actual | Trabajo futuro |
|---|---|---|---|---|
| Datos sintéticos: las métricas no garantizan desempeño real | Alta | Alto | Monitoreo y validación en el piloto de 90 días (Fase I) | Muestra real anonimizada y etiquetada |
| Vocabulario nuevo (productos) degrada el recall sensible | Media | Alto | Alertas de drift y escalamiento | OPT-02: reentrenamiento con muestra etiquetada; embeddings multilingües |
| Estado en memoria (IDs de sugerencia y KPI) entre réplicas | Alta | Medio | `sessionAffinity: ClientIP` | Redis o base de datos para feedback y auditoría |
| Un solo autor: el PR no tiene revisor independiente | Alta | Medio | CI y quality gate obligatorios | Protección de rama con revisor del equipo |
| Sin autenticación de usuarios | — | Alto | Red local | Entra ID / OIDC y RBAC por rol |
| Clúster local (kind), no alta disponibilidad | — | Medio | Recreación desde Git en minutos | AKS o Container Apps con el mismo flujo GitOps |
| Recuperador léxico (holdout 0.82) | Media | Medio | El agente ve 3 fuentes | Embeddings semánticos |
| Métricas de Prometheus efímeras (`emptyDir`) | — | Bajo | Retención de 7 días | Volumen persistente / Thanos |

**Incidentes reales de la Fase III:**

| ID | Síntoma | Causa raíz | Corrección | Prevención |
|---|---|---|---|---|
| INC-01 | Pods en `ErrImagePull: no match for platform in manifest` tras la primera sincronización | La imagen era solo amd64 y el nodo kind es arm64; además, el tag 3.0.0 nunca se publicó (corrida cancelada) | PR #7: imagen multi-arquitectura con buildx; promoción PR #8 | CI verifica que el manifiesto tenga amd64 y arm64 |
| INC-02 | El panel de escalamientos marcaba 194 %; Prometheus veía 1 de 2 réplicas; el panel de errores 5xx decía *No data* | Series nuevas pierden su primer conteo en `increase()`; se raspaba el Service con afinidad de sesión | PR #9: series inicializadas en 0, descubrimiento por pod con RBAC, `or vector(0)` | Prueba `test_series_inicializadas_en_cero`; panel de *targets* por pod |

**Simulacro de rollback (RB-06), ejecutado el 29-nov-2026:**
1. Producción estaba en `sha-838a0fd`, app 3.2.0 (PR #10).
2. Se hizo `git revert` del merge en el PR #11.
3. Argo CD sincronizó solo: producción volvió a `sha-c058af1`, app 3.1.0, *Synced/Healthy*.
4. Tardó **19 s** desde el merge, sin comandos manuales en el clúster.

La evidencia está en `06_Evidencias/gitops/05_rollback_antes.txt` y `05_rollback_despues.txt`.

**Lección aprendida de proceso:** al fusionar PRs apilados con borrado automático de ramas, GitHub cerró los PRs dependientes (#2 y #4). Se reabrieron, se reasignaron a `main` y se documentó la nota en cada PR. La regla queda así: fusionar PRs apilados sin borrar ramas y reasignar la base antes de fusionar.
