# Guion de presentación (10 minutos) — ACN Fase III

**Formato:** 11 diapositivas · 10:00 min (rango 8–12) · audiencia mixta (negocio, técnica, reclutamiento).
**Regla de oro:** cada diapositiva tiene una sola idea, una evidencia real y una frase de transición.

| # | Diapositiva | Tiempo | Acumulado | Criterio |
|---|---|---:|---:|---|
| 1 | De un business case a un sistema de IA operable | 0:40 | 0:40 | 4 |
| 2 | El problema y su valor | 0:50 | 1:30 | 3, 4 |
| 3 | Punto de partida y objetivos de la Fase III | 0:40 | 2:10 | 3 |
| 4 | Arquitectura MLOps + GitOps | 1:10 | 3:20 | 1 |
| 5 | CI/CD con quality gate (demo en verde y en rojo) | 1:10 | 4:30 | 1 |
| 6 | GitOps: promoción, rollback e incidente INC-01 | 1:10 | 5:40 | 1, 2 |
| 7 | Monitoreo y auditoría en tres capas | 0:50 | 6:30 | 2 |
| 8 | Drift: el hallazgo | 0:50 | 7:20 | 2 |
| 9 | Optimización OPT-01: antes y después | 1:00 | 8:20 | 2 |
| 10 | Resultados, límites y siguientes pasos | 0:50 | 9:10 | 3, 4 |
| 11 | Cierre: lo que esto demuestra | 0:50 | 10:00 | 4 |

---

### 1 · De un business case a un sistema de IA operable (0:40)
**En pantalla:** título, nombre, logo del repositorio y la frase: *"Un modelo en producción no es el final: es el inicio de su operación."*
**Guion:**
> "Buenos días. En la Fase I justifiqué un asistente de IA para el centro de contacto de NexaBank, un banco regional ficticio. En la Fase II lo construí. Hoy les muestro la parte que casi nunca se ve en los demos: cómo ese modelo se prueba, se despliega, se vigila y se mejora con datos, de forma automática y auditable."

**Transición:** "Empiezo por qué vale la pena."

### 2 · El problema y su valor (0:50)
**En pantalla:** 10 min por interacción (7 de atención + 3 de documentación), $66 M MXN al año, meta de −28.5 %, ROI de 296 %. Escenario pesimista con VAN ≈ 0.
**Guion:**
> "Trescientos agentes pasan el 30 % de su tiempo documentando. El ACN clasifica el motivo, sugiere una respuesta con fuentes autorizadas y resume el caso; siempre aprueba un humano. El dato estratégico es este: en el escenario pesimista el VAN es cero. La viabilidad depende de la adopción y de la confianza en el modelo, no solo de la tecnología. Por eso la Fase III es sobre confianza operable."

**Transición:** "¿De dónde partí?"

### 3 · Punto de partida y objetivos (0:40)
**En pantalla:** la tabla "había / faltaba" y los objetivos O1–O4.
**Guion:**
> "Tenía una API, un frontend, Docker y 100 pruebas. Me faltaba todo lo que hace operable a un modelo: versionado, quality gate, ambientes, rollback, monitoreo del modelo y un ciclo de mejora. Me puse cuatro objetivos medibles."

**Transición:** "Esta es la arquitectura que los cumple."

### 4 · Arquitectura MLOps + GitOps (1:10)
**En pantalla:** el diagrama de arquitectura (PR → CI → MLflow/GHCR → Git → Argo CD → staging/prod → monitoreo → hallazgos → PR).
**Guion:**
> "Todo empieza en un pull request. CI prueba, valida datos, reentrena, registra en MLflow y aplica un quality gate. Si pasa, publica la imagen y actualiza el ambiente de staging en Git. Argo CD, dentro de Kubernetes, ve ese cambio y sincroniza. Producción solo cambia con un PR de promoción aprobado. Elegí GitOps de tipo *pull* porque el clúster converge a Git: la auditoría y el rollback vienen incluidos, y no hay credenciales del clúster en CI. Todo cuesta cero pesos: GitHub, GHCR, kind y software libre."

**Transición:** "Veamos el pipeline en acción, cuando aprueba y cuando bloquea."

### 5 · CI/CD con quality gate (1:10)
**En pantalla:** captura de las 4 etapas en verde y captura del PR #6 en rojo con la tabla del gate.
**Guion:**
> "Son cuatro etapas: calidad con 112 pruebas y 17 validaciones de datos; modelo con reentrenamiento y quality gate; contenedor con pruebas de integración; y GitOps. El gate tiene tres reglas: mínimos de negocio, no regresión frente al modelo en producción y reproducibilidad. La reproducibilidad es exacta: el CI en Linux reproduce las métricas de la Fase II al cuarto decimal. Y para demostrar que el gate no es decorativo, abrí un PR con un modelo degradado: la accuracy bajó de 0.79 a 0.76 y el pipeline lo bloqueó."

**Transición:** "Cuando algo pasa el gate, ¿cómo llega a producción y cómo se revierte?"

### 6 · GitOps: promoción, rollback e INC-01 (1:10)
**En pantalla:** Argo CD con 3 apps *Synced/Healthy*, el PR de promoción, el PR de revert y la línea de tiempo de INC-01.
**Guion:**
> "Producción se promueve con un script que abre un PR con checklist. Al hacer merge, Argo CD actualiza producción con un rolling update sin corte. El rollback es un `git revert`: lo hice, y en 19 segundos Argo CD regresó producción a la versión anterior, sin tocar el clúster. También tuve un incidente real: al primer despliegue los pods fallaron con 'no match for platform'. La causa raíz era que CI construía solo para amd64 y mi nodo es ARM. Lo corregí con una imagen multi-arquitectura y agregué una verificación en CI para que no se repita."

**Transición:** "Desplegar es la mitad; la otra mitad es saber si sigue funcionando."

### 7 · Monitoreo y auditoría (0:50)
**En pantalla:** el dashboard de Grafana y un evento de auditoría JSON.
**Guion:**
> "Monitoreo tres capas en un solo tablero. Operación: disponibilidad, latencia p95 contra un SLO de 250 ms y errores. Modelo: distribución de motivos, confianza y escalamientos. Negocio: la tasa de aceptación de sugerencias, que es el riesgo número uno de la Fase I. Hay siete alertas y cada una tiene su runbook. Y cada sugerencia deja un evento de auditoría con la versión de modelo, datos y código, sin guardar el texto del cliente."

**Transición:** "Ese monitoreo me dio el hallazgo más importante del proyecto."

### 8 · Drift: el hallazgo (0:50)
**En pantalla:** la tabla estable contra ola de fraude (PSI 0.033 contra 0.564; recall 0.93 contra 0.73).
**Guion:**
> "Simulé dos meses de tráfico. En uno normal, todo estable. En una ola de fraude con un producto nuevo, el PSI de motivos sube a 0.56 y, con una muestra etiquetada, el recall de casos sensibles cae a 0.73. Es decir, uno de cada cuatro fraudes no se escalaría. Un hallazgo incómodo: la señal de vocabulario nuevo no lo detectó; el PSI sí. Por eso no confío en una sola señal."

**Transición:** "¿Qué hice con ese hallazgo?"

### 9 · Optimización OPT-01 (1:00)
**En pantalla:** las hipótesis H1 (descartada) y H2 (aceptada), y la tabla antes/después.
**Guion:**
> "Probé dos hipótesis, eligiendo siempre con validación cruzada y sin tocar el conjunto de prueba. La primera, escalar por umbral de probabilidad, la descarté: casi no subía el recall y disparaba falsos escalamientos. La segunda, aprendizaje sensible al costo, funcionó. La versión 1.1.0 sube la accuracy de 0.77 a 0.79, el F1 de 0.76 a 0.78, el recall sensible de 0.85 a 0.87 y el Recall@3 del recuperador de 0.77 a 0.82. El costo es más escalamientos de menos de lo justo: la precisión sensible baja de 0.81 a 0.75. Lo acepto porque un escalamiento de más cuesta minutos y un fraude no escalado cuesta dinero y confianza. Y digo con honestidad que, en la ola de fraude, solo mejoró a 0.75: la siguiente iteración es reentrenar con datos etiquetados del producto nuevo."

**Transición:** "Cierro con lo que está probado y lo que falta."

### 10 · Resultados, límites y siguientes pasos (0:50)
**En pantalla:** la tabla "comprobado / por validar" y la hoja de ruta 0–3, 3–6 y 6+ meses.
**Guion:**
> "Lo que está comprobado: el pipeline de extremo a extremo, la reproducibilidad, el gate, el despliegue y rollback por Git, el drift detectado y una mejora medida. Lo que no puedo afirmar: la reducción real de tiempo, porque los datos son sintéticos; eso lo valida el piloto de 90 días. La hoja de ruta: piloto y reentrenamiento, después AKS con el mismo flujo GitOps, y luego despliegues canary comparando la tasa de aceptación."

**Transición:** "Para terminar…"

### 11 · Cierre (0:50)
**En pantalla:** tres ideas (automatizado, auditable, mejorable con datos), la URL del repositorio y un QR.
**Guion:**
> "El valor de un modelo no está en su métrica del día uno, sino en la capacidad de saber cuándo deja de funcionar y corregirlo sin romper nada. Este proyecto demuestra eso: un pipeline automatizado, una operación auditable y mejoras basadas en evidencia, con control humano en cada decisión sensible. Gracias. Con gusto respondo sus preguntas."

---

## Preparación y ensayo

- [ ] Ensayar 2 veces con cronómetro; si pasa de 10:30, recortar las diapositivas 3 y 7.
- [ ] Tener abiertas en pestañas, como respaldo: Actions (corrida verde y PR #6), Argo CD, Grafana y MLflow.
- [ ] Demo en vivo opcional (máx. 60 s, dentro de la diapositiva 6): `kubectl -n argocd get applications` y `curl /health`.
- [ ] Plan B si falla la demo: las capturas ya están en las diapositivas.
- [ ] Repasar las preguntas 8, 10, 15, 16 y 19 de `docs/entrevista.md`.
