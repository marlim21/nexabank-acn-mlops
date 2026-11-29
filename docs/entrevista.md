# Simulación de entrevista técnica-estratégica — ACN

**Fase III · Preparación para la industria**
**Elaborado por:** Martin Limon · Noviembre 2026

Formato de cada pregunta:
- **Breve:** respuesta de 30 a 45 segundos para la entrevista.
- **Ampliada:** detalle técnico para cuando el entrevistador profundiza.

Las cifras citadas son las medidas en el proyecto. NexaBank es ficticia y los datos son sintéticos; reconocerlo de entrada da credibilidad.

---

## A. Problema y valor de negocio

### 1. ¿Qué problema resuelve tu proyecto y por qué importa?
**Breve:** Un banco regional con 300 agentes gasta unos $66 M MXN al año en su centro de contacto, y el 30 % del tiempo por interacción se va en documentar a mano. El ACN clasifica el motivo, sugiere una respuesta basada en la base de conocimiento autorizada y resume el caso para el CRM. Siempre aprueba un humano. La meta es reducir 28.5 % el tiempo por interacción sin despidos: absorber el crecimiento sin crecer la plantilla al mismo ritmo.
**Ampliada:** El *business case* da un ROI de 296 % a 3 años y un payback de 1.4 años en el escenario base. El escenario pesimista queda en equilibrio (VAN ≈ 0), y eso me enseñó que la viabilidad depende más de la **adopción** que de la tecnología. Por eso la tasa de aceptación de sugerencias es una métrica de primera clase en el monitoreo.

### 2. ¿Cómo justificarías el costo de toda esta infraestructura MLOps?
**Breve:** La infraestructura de la Fase III costó $0: GitHub, GHCR, kind y software libre. En un banco real, el costo de la plataforma es pequeño frente a lo que protege. El sistema sostiene un beneficio de ~$19 M MXN al año en régimen pleno, y un solo fraude no escalado o un despliegue roto en horario pico cuesta más que el pipeline.
**Ampliada:** El análisis de sensibilidad de la Fase I muestra que la variable que más mueve el ROI es la reducción real de tiempo (±207 pp). El monitoreo convierte esa variable en un dato medible en el piloto en lugar de un supuesto, y el quality gate evita regresiones que la erosionen. Llevar esto a la nube (AKS o Container Apps) costaría unos miles de pesos al mes, comparado con un costo recurrente del proyecto de $3.6 M al año.

### 3. ¿Cómo sabrás si el proyecto tuvo éxito?
**Breve:** Con tres niveles de métricas. Negocio: tiempo por interacción y tasa de aceptación en el piloto de 90 días. Modelo: accuracy, F1 y sobre todo el recall de casos sensibles en una muestra etiquetada mensual. Operación: disponibilidad, latencia p95 < 250 ms y errores < 1 %. Todo está instrumentado; lo que no puedo afirmar todavía es la reducción real de tiempo, porque no hay tráfico real.

## B. Datos y modelado

### 4. ¿Por qué TF-IDF y regresión logística y no un LLM o BERT?
**Breve:** Elegí la complejidad que el problema pedía. Es texto corto en español con 10 clases: el modelo lineal da F1 de 0.785, latencia de milisegundos sin GPU, es explicable y es reproducible. El LLM es opcional y solo redacta sobre fuentes recuperadas. Un modelo más grande sin datos reales sería sobreingeniería.
**Ampliada:** El modelo combina n-gramas de palabras 1-2 y de caracteres 3-5, lo que da robustez a errores ortográficos y a la falta de acentos. Mi primer candidato a mejora es el **recuperador** con embeddings multilingües, porque su Recall@3 en holdout (0.82) es la brecha medida más clara. La arquitectura modular permite cambiarlo sin tocar el resto.

### 5. Tus datos son sintéticos. ¿Qué tan confiables son tus métricas?
**Breve:** Miden capacidad de generalización a redacciones nuevas, no desempeño real. Separé train y test por *frase núcleo* para evitar fuga; una prueba de datos lo verifica en cada PR. Lo presento como evidencia de ingeniería, y el piloto con datos reales anonimizados es la condición para escalar.

### 6. ¿Cómo evitas la fuga de datos (*data leakage*)?
**Breve:**
- La partición es por frase núcleo y la validación cruzada es agrupada (`StratifiedGroupKFold`).
- Los hiperparámetros, el umbral de confianza y el peso sensible se eligen **solo** con predicciones *out-of-fold* de entrenamiento.
- El conjunto de prueba se usa una sola vez, para reportar.
- En CI, una prueba falla si train y test comparten frases núcleo o textos.

### 7. ¿Qué riesgos éticos identificaste y cómo los mitigaste?
**Breve:**
- **Automation bias:** se mide la tasa de aceptación y edición, con alerta.
- **Alucinación:** el sistema es extractivo, cita fuentes y requiere aprobación humana.
- **Privacidad:** los datos se enmascaran y no se registra el texto del cliente; hay una prueba que lo verifica.
- **Casos de alto impacto (fraude y quejas):** escalamiento obligatorio.
- **Sesgo:** se valida el balance de clases. No pude medir equidad por segmento con datos sintéticos, y lo declaro como pendiente del piloto.

## C. MLOps y GitOps

### 8. ¿Por qué esta arquitectura?
**Breve:** Porque cada pieza responde a un riesgo concreto. CI con quality gate evita promover un modelo peor. MLflow y el manifiesto de datos permiten reproducir cualquier versión. GitOps con Argo CD hace que el clúster sea igual a Git, lo que da auditoría y rollback gratis. Prometheus y el reporte de drift detectan la degradación. Elegí lo mínimo que cumple esos objetivos, sin sobrearquitectura.
**Ampliada:** Descarté tres opciones:
- **Push con `kubectl` desde CI:** credenciales del clúster en CI y sin corrección de deriva.
- **Helm:** demasiado para dos ambientes.
- **DVC:** necesita un remoto; con datos de KB, el hash SHA-256 en Git da la misma trazabilidad.

Los cambios a producción solo entran por un PR de promoción, igual que el ACN exige un humano antes de enviar una respuesta.

### 9. ¿Cómo aseguras la reproducibilidad?
**Breve:**
- Dependencias fijadas, Python 3.13 y scikit-learn 1.9.1.
- Semilla única y parámetros en `params.yaml`.
- Versión de datos por hash.
- El CI reentrena en Linux y verifica que las métricas coincidan con el artefacto versionado con tolerancia de ±0.0001. Coinciden exactamente con las de la Fase II.
**Ampliada:** No comparo el hash del `.joblib`, porque cambia entre plataformas aunque el modelo sea equivalente. Comparo métricas, que es lo que importa. Cada corrida en MLflow guarda commit, `data_version`, parámetros y artefactos.

### 10. ¿Qué hace exactamente tu quality gate?
**Breve:** Aplica tres reglas:
- **Mínimos de negocio:** accuracy ≥ 0.75, F1 ≥ 0.74, recall sensible ≥ 0.85, Recall@3 ≥ 0.90 y precisión sensible ≥ 0.70.
- **No regresión** frente al campeón de `main`, con tolerancia de 0.01.
- **Reproducibilidad.**

Si falla, el job falla y el PR queda bloqueado. Lo comprobé con un control negativo: C = 0.01 bajó la accuracy a 0.763 y el gate lo rechazó (PR #6).

### 11. ¿Cómo se promueve un modelo de staging a producción?
**Breve:** Cada merge a `main` publica la imagen con el tag `sha-xxxxxxx` y CI actualiza el overlay de staging; Argo CD sincroniza. Para producción, `promote.sh` abre un PR con checklist (CI verde, staging sano, smoke test, sin alertas). Al aprobarlo, Argo CD sincroniza producción con un rolling update sin corte.

## D. Despliegue, escalabilidad y seguridad

### 12. ¿Cómo haces rollback?
**Breve:** Con `git revert` del commit de promoción, y queda auditado en Git. Lo ensayé: Argo CD regresó producción de v3.2.0 a v3.1.0 en 19 segundos. En emergencia existe `argocd app rollback`, pero es temporal, porque `selfHeal` vuelve a lo que diga Git. Por eso el camino correcto es siempre Git.

### 13. ¿Cómo harías crecer esta solución?
**Breve:**
- **Horizontalmente:** más réplicas y un HPA por CPU o latencia. El modelo pesa 330 KB y no necesita GPU.
- **Estado:** antes de escalar, muevo el estado de sugerencias a Redis, porque hoy vive en memoria y uso afinidad de sesión.
- **Organizacionalmente:** el mismo flujo GitOps se lleva a AKS. Agrego OIDC, Sealed Secrets y un registro de modelos con aprobaciones, y reutilizo la plataforma para otros casos de uso, como la detección temprana de quejas.

### 14. ¿Cómo gestionas secretos y seguridad?
**Breve:**
- **Secretos:** ninguno en Git; la API key opcional es un Secret creado fuera del repo y CI usa solo `GITHUB_TOKEN` con permisos mínimos por job.
- **Contenedor:** corre sin root, con FS de solo lectura y sin capabilities.
- **Argo CD:** un AppProject limita repositorio y namespaces.
- **Pendientes para producción real:** autenticación de usuarios, TLS y NetworkPolicies. Están listados y no los oculto.

## E. Monitoreo, auditoría y optimización

### 15. ¿Qué harías si el modelo presenta drift?
**Breve:** Sigo el runbook RB-04:
1. Confirmo con el reporte de drift (PSI, confianza) y el panel de distribución de motivos.
2. Pido una muestra etiquetada para medir concept drift.
3. Si el recall sensible baja de 0.85, reentreno con los datos nuevos vía PR; el gate decide.
4. Mientras tanto, refuerzo la revisión humana.

Lo probé: en una ola de fraude simulada, el PSI subió a 0.56 y el recall sensible bajó a 0.73.
**Ampliada:** Distingo el drift de predicción (PSI de motivos, sin etiquetas) del concept drift (accuracy y recall con etiquetas). Un hallazgo honesto: la tasa OOV casi no detectó el producto nuevo "NexaPay", porque los n-gramas de caracteres lo absorben. Por eso no dependo de una sola señal.

### 16. Cuéntame una optimización basada en datos.
**Breve:** El drift reveló que el error más costoso, un fraude no escalado, empeora bajo presión.
- **Primera hipótesis, descartada:** escalar por umbral de probabilidad. Subía el recall 1.7 pts pero la precisión bajaba a 0.58.
- **Segunda hipótesis, aceptada:** aprendizaje sensible al costo, con C y peso elegidos solo por OOF.

Resultado en test:

| Métrica | v1.0.0 | v1.1.0 |
|---|---:|---:|
| Accuracy | 0.773 | 0.793 |
| F1 | 0.762 | 0.785 |
| Recall sensible | 0.85 | 0.867 |
| Recall@3 holdout | 0.773 | 0.818 |
| Precisión sensible | 0.81 | 0.75 |

Acepté el *trade-off* de precisión porque un escalamiento de más cuesta minutos y un fraude no escalado cuesta dinero.
**Ampliada:** En la ola de fraude, la mejora fue de solo 0.73 a 0.75. Lo reporto así y dejo definida la OPT-02: reentrenar con una muestra etiquetada del vocabulario nuevo.

### 17. ¿Cómo auditas una sugerencia específica?
**Breve:** Con el `request_id` encuentro el evento `sugerencia_emitida`. Ahí están motivo, confianza, fuentes citadas, versión de app, modelo y datos, y commit. El evento `decision_agente` dice qué hizo el humano. Con el commit voy al PR (quién y por qué) y con el `data_version` a la corrida de MLflow (con qué datos y parámetros). Nunca se registra el texto del cliente.

## F. Gestión de proyecto, riesgos y decisiones

### 18. ¿Cuál fue la decisión más difícil y qué alternativa descartaste?
**Breve:** No desplegar en Azure en esta fase. Ya tenía el manual de la Fase II, pero con el plazo y el costo preferí un GitOps real en Kubernetes local, con evidencia auténtica de sincronización y rollback, antes que un despliegue en nube a medias. El flujo es portable: cambiar kind por AKS es cambiar el destino de Argo CD.

### 19. ¿Algo salió mal? ¿Qué aprendiste?
**Breve:** Sí, y lo documenté como incidentes. INC-01: el primer despliegue falló porque la imagen era solo amd64 y el nodo es ARM; lo corregí con una imagen multi-arquitectura y una verificación en CI. INC-02: el dashboard marcaba 194 % de escalamientos porque Prometheus pierde el primer conteo de series nuevas; inicialicé los contadores en 0 y pasé a raspar cada pod. Además, Al fusionar PRs apilados con borrado automático de ramas, GitHub cerró los PRs dependientes. Los reabrí, los reasigné a `main` y dejé la nota en cada PR. Lo documenté como lección: con PRs apilados no se borran ramas y se reasigna la base antes de fusionar. También descarté una hipótesis de optimización con datos. Prefiero mostrar iteraciones reales.

### 20. ¿Cuáles son los principales riesgos que quedan?
**Breve:** Hay cuatro:
- **Desempeño con datos reales:** se mitiga con el piloto de 90 días.
- **Adopción** (el factor que más pesa en el ROI): se mitiga con el KPI de aceptación y gestión del cambio.
- **Vocabulario nuevo:** se mitiga con el monitoreo de drift y la OPT-02.
- **Seguridad para producción real:** autenticación y gestión de secretos administrada.

Todos tienen dueño y un trigger medible.

## G. Tendencias de mercado en IA

### 21. ¿Cómo se relaciona tu proyecto con las tendencias actuales de IA en banca?
**Breve:** La tendencia es pasar de pilotos de IA generativa a **IA operada con gobernanza**: agentes y copilotos con humano en el ciclo, evaluación continua, trazabilidad y controles de riesgo de modelo. El ACN sigue ese patrón: RAG con fuentes citadas, *human-in-the-loop*, auditoría por versión y quality gates. Además, el diseño modular evita depender de un solo proveedor de LLM.

### 22. ¿Por qué no usar un agente de IA autónomo que resuelva el caso completo?
**Breve:** En banca, la autonomía debe ser proporcional al riesgo y a la evidencia. Con fraude, reclamaciones y datos personales, la regulación y la confianza exigen un humano responsable. El camino es ampliar la autonomía por etapas, solo en motivos de bajo riesgo y alta confianza, y cuando el monitoreo demuestre aceptación alta y errores bajos. La infraestructura de métricas y auditoría es precisamente lo que permite dar ese paso con datos.

### 23. ¿Qué cambiarías si tuvieras seis meses más?
**Breve:**
1. Piloto con datos reales anonimizados y medición del tiempo por interacción.
2. Embeddings semánticos en el recuperador.
3. Despliegue en AKS con el mismo GitOps, OIDC y Sealed Secrets.
4. Persistir feedback y auditoría en una base de datos.
5. Despliegue *canary* con Argo Rollouts, comparando la tasa de aceptación entre versiones.
6. Evaluación continua del modo LLM con un conjunto dorado.

---

## Preguntas de práctica (sin respuesta modelo)

1. Si el CFO te pide recortar 50 % del presupuesto recurrente, ¿qué conservas y qué eliminas?
2. ¿Qué métrica te haría detener el piloto?
3. ¿Cómo explicarías el quality gate a un auditor de riesgo de modelo?
4. Un agente reporta una sugerencia incorrecta sobre un fraude: recorre el proceso completo.

## Registro de la simulación (llenar al practicar)

| Fecha | Modalidad (grabación / en vivo / con compañero) | Duración | Preguntas practicadas | Autoevaluación (1-5) | Mejora para la siguiente |
|---|---|---|---|---|---|
| | | | | | |
