"""Genera el deck de la presentación de la Fase III (11 diapositivas + notas del presentador).

Las notas se toman del guion `docs/presentacion_guion.md` (bloques "Guion" y "Transición").
Uso: python scripts/build_deck.py <ruta_salida.pptx>
Requiere: python-pptx.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
EVID = ROOT.parent / "06_Evidencias"
IMG = ROOT / "docs" / "img"
REPO = "github.com/marlim21/nexabank-acn-mlops"

NAVY = RGBColor(0x1F, 0x3A, 0x5F)
TEAL = RGBColor(0x0F, 0x8B, 0x7A)
RED = RGBColor(0xB0, 0x3A, 0x2E)
GRAY = RGBColor(0x5F, 0x66, 0x6D)
LIGHT = RGBColor(0xEE, 0xF2, 0xF6)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
DARK = RGBColor(0x22, 0x26, 0x2B)

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]


def notes_from_script() -> list[str]:
    text = (ROOT / "docs" / "presentacion_guion.md").read_text(encoding="utf-8")
    sections = re.split(r"\n### \d+ · ", text)[1:]
    notes = []
    for sec in sections:
        title = sec.splitlines()[0]
        guion = re.search(r"\*\*Guion:\*\*\s*\n> \"?(.+?)\"?\n", sec, re.S)
        trans = re.search(r"\*\*Transición:\*\*\s*(.+)", sec)
        body = f"[{title}]\n\n" + (guion.group(1).strip().strip('"') if guion else "")
        if trans:
            body += f"\n\nTransición: {trans.group(1).strip()}"
        notes.append(body)
    return notes


def text(slide, x, y, w, h, s, size=18, bold=False, color=DARK, align=PP_ALIGN.LEFT):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, line in enumerate(s.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = line
        p.alignment = align
        p.font.size, p.font.bold, p.font.color.rgb, p.font.name = Pt(size), bold, color, "Calibri"
        p.space_after = Pt(6)
    return tb


def bullets(slide, x, y, w, h, items, size=17, color=DARK):
    return text(slide, x, y, w, h, "\n".join(f"• {i}" for i in items), size=size, color=color)


def box(slide, x, y, w, h, label, fill=NAVY, fg=WHITE, size=14, shape=MSO_SHAPE.ROUNDED_RECTANGLE):
    sh = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill
    sh.line.fill.background()
    tf = sh.text_frame
    tf.word_wrap = True
    for i, line in enumerate(label.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = line
        p.alignment = PP_ALIGN.CENTER
        p.font.size, p.font.color.rgb, p.font.name = Pt(size if i else size), fg, "Calibri"
        p.font.bold = i == 0
    return sh


def arrow(slide, x1, y1, x2, y2, color=GRAY):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb, c.line.width = color, Pt(2)
    ln = c.line._get_or_add_ln()
    tail = ln.makeelement("{http://schemas.openxmlformats.org/drawingml/2006/main}tailEnd", {"type": "triangle"})
    ln.append(tail)


def table(slide, x, y, w, rows, col_w=None, size=14, header=NAVY, row_h=0.42):
    shp = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(row_h * len(rows)))
    tbl = shp.table
    if col_w:
        for i, cw in enumerate(col_w):
            tbl.columns[i].width = Inches(cw)
    for r, row in enumerate(rows):
        for c, val in enumerate(row):
            cell = tbl.cell(r, c)
            cell.text = str(val)
            p = cell.text_frame.paragraphs[0]
            p.font.size, p.font.name = Pt(size), "Calibri"
            p.alignment = PP_ALIGN.LEFT if c == 0 else PP_ALIGN.CENTER
            cell.fill.solid()
            if r == 0:
                cell.fill.fore_color.rgb = header
                p.font.bold, p.font.color.rgb = True, WHITE
            else:
                cell.fill.fore_color.rgb = LIGHT if r % 2 else WHITE
                p.font.color.rgb = DARK
    return tbl


def image(slide, path: Path, x, y, max_w, max_h, crop_bottom=0.0):
    pic = slide.shapes.add_picture(str(path), Inches(x), Inches(y))
    pic.crop_bottom = crop_bottom
    ratio = pic.width / (pic.height * (1 - crop_bottom))
    w, h = Inches(max_w), Inches(max_w) / ratio
    if h > Inches(max_h):
        h, w = Inches(max_h), Inches(max_h) * ratio
    pic.width, pic.height = Emu(int(w)), Emu(int(h))
    pic.line.color.rgb, pic.line.width = RGBColor(0xC8, 0xCE, 0xD4), Pt(0.75)
    return pic


def slide_base(n, title, kicker, criterio):
    s = prs.slides.add_slide(BLANK)
    band = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(0.12))
    band.fill.solid()
    band.fill.fore_color.rgb = TEAL
    band.line.fill.background()
    text(s, 0.6, 0.35, 12, 0.8, title, size=30, bold=True, color=NAVY)
    text(s, 0.6, 1.08, 12, 0.5, kicker, size=16, color=GRAY)
    text(s, 0.6, 7.0, 9, 0.4, f"ACN · Fase III · {REPO}", size=10, color=GRAY)
    text(s, 10.2, 7.0, 2.6, 0.4, f"Criterio {criterio} · {n}/11", size=10, color=GRAY, align=PP_ALIGN.RIGHT)
    return s


NOTES = notes_from_script()

# 1 · Portada
s = prs.slides.add_slide(BLANK)
bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
bg.fill.solid()
bg.fill.fore_color.rgb = NAVY
bg.line.fill.background()
text(s, 0.9, 1.6, 11.5, 1.6, "De un business case a un sistema de IA operable", size=44, bold=True, color=WHITE)
text(s, 0.9, 3.25, 11.5, 0.8, "Asistente Cognitivo NexaBank (ACN) · Fase III: MLOps, GitOps, monitoreo y optimización", size=22, color=RGBColor(0xC9, 0xE4, 0xE0))
text(s, 0.9, 4.4, 11.5, 0.8, "“Un modelo en producción no es el final: es el inicio de su operación.”", size=20, color=WHITE)
text(s, 0.9, 6.1, 11.5, 0.9, f"Martin Limon · Gestión de proyectos de IA · Noviembre 2026\n{REPO}", size=15, color=RGBColor(0xC9, 0xE4, 0xE0))

# 2 · Problema y valor
s = slide_base(2, "El problema y su valor", "300 agentes dedican el 30 % de su tiempo a documentar; el ACN asiste y un humano siempre aprueba", "3, 4")
kpis = [("10 min", "por interacción\n(7 atención + 3 documentación)"), ("$66 M MXN", "costo anual del proceso"),
        ("−28.5 %", "meta de reducción\nde tiempo"), ("ROI 296 %", "escenario base\n(business case, Fase I)")]
for i, (v, d) in enumerate(kpis):
    box(s, 0.6 + i * 3.1, 1.9, 2.85, 1.9, f"{v}\n{d}", fill=NAVY if i < 3 else TEAL, size=26 if False else 16)
    s.shapes[-1].text_frame.paragraphs[0].font.size = Pt(30)
box(s, 0.6, 4.3, 12.15, 1.1, "Dato estratégico: en el escenario pesimista el VAN ≈ 0\nLa viabilidad depende de la adopción y la confianza en el modelo, no solo de la tecnología", fill=LIGHT, fg=NAVY, size=17)
bullets(s, 0.6, 5.65, 12, 1.2, ["Por eso la Fase III es sobre confianza operable: probar, desplegar, vigilar y mejorar el modelo de forma automática y auditable."], size=17)

# 3 · Punto de partida
s = slide_base(3, "Punto de partida y objetivos de la Fase III", "Había una aplicación funcional, pero todavía no un sistema operable", "3")
table(s, 0.6, 1.8, 7.0, [["Había (Fase II)", "Faltaba"],
                          ["API FastAPI, frontend y Docker", "Versionado de datos y experimentos"],
                          ["Clasificador con F1 0.762", "Quality gate y despliegue continuo"],
                          ["RAG con fuentes citadas", "Ambientes staging/prod y rollback"],
                          ["100 pruebas, 96 % de cobertura", "Monitoreo del modelo y auditoría"],
                          ["CI básico", "Ciclo de mejora basado en datos"]], col_w=[3.4, 3.6], size=14, row_h=0.55)
objs = [("O1", "Pipeline automatizado de PR a producción con quality gate"), ("O2", "Despliegue GitOps con promoción y rollback por Git"),
        ("O3", "Monitoreo en 3 capas, alertas y auditoría por versión"), ("O4", "Al menos una mejora medida con datos (antes/después)")]
for i, (k, d) in enumerate(objs):
    box(s, 8.0, 1.8 + i * 1.22, 0.9, 1.0, k, fill=TEAL, size=20)
    text(s, 9.05, 1.9 + i * 1.22, 3.8, 1.0, d, size=15)

# 4 · Arquitectura
s = slide_base(4, "Arquitectura MLOps + GitOps (costo $0)", "Todo cambio entra por un pull request; el clúster converge a lo que dice Git", "1")
row1 = [("Pull request", "código · datos · params"), ("CI (GitHub Actions)", "pruebas · validación de datos\nentrenamiento · quality gate"),
        ("Git: overlays", "tag de imagen\nstaging / prod"), ("Argo CD", "sync · prune · selfHeal")]
for i, (t, d) in enumerate(row1):
    box(s, 0.6 + i * 3.2, 1.9, 2.7, 1.35, f"{t}\n{d}", fill=NAVY, size=14)
    if i:
        arrow(s, 0.6 + i * 3.2 - 0.5, 2.57, 0.6 + i * 3.2, 2.57)
box(s, 3.8, 3.85, 1.25, 0.8, "MLflow\nexperimentos", fill=TEAL, size=12)
box(s, 5.25, 3.85, 1.25, 0.8, "GHCR\nimagen multi-arch", fill=TEAL, size=12)
arrow(s, 5.15, 3.25, 4.45, 3.85)
arrow(s, 5.15, 3.25, 5.85, 3.85)
box(s, 10.2, 3.85, 1.3, 0.9, "staging\n1 réplica", fill=TEAL, size=13)
box(s, 11.6, 3.85, 1.3, 0.9, "prod\n2 réplicas + PDB", fill=TEAL, size=13)
arrow(s, 11.2, 3.25, 10.85, 3.85)
arrow(s, 11.2, 3.25, 12.25, 3.85)
box(s, 8.6, 5.25, 4.3, 0.95, "Prometheus · Grafana · drift\n7 alertas · auditoría JSON", fill=NAVY, size=14)
arrow(s, 11.55, 4.75, 11.0, 5.25)
box(s, 0.6, 5.25, 4.3, 0.95, "Hallazgos → nuevo PR\n(ciclo de mejora)", fill=RED, size=14)
arrow(s, 8.6, 5.72, 4.9, 5.72, color=RED)
arrow(s, 1.95, 5.25, 1.95, 3.25, color=RED)
text(s, 0.6, 6.35, 12.2, 0.6, "GitOps tipo pull: el clúster no expone credenciales a CI; auditoría y rollback vienen del historial de Git. Kubernetes local (kind) + Argo CD v3.6; nube como trabajo futuro.", size=13, color=GRAY)

# 5 · CI/CD
s = slide_base(5, "CI/CD con quality gate: aprueba y bloquea", "4 etapas: calidad → modelo → contenedor → GitOps", "1")
image(s, IMG / "ci_ok.png", 0.6, 1.65, 4.0, 5.2)
image(s, IMG / "ci_gate_rechazado.png", 4.8, 1.65, 4.0, 5.2)
text(s, 0.6, 6.55, 4.0, 0.4, "Corrida en main: 4 etapas en verde", size=12, color=TEAL, bold=True)
text(s, 4.8, 6.55, 4.2, 0.4, "PR #6 (control negativo): bloqueado", size=12, color=RED, bold=True)
bullets(s, 9.1, 1.7, 3.9, 5.0, ["114 pruebas + 17 validaciones de datos", "Gate 1: mínimos de negocio (F1 ≥ 0.74, recall sensible ≥ 0.85)",
                                "Gate 2: no regresión vs. campeón en main (±0.01)", "Gate 3: reproducibilidad (±0.0001): CI en Linux reproduce las métricas versionadas",
                                "PR #6 (C = 0.01): accuracy 0.7633 vs. 0.7933 → rechazado"], size=15)

# 6 · GitOps
s = slide_base(6, "GitOps: promoción, rollback e incidente INC-01", "Producción solo cambia con un PR aprobado; revertir es un git revert", "1, 2")
table(s, 0.6, 1.75, 6.6, [["Hora (UTC)", "Evento en acn-prod (Argo CD)"],
                          ["16:43", "Despliegue inicial"],
                          ["17:54", "Promoción por PR #8 (tras INC-01)"],
                          ["23:12", "Promoción de v3.2.0 (sha-838a0fd)"],
                          ["23:19", "Rollback por PR #11 (git revert) → sha-c058af1"]], col_w=[1.5, 5.1], size=14, row_h=0.55)
box(s, 0.6, 4.75, 3.1, 1.5, "19 s\nde merge del revert a prod\nsincronizado y sano", fill=TEAL, size=15)
s.shapes[-1].text_frame.paragraphs[0].font.size = Pt(34)
box(s, 3.95, 4.75, 3.25, 1.5, "0 comandos\nkubectl para promover\no revertir", fill=NAVY, size=15)
s.shapes[-1].text_frame.paragraphs[0].font.size = Pt(28)
box(s, 7.6, 1.75, 5.2, 0.6, "INC-01 · ErrImagePull: “no match for platform”", fill=RED, size=15)
bullets(s, 7.6, 2.5, 5.2, 3.9, ["Síntoma: pods de prod sin arrancar en el primer despliegue", "Causa raíz: CI construía solo linux/amd64; el nodo kind es arm64",
                                "Corrección (PR #7): buildx + QEMU, imagen amd64 + arm64", "Prevención: CI verifica el manifiesto multi-arquitectura antes de desplegar",
                                "Evidencia: 06_Evidencias/gitops y /incidentes"], size=15)

# 7 · Monitoreo
s = slide_base(7, "Monitoreo y auditoría en tres capas", "Operación · modelo · negocio, con 7 alertas y runbook por alerta", "2")
image(s, IMG / "grafana.png", 0.6, 1.6, 6.0, 5.3)
table(s, 6.9, 1.65, 5.9, [["Capa", "Señales"], ["Operación", "disponibilidad, p95 vs. SLO 250 ms, 5xx"],
                          ["Modelo", "motivos, confianza, escalamientos"], ["Negocio", "aceptación de sugerencias"]], col_w=[1.6, 4.3], size=14, row_h=0.5)
text(s, 6.9, 3.85, 5.9, 0.4, "Evento de auditoría real (staging), sin texto del cliente:", size=14, bold=True, color=NAVY)
tb = text(s, 6.9, 4.25, 5.9, 2.6, '{"event": "sugerencia_emitida",\n "model_version": "1.1.0", "data_version": "8c3bdae2f381",\n "git_sha": "838a0fd", "env": "staging",\n "intent": "posible_fraude", "confianza": 0.5025,\n "escalamiento": true, "fuentes": ["KB-007","KB-008"]}', size=12, color=DARK)
for p in tb.text_frame.paragraphs:
    p.font.name = "Menlo"
    p.space_after = Pt(0)

# 8 · Drift
s = slide_base(8, "Drift: el hallazgo", "Dos meses de tráfico simulado; muestra etiquetada para medir el recall", "2")
table(s, 0.6, 1.8, 7.4, [["Señal", "Mes estable", "Ola de fraude"], ["PSI de motivos", "0.033", "0.564"],
                          ["Recall sensible (muestra etiquetada)", "0.93", "0.73"], ["Vocabulario nuevo (OOV)", "sin alerta", "sin alerta"]],
      col_w=[3.6, 1.9, 1.9], size=16, row_h=0.6)
box(s, 8.4, 1.8, 4.4, 2.4, "1 de cada 4\nfraudes no se escalaría en la ola de fraude (producto nuevo “NexaPay”, pagos QR)", fill=RED, size=16)
s.shapes[-1].text_frame.paragraphs[0].font.size = Pt(34)
bullets(s, 0.6, 4.6, 12, 2.0, ["El PSI detectó el cambio; la señal de vocabulario nuevo no (hallazgo documentado, no ocultado).",
                               "Lección: no confiar en una sola señal de drift; el workflow semanal abre un issue cuando cruza el umbral.",
                               "Datos sintéticos y simulados: el recall real se valida en el piloto."], size=16)

# 9 · OPT-01
s = slide_base(9, "Optimización OPT-01: antes y después", "Hipótesis elegidas con predicciones out-of-fold; el conjunto de prueba no se usó para elegir", "2")
box(s, 0.6, 1.75, 5.2, 1.25, "H1 · Umbral sobre P(sensible) — descartada\nrecall OOF 0.74 → 0.89 exige τ = 0.20 y la precisión cae a 0.58", fill=GRAY, size=13)
box(s, 0.6, 3.15, 5.2, 1.25, "H2 · Aprendizaje sensible al costo — aceptada\npeso ×2 en fraude y queja, C = 2; F1 OOF dentro de 0.01 del mejor", fill=TEAL, size=13)
bullets(s, 0.6, 4.65, 5.2, 2.3, ["Trade-off aceptado: +2 pts de escalamientos (minutos de supervisor) vs. fraudes no escalados (dinero y riesgo regulatorio)",
                                 "Ola de fraude: 0.7299 → 0.7518; insuficiente → OPT-02: reentrenar con datos etiquetados del producto nuevo"], size=14)
table(s, 6.2, 1.75, 6.6, [["Métrica (prueba, n = 300)", "v1.0.0", "v1.1.0"], ["Accuracy", "0.7733", "0.7933"], ["F1 macro", "0.7623", "0.7849"],
                          ["Recall sensible", "0.8500", "0.8667"], ["Precisión sensible", "0.81", "0.7536"], ["Tasa de escalamiento", "0.21", "0.23"],
                          ["Recall@3 recuperador (holdout)", "0.7727", "0.8182"]], col_w=[3.4, 1.6, 1.6], size=15, row_h=0.55)
text(s, 6.2, 5.75, 6.6, 0.9, "Registrado en MLflow: v1.0.0-baseline-fase2 vs. v1.1.0-peso-sensible · data_version 8c3bdae2f381", size=12, color=GRAY)

# 10 · Resultados y límites
s = slide_base(10, "Resultados, límites y siguientes pasos", "Separar lo comprobado de lo que aún hay que validar", "3, 4")
table(s, 0.6, 1.75, 6.3, [["Comprobado (con evidencia)", ""], ["Pipeline PR → prod de extremo a extremo", "✓"], ["Reproducibilidad exacta en CI", "✓"],
                          ["Quality gate bloquea un modelo peor", "✓"], ["Promoción y rollback por Git (19 s)", "✓"], ["Drift detectado y mejora medida", "✓"]],
      col_w=[5.5, 0.8], size=14, row_h=0.5, header=TEAL)
table(s, 0.6, 4.95, 6.3, [["Por validar", ""], ["Reducción real de tiempo (datos sintéticos)", "piloto"], ["Aceptación real de sugerencias", "piloto"]],
      col_w=[5.1, 1.2], size=14, row_h=0.5, header=RED)
for i, (t, d) in enumerate([("0–3 meses", "Piloto de 90 días con 30 agentes\nOPT-02: reentrenar con datos reales"),
                            ("3–6 meses", "Migración a AKS con el mismo flujo GitOps\nsecretos en Key Vault"),
                            ("6+ meses", "Canary comparando la tasa de aceptación\nreentrenamiento disparado por drift")]):
    box(s, 7.3, 1.75 + i * 1.65, 5.5, 1.4, f"{t}\n{d}", fill=NAVY, size=14)

# 11 · Cierre
s = prs.slides.add_slide(BLANK)
bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
bg.fill.solid()
bg.fill.fore_color.rgb = NAVY
bg.line.fill.background()
text(s, 0.9, 0.9, 11.5, 1.0, "Lo que esto demuestra", size=38, bold=True, color=WHITE)
for i, (t, d) in enumerate([("Automatizado", "de un PR a producción con quality gate"), ("Auditable", "cada decisión con versión de modelo, datos y código"),
                            ("Mejorable con datos", "hallazgo → hipótesis → antes/después → decisión")]):
    box(s, 0.9 + i * 3.95, 2.4, 3.6, 2.0, f"{t}\n{d}", fill=TEAL, size=16)
    s.shapes[-1].text_frame.paragraphs[0].font.size = Pt(24)
text(s, 0.9, 4.9, 11.5, 0.9, "“El valor de un modelo no está en su métrica del día uno, sino en saber cuándo deja de funcionar y corregirlo sin romper nada.”", size=19, color=WHITE)
text(s, 0.9, 6.2, 11.5, 0.8, f"Gracias · Preguntas\nhttps://{REPO}", size=17, color=RGBColor(0xC9, 0xE4, 0xE0))

for slide, note in zip(prs.slides, NOTES, strict=True):
    slide.notes_slide.notes_text_frame.text = note

out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build" / "Presentacion_ACN_Fase_III.pptx"
out.parent.mkdir(parents=True, exist_ok=True)
prs.save(out)
print(f"Deck generado: {out} ({len(prs.slides)} diapositivas)")
