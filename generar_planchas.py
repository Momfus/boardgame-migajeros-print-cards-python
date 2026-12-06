"""Genera planchas A4 imprimibles de Migajeros a partir del reglamento en Markdown.

Uso:
  python3 generar_planchas.py                     # usa ../reglas/Migajeros_GDD.md y genera los PDF en ./salida
  python3 generar_planchas.py --md OTRO.md        # otro reglamento con el mismo formato de tablas
  python3 generar_planchas.py --solo-html         # solo genera el HTML (se puede imprimir desde el navegador)

Salida (en imprimibles/salida/):
  cartas_comunes_A4.pdf   · cartas de 63 × 88 mm, 9 por hoja (3 × 3), con marcas de corte
  conquistas_A4.pdf       · Conquistas tarot de 70 × 120 mm, 4 por hoja A4 vertical (2 × 2, centradas), con la meta
                            impresa para 3 · 4 · 5 · 6 jugadores y marcas de corte
  referencia_y_migajas_A4.pdf · hoja 1: 6 caras A «Amor Fugaz» + 2 Mapas de la mesa; hoja 2: 6 caras B «juego completo»
                            (dorso de la hoja 1); hoja 3: fichas de Migajas (60 de 1 y 12 de 5)
  Todas las hojas son A4 verticales y simétricas: a doble faz calzan por el borde largo o por el corto.
  *.html                  · las mismas planchas en HTML

Sin dependencias de Python: el PDF lo imprime Google Chrome, Microsoft Edge o Brave en modo headless
(el primero que encuentre). Imprimir siempre al 100% / "Tamaño real" (no "Ajustar a la página").
"""
import argparse
import html
import re
import shutil
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
MD_POR_DEFECTO = next((r for r in (AQUI.parent / "reglas" / "Migajeros_GDD.md", AQUI.parent / "Migajeros_GDD_v1-2.md") if r.exists()),
                      AQUI.parent / "reglas" / "Migajeros_GDD.md")
CONQUISTAS_JSON = AQUI.parent / "simulador-python" / "data" / "conquistas.json"


def metas_por_escala():
    """v1.7: meta del Rey impresa en cada Conquista (nombre → {"3":..,"4":..,"5":..,"6":..}), de los datos del simulador."""
    try:
        import json
        datos = json.loads(CONQUISTAS_JSON.read_text(encoding="utf-8"))["conquistas"]
        metas = {q["nombre"]: q.get("meta_por_escala", {}) for q in datos}
        if not all(metas.values()):
            avisos.append("Hay Conquistas sin meta_por_escala en simulador-python/data/conquistas.json")
        return metas
    except (OSError, KeyError, ValueError):
        avisos.append("No pude leer las metas (simulador-python/data/conquistas.json)")
        return {}


def signo(n):
    return "±0" if not n else (f"+{n}" if n > 0 else f"−{abs(n)}")

FAMILIAS = {
    "ATENCION": {"nombre": "ATENCIÓN", "color": "#E06A55", "tinte": "#FCECE8", "icono": "💬"},
    "HISTERIQUEO": {"nombre": "HISTERIQUEO", "color": "#D9A800", "tinte": "#FDF6DA", "icono": "⚡"},
    "RED_FLAG": {"nombre": "HISTERIQUEO", "color": "#B82025", "tinte": "#F9E1E2", "icono": "🚩"},
    "EXCUSAS": {"nombre": "EXCUSAS", "color": "#6C4AB6", "tinte": "#EEE8F8", "icono": "💭"},  # v1.7: violeta (antes mostaza)
    "REALIDAD": {"nombre": "REALIDAD", "color": "#2E6F5E", "tinte": "#E2F0EC", "icono": "🚪"},
}

# Lugares de chequeo, ver informe al final
avisos = []


# ----------------------------------------------------------------------------- lectura del .md
def limpiar(txt):
    txt = txt.strip()
    txt = re.sub(r"\*\*(.+?)\*\*", r"\1", txt)
    return txt.strip()


def italica(txt):
    return limpiar(txt).strip("*").strip().strip("“”\"").strip()


def filas_tabla(lineas, desde):
    """Devuelve las filas (listas de celdas) de la tabla que empieza en lineas[desde] (la cabecera)."""
    filas = []
    i = desde + 2  # salta cabecera y separador
    while i < len(lineas) and lineas[i].startswith("|"):
        celdas = [c.strip() for c in lineas[i].strip().strip("|").split("|")]
        filas.append(celdas)
        i += 1
    return filas


def leer_md(ruta):
    lineas = Path(ruta).read_text(encoding="utf-8").splitlines()
    cartas, dilemas, conquistas = [], {}, []
    familia = None
    titulo = next((limpiar(l) for l in lineas[:6] if "VERSIÓN" in l.upper()), ruta.name)

    for i, linea in enumerate(lineas):
        m = re.match(r"^##\s+\*\*7\.\d+\s+([A-ZÁÉÍÓÚ]+)", linea)
        if m:
            familia = m.group(1).replace("Ó", "O").replace("Á", "A")
            continue
        if linea.startswith("# ") and "7." not in linea:
            familia = None if not linea.startswith("# **7") else familia

        # Catálogo: | Carta (copias) | Ícono | Etiqueta | Regla | Frase |
        if familia and linea.startswith("| Carta"):
            for c in filas_tabla(lineas, i):
                if len(c) < 5:
                    avisos.append(f"Fila incompleta en {familia}: {' | '.join(c)}")
                    continue
                m2 = re.match(r"\*\*(.+?)\*\*\s*\((\d+)\)", c[0])
                if not m2:
                    avisos.append(f"No pude leer nombre/copias en: {c[0]}")
                    continue
                nombre, copias = m2.group(1).strip(), int(m2.group(2))
                # v1.7: marca de kit ✦ (todas las copias) o ✦1 (solo una copia)
                mk = re.search(r"✦\s*(\d+)?", c[0])
                kit = (int(mk.group(1)) if mk.group(1) else copias) if mk else 0
                carta = {"kit": kit,
                    "nombre": nombre, "copias": copias, "familia": familia, "icono": c[1].strip(),
                    "etiquetas": [e.strip() for e in limpiar(c[2]).split("·") if e.strip()],
                    "regla": limpiar(c[3]), "frase": italica(c[4]),
                }
                for campo in ("icono", "regla", "frase"):
                    if not carta[campo] or carta[campo] in ("—", "-"):
                        avisos.append(f"«{nombre}»: campo '{campo}' vacío")
                cartas.append(carta)

        # Dilemas de «¡Date Cuenta!» (tabla 6.2)
        if linea.startswith("| Versión") and "NEGARSE" in linea:
            for c in filas_tabla(lineas, i):
                dilemas[limpiar(c[0])] = {"negarse": limpiar(c[1]), "aceptar": limpiar(c[2])}

        # Conquistas: | Conquista y frase | Los 3 Caprichos | Manía |
        if linea.startswith("| Conquista y frase"):
            for c in filas_tabla(lineas, i):
                m3 = re.match(r"\*\*(.+?)\*\*\s*(★+)?\s*\*?[“\"](.+?)[”\"]\*?", c[0])
                if not m3:
                    avisos.append(f"No pude leer la Conquista: {c[0][:60]}")
                    continue
                caps = [limpiar(x) for x in re.split(r"\s·\s", c[1])]
                caprichos = []
                for cap in caps:
                    m4 = re.match(r"C(\d):\s*(.+?)\s*→\s*(\d+)", cap)
                    if m4:
                        caprichos.append({"n": m4.group(1), "pide": m4.group(2), "paga": m4.group(3)})
                    else:
                        avisos.append(f"Capricho ambiguo en {m3.group(1)}: {cap}")
                m5 = re.match(r"\*\*(.+?):\*\*\s*(.+)", c[2].strip())
                mania_nombre, mania_texto = (m5.group(1), limpiar(m5.group(2))) if m5 else ("Manía", limpiar(c[2]))
                mania_texto = mania_texto[:1].upper() + mania_texto[1:]
                conquistas.append({
                    "nombre": m3.group(1).strip(), "estrellas": len(m3.group(2) or ""), "frase": m3.group(3).strip(),
                    "caprichos": caprichos, "mania": mania_nombre, "mania_texto": mania_texto,
                })
    return titulo, cartas, dilemas, conquistas


# ----------------------------------------------------------------------------- HTML
def e(txt):
    """Escapa y resalta 🍞 / negritas simples."""
    t = html.escape(txt)
    t = re.sub(r"(\d+)\s*🍞", r"<b>\1</b>&nbsp;🍞", t)
    return t


def html_carta(c, idx, total, dilemas):
    """Revisión 1.7: ícono de familia grande en el borde, marca de kit ✦, ↺ en Red Flags y «¡Date Cuenta!» sin acción."""
    rf = "SENAL" in "".join(c["etiquetas"]).replace("Ñ", "N")
    fam = FAMILIAS["RED_FLAG" if rf else c["familia"]]
    insignias = []
    regla = c["regla"]
    if regla.startswith("⚡"):
        insignias.append('<span class="ins reaccion">⚡ REACCIÓN</span>')
        regla = regla.lstrip("⚡ ").strip()
    elif regla.lower().startswith("tu turno"):
        insignias.append('<span class="ins turno">TU TURNO · 1 acción</span>')
        regla = re.sub(r"^tu turno[^:]*:\s*", "", regla, flags=re.I)
        regla = regla[:1].upper() + regla[1:]
    elif c["familia"] in ("HISTERIQUEO", "REALIDAD") and "ganás si cumplís" not in regla:
        insignias.append('<span class="ins accion">1 ACCIÓN</span>')
    elif c["familia"] == "ATENCION":
        insignias.append('<span class="ins capricho">PAGA CAPRICHOS</span>')
    if rf:
        insignias.append('<span class="ins senal">🚩 SEÑAL</span>')
        insignias.append('<span class="ins vuelve" title="Si paga un Capricho, vuelve al mazo">↺ AL MAZO</span>')

    etiquetas = "".join(f'<span class="tag">{html.escape(t)}</span>' for t in c["etiquetas"] if t.upper() not in ("SEÑAL", "SENAL"))

    # Darse Cuenta: Modo A + dilema Negarse / Aceptar
    cuerpo = f'<p class="regla">{e(regla)}</p>' if regla and regla != "Material de Caprichos y trueques." else \
        '<p class="regla suave">Material para cumplir Caprichos y negociar.</p>'
    sub = re.search(r"«(.+?)»", c["nombre"])
    titulo = c["nombre"]
    subtitulo = ""
    if sub and "Darse Cuenta" in c["nombre"]:
        titulo, subtitulo = "Darse Cuenta", f"«{sub.group(1)}»"
        d = dilemas.get(f"«{sub.group(1)}»")
        if not d:
            avisos.append(f"Sin dilema Negarse/Aceptar para {c['nombre']}")
            d = {"negarse": "?", "aceptar": "?"}
        cuerpo = (
            '<p class="regla modo"><b>A · Me di cuenta y salí:</b> ganás si cumplís los requisitos de tu escala.</p>'
            '<p class="regla modo"><b>B · ¡Date Cuenta!</b> (no gasta acción, 1 por turno): apuntá a otro. Elige (vos no cobrás):</p>'
            f'<div class="dilema"><div><span class="dt">NEGARSE</span>{e(d["negarse"])}'
            '<span class="renglon">Esta vez va a cambiar porque…</span></div>'
            f'<div><span class="dt">ACEPTAR</span>{e(d["aceptar"])}</div></div>'
        )

    return f"""
<div class="carta" style="--c:{fam['color']};--t:{fam['tinte']}">
  <div class="cab"><span class="fam">{fam['icono']} {fam['nombre']}</span><span class="tags">{etiquetas}</span></div>
  <div class="tit"><span class="ico">{html.escape(c['icono'])}</span><div><h2>{html.escape(titulo)}</h2>{f'<div class="sub">{html.escape(subtitulo)}</div>' if subtitulo else ''}</div></div>
  <div class="ins-fila">{''.join(insignias)}</div>
  <div class="cuerpo">{cuerpo}</div>
  <p class="frase">“{html.escape(c['frase'])}”</p>
  <div class="pie"><span>MIGAJEROS{' · <b class="kit-marca">✦ KIT</b>' if idx <= c.get("kit", 0) else ''}</span><span>{idx}/{total}</span></div>
  <span class="famgrande">{fam['icono']}</span>
</div>"""


def html_conquista(q, mods=None):
    estrellas = "★" * q["estrellas"] + "☆" * (5 - q["estrellas"])
    mt = (mods or {}).get(q["nombre"])
    meta = ('<div class="qmeta"><span class="qmt">👑 META</span>' + "".join(
        f'<span class="qm"><b>{mt[n]}</b><i>{n}J</i></span>' for n in ("3", "4", "5", "6") if n in mt) + '</div>') if mt else ""
    caps = "".join(
        f'<div class="cap"><span class="cn">C{c["n"]}</span><span class="cp">{e(c["pide"])}</span><span class="pago">{c["paga"]} 🍞</span></div>'
        for c in q["caprichos"])
    return f"""
<div class="conquista">
  <div class="qcab"><span>👑 LA CONQUISTA</span><span class="estr" title="Dificultad">{estrellas}</span></div>
  <h2>{html.escape(q['nombre'])}</h2>
  {meta}
  <p class="qfrase">“{html.escape(q['frase'].strip('“”'))}”</p>
  <div class="ilus">ilustración</div>
  <div class="caps"><div class="capt">CAPRICHOS · entregá las cartas y cobrá</div>{caps}</div>
  <div class="mania"><b>MANÍA · {html.escape(q['mania'])}</b><span>{e(q['mania_texto'])}</span></div>
  <div class="pie"><span>MIGAJEROS</span><span>Dificultad {q['estrellas']}/5</span></div>
</div>"""


def marcas_corte(cols, filas, ancho, alto, x0, y0, largo=6, sep=1.5):
    """Líneas finas en el margen, alineadas con cada línea de corte (fuera de las cartas)."""
    m = []
    xs = [x0 + i * ancho for i in range(cols + 1)]
    ys = [y0 + j * alto for j in range(filas + 1)]
    y_fin, x_fin = ys[-1], xs[-1]
    for x in xs:
        m.append(f'<div class="mc v" style="left:{x}mm;top:{y0 - sep - largo}mm;height:{largo}mm"></div>')
        m.append(f'<div class="mc v" style="left:{x}mm;top:{y_fin + sep}mm;height:{largo}mm"></div>')
    for y in ys:
        m.append(f'<div class="mc h" style="top:{y}mm;left:{x0 - sep - largo}mm;width:{largo}mm"></div>')
        m.append(f'<div class="mc h" style="top:{y}mm;left:{x_fin + sep}mm;width:{largo}mm"></div>')
    return "".join(m)


CSS_BASE = """
@page { margin: 0; }
* { box-sizing: border-box; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
html, body { margin: 0; padding: 0; font-family: "Helvetica Neue", Helvetica, Arial, sans-serif; color: #232323; }
.hoja { position: relative; overflow: hidden; page-break-after: always; break-after: page; background: #fff; }
.hoja:last-child { page-break-after: auto; break-after: auto; }
.mc { position: absolute; background: #000; }
.mc.v { width: 0.15mm; margin-left: -0.075mm; }
.mc.h { height: 0.15mm; margin-top: -0.075mm; }
.rotulo { position: absolute; font-size: 7pt; color: #999; }
.pie { display: flex; justify-content: space-between; font-size: 5.5pt; letter-spacing: .08em; color: #9a9a9a; }
"""

CSS_CARTAS = """
@page { size: 210mm 297mm; }
.hoja { width: 210mm; height: 297mm; }
.grilla { position: absolute; left: 10.5mm; top: 16.5mm; display: grid; grid-template-columns: repeat(3, 63mm); grid-template-rows: repeat(3, 88mm); }
.carta { width: 63mm; height: 88mm; border: 0.2mm solid #d6d6d6; padding: 3mm 3.2mm 2.4mm; display: flex; flex-direction: column; gap: 1.4mm; background: #fff; overflow: hidden; }
.cab { display: flex; justify-content: space-between; align-items: center; gap: 1mm; border-bottom: 0.8mm solid var(--c); padding-bottom: 1mm; }
.fam { font-size: 6.5pt; font-weight: 800; letter-spacing: .06em; color: var(--c); white-space: nowrap; }
.tags { display: flex; gap: .8mm; flex-wrap: wrap; justify-content: flex-end; }
.tag { font-size: 5.6pt; font-weight: 700; padding: .3mm 1.2mm; border-radius: 1mm; background: var(--t); color: #333; border: 0.15mm solid var(--c); }
.tit { display: flex; align-items: center; gap: 1.6mm; min-height: 12mm; }
.ico { font-size: 17pt; line-height: 1; }
.tit h2 { margin: 0; font-size: 11.5pt; line-height: 1.08; font-weight: 800; }
.sub { font-size: 7.4pt; font-weight: 700; color: var(--c); margin-top: .5mm; }
.ins-fila { display: flex; gap: 1mm; flex-wrap: wrap; min-height: 3.6mm; }
.ins { font-size: 5.8pt; font-weight: 800; padding: .4mm 1.3mm; border-radius: 3mm; border: 0.2mm solid var(--c); color: var(--c); }
.ins.senal { background: #B82025; color: #fff; border-color: #B82025; }
.ins.reaccion { background: var(--t); }
.cuerpo { flex: 1; display: flex; flex-direction: column; justify-content: center; gap: 1.2mm; background: #fff; border: 0.35mm solid var(--t); border-left: 1.2mm solid var(--t); border-radius: 1.6mm; padding: 2mm 2.2mm; overflow: hidden; }
.regla { margin: 0; font-size: 8.6pt; line-height: 1.22; text-align: center; }
.regla.modo { font-size: 6.8pt; text-align: left; line-height: 1.18; }
.regla.suave { color: #666; font-size: 7.6pt; }
.dilema { display: grid; grid-template-columns: 1fr 1fr; gap: 1mm; }
.dilema div { background: var(--t); border-radius: 1mm; padding: 1mm; font-size: 6pt; line-height: 1.15; border: .15mm solid var(--c); }
.dilema .dt { display: block; font-weight: 800; font-size: 5.8pt; color: var(--c); margin-bottom: .4mm; }
.qfrase, .frase { quotes: none; }
.carta { position: relative; }
.famgrande { position: absolute; right: 1.6mm; bottom: 4.2mm; font-size: 15pt; line-height: 1; opacity: .22; pointer-events: none; }
.carta .cab { border-bottom-width: 1.4mm; }
.ins.vuelve { background: #fff; }
.kit-marca { color: var(--c); letter-spacing: .04em; }
.renglon { display: block; margin-top: .6mm; padding-top: .9mm; border-top: .2mm dashed var(--c); font-style: italic; font-size: 5.3pt; color: #777; }
.frase { margin: 0; font-size: 6.6pt; font-style: italic; line-height: 1.2; color: #555; text-align: center; min-height: 7mm; display: flex; align-items: center; justify-content: center; }
"""

# ----------------------------------------------------------------------------- mapa de la mesa (revisión 1.6)
def _naipe(x, y, color=None, icono="", w=60, h=84, rot=0, pila=0):
    """Carta mini del mapa: boca arriba (color de familia) o boca abajo (dorso bordó) si color es None."""
    out = []
    for k in range(pila, -1, -1):
        dx = dy = -k * 5
        if color:
            cuerpo = (f'<rect x="{x + dx}" y="{y + dy}" width="{w}" height="{h}" rx="6" fill="#fff" stroke="{color}" stroke-width="3"/>'
                      f'<rect x="{x + dx}" y="{y + dy}" width="{w}" height="14" rx="6" fill="{color}"/>')
        else:
            cuerpo = (f'<rect x="{x + dx}" y="{y + dy}" width="{w}" height="{h}" rx="6" fill="url(#dorso)" stroke="#7A1C24" stroke-width="3"/>')
        out.append(cuerpo)
    if icono:
        out.append(f'<text x="{x + w / 2}" y="{y + h / 2 + 12}" text-anchor="middle" font-size="30">{icono}</text>')
    g = "".join(out)
    if rot:
        g = f'<g transform="rotate({rot} {x + w / 2} {y + h / 2})">{g}</g>'
    return g


def _rotulo(x, y, txt, tam=19, peso=700, color="#232323", ancla="middle"):
    return f'<text x="{x}" y="{y}" text-anchor="{ancla}" font-size="{tam}" font-weight="{peso}" fill="{color}">{html.escape(txt)}</text>'


def svg_mapa():
    """Esquema de la mesa (viewBox en décimas de mm: 570 × 590 ≈ 57 × 59 mm)."""
    F = {k: v["color"] for k, v in FAMILIAS.items()}
    B = "#7A1C24"
    p = []
    # los demás jugadores (arriba)
    for cx in (115, 285, 455):
        p.append(f'<rect x="{cx - 62}" y="4" width="124" height="34" rx="8" fill="#fff" stroke="#c9b9a6" stroke-width="2" stroke-dasharray="6 4"/>')
        p.append(_rotulo(cx, 28, "rival", 17, 600, "#8a7a68"))
    p.append(f'<rect x="4" y="48" width="562" height="300" rx="22" fill="#FAF3E8" stroke="{B}" stroke-width="3"/>')
    p.append(_rotulo(285, 72, "AL CENTRO", 16, 800, B))
    # mazo y Archivo del Chat (izquierda)
    p.append(_naipe(28, 98, None, pila=2))
    p.append(_rotulo(54, 206, "Mazo", 18))
    p.append(_rotulo(54, 226, "boca abajo", 15, 400, "#666"))
    p.append(_naipe(128, 96, "#9a9a9a", "🗑️", rot=-8))
    p.append(_rotulo(160, 206, "Archivo", 18))
    p.append(_rotulo(160, 226, "del Chat", 18))
    # Conquista (centro)
    p.append(f'<rect x="236" y="84" width="98" height="138" rx="8" fill="#fff" stroke="{B}" stroke-width="4"/>'
             f'<rect x="236" y="84" width="98" height="22" rx="8" fill="{B}"/>'
             f'<text x="285" y="170" text-anchor="middle" font-size="42">👑</text>')
    p.append(_rotulo(285, 244, "Conquista", 19, 800, B))
    # Banco (derecha)
    for i, (bx, by, cinco) in enumerate(((410, 120, 0), (450, 112, 1), (490, 126, 0), (428, 158, 0), (470, 160, 1), (508, 164, 0), (448, 196, 0))):
        p.append(f'<circle cx="{bx}" cy="{by}" r="17" fill="#fff" stroke="{"#D9A800" if cinco else "#232323"}" stroke-width="{6 if cinco else 2.5}"/>'
                 f'<text x="{bx}" y="{by + 6}" text-anchor="middle" font-size="16" font-weight="800">{5 if cinco else 1}</text>')
    p.append(_rotulo(460, 244, "🍞 Banco", 19))
    # Mercado
    for i, fam in enumerate(("ATENCION", "EXCUSAS", "HISTERIQUEO")):
        p.append(_naipe(190 + i * 66, 258, F[fam], FAMILIAS[fam]["icono"], h=62))
    p.append(_rotulo(100, 290, "Mercado:", 19, 800, B))
    p.append(_rotulo(100, 312, "3 boca arriba", 15, 400, "#666"))
    # zona de cada jugador
    p.append(f'<rect x="4" y="360" width="562" height="226" rx="16" fill="#fff" stroke="{B}" stroke-width="2.5" stroke-dasharray="9 5"/>')
    p.append(_rotulo(285, 382, "FRENTE A CADA JUGADOR", 16, 800, B))
    for i, fam in enumerate(("ATENCION", "HISTERIQUEO", "EXCUSAS")):
        p.append(_naipe(26 + i * 70, 402, F[fam], FAMILIAS[fam]["icono"], pila=1))
    p.append(_naipe(236, 402, None, "🙈", pila=1))
    p.append(f'<path d="M20 500 v8 h282 v-8" fill="none" stroke="{B}" stroke-width="2.5"/>')
    p.append(_rotulo(161, 528, "Inversión: 3 montones boca", 16, 700))
    p.append(_rotulo(161, 547, "arriba + negación boca abajo", 16, 700))
    p.append(_rotulo(372, 456, "🍞", 34, 400))
    p.append(_rotulo(372, 528, "Tus Migajas", 17, 800, B))
    for k, ang in enumerate((-15, -5, 5, 15)):
        p.append(f'<g transform="rotate({ang} 490 580)">{_naipe(462, 414, None, w=56, h=80)}</g>')
    p.append(_rotulo(490, 528, "✋ Mano", 17, 800, B))
    p.append(_rotulo(490, 547, "máx. 5", 15, 400, "#666"))
    p.append(_rotulo(285, 578, "▼ vos", 15, 700, "#8a7a68"))
    return ('<svg class="mesa" viewBox="0 0 570 590" xmlns="http://www.w3.org/2000/svg" font-family="Helvetica Neue, Helvetica, Arial, sans-serif">'
            '<defs><pattern id="dorso" width="10" height="10" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
            '<rect width="10" height="10" fill="#7A1C24"/><rect width="4" height="10" fill="#93323a"/></pattern></defs>'
            + "".join(p) + '</svg>')


def html_mapa():
    return f"""
<div class="mapa">
  <div class="mcab"><span>🗺️ MAPA DE LA MESA</span><span class="tag">ARMADO</span></div>
  {svg_mapa()}
  <p class="kit"><b>✦ Kit:</b> separá las 18 cartas con ✦; cada uno toma 1 Atención, 1 Histeriqueo y 1 Excusa.
    Archivo en abanico.</p>
  <div class="pie"><span>MIGAJEROS</span><span>mapa de la mesa</span></div>
</div>"""


CSS_MAPA = """
.mapa { width: 63mm; height: 88mm; border: 0.2mm solid #d6d6d6; padding: 3mm 3.2mm 2.4mm; display: flex; flex-direction: column; gap: 1.2mm; background: #fff; overflow: hidden; }
.mcab { display: flex; justify-content: space-between; align-items: center; border-bottom: 0.8mm solid #7A1C24; padding-bottom: 1mm;
  font-size: 6.5pt; font-weight: 800; letter-spacing: .06em; color: #7A1C24; }
.mcab .tag { font-size: 5.6pt; padding: .3mm 1.2mm; border-radius: 1mm; background: #FAF3E8; color: #333; border: 0.15mm solid #7A1C24; letter-spacing: 0; }
.mesa { width: 100%; height: auto; display: block; }
.kit { margin: 0; font-size: 6.4pt; line-height: 1.2; background: #FAF3E8; border-radius: 1.2mm; padding: .9mm 1.3mm; }
.kit b { color: #7A1C24; }
.mapa .pie { margin-top: auto; }
.mapa-zona { position: absolute; top: 30mm; }
.mapa-celda, .vacia { width: 63mm; height: 88mm; }
"""


CSS_CONQ = """
@page { size: 210mm 297mm; }
.hoja { width: 210mm; height: 297mm; }
.grilla { position: absolute; left: 35mm; top: 28.5mm; display: grid; grid-template-columns: repeat(2, 70mm); grid-template-rows: repeat(2, 120mm); }
.conquista { width: 70mm; height: 120mm; border: .25mm solid #d6d6d6; padding: 3.4mm; display: flex; flex-direction: column; gap: 1.6mm; overflow: hidden; }
.qcab { display: flex; justify-content: space-between; font-size: 6.4pt; font-weight: 800; letter-spacing: .08em; color: #7A1C24; border-bottom: .8mm solid #7A1C24; padding-bottom: 1mm; }
.estr { color: #D9A800; font-size: 9pt; letter-spacing: .05em; }
.qmeta { display: grid; grid-template-columns: auto repeat(4, 1fr); align-items: center; gap: 1mm; padding: 1mm 1.6mm;
  border-radius: 1.6mm; background: #7A1C24; color: #FAF3E8; }
.qmeta .qmt { font-size: 6.4pt; font-weight: 800; letter-spacing: .05em; }
.qmeta .qm { display: flex; flex-direction: column; align-items: center; line-height: 1; }
.qmeta .qm b { font-size: 13pt; color: #F4C430; }
.qmeta .qm i { font-style: normal; font-size: 5.6pt; opacity: .85; }
.conquista h2 { margin: 0; font-size: 13pt; line-height: 1.05; }
.qfrase { margin: 0; font-style: italic; font-size: 7pt; color: #555; }
.ilus { height: 16mm; border: .3mm dashed #ccc; border-radius: 2mm; display: flex; align-items: center; justify-content: center; color: #bbb; font-size: 7pt; }
.caps { display: flex; flex-direction: column; gap: 1.1mm; }
.capt { font-size: 5.8pt; font-weight: 800; letter-spacing: .06em; color: #7A1C24; }
.cap { display: grid; grid-template-columns: 6mm 1fr 10mm; align-items: center; gap: 1.4mm; background: #FAF3E8; border-radius: 1.4mm; padding: 1.3mm 1.5mm; }
.cn { font-weight: 800; font-size: 8pt; color: #7A1C24; }
.cp { font-size: 7pt; line-height: 1.18; }
.pago { font-weight: 800; font-size: 9pt; text-align: right; }
.mania { margin-top: auto; border: .4mm solid #2E6F5E; border-radius: 2mm; padding: 1.6mm; font-size: 6.8pt; line-height: 1.2; display: flex; flex-direction: column; gap: .7mm; }
.mania b { color: #2E6F5E; font-size: 6.6pt; letter-spacing: .04em; }
.pie { font-size: 6.5pt; }
"""

# Achica la tipografía de una carta si el texto no entra (nada se desborda).
JS_AJUSTE = """
<script>
for (const sel of ['.carta', '.conquista', '.mapa']) {
  document.querySelectorAll(sel).forEach(card => {
    for (let paso = 0; paso < 25 && card.scrollHeight > card.clientHeight + 1; paso++) {
      card.querySelectorAll('.regla, .dilema div, .frase, .tit h2, .cp, .mania').forEach(el => {
        const fs = parseFloat(getComputedStyle(el).fontSize);
        if (fs > 6.5) el.style.fontSize = (fs * 0.95) + 'px';
      });
    }
    if (card.scrollHeight > card.clientHeight + 1) card.setAttribute('data-desborde', '1');
    const pie = card.querySelector('.pie'), prev = pie && pie.previousElementSibling;
    if (pie && prev) card.setAttribute('data-holgura-px', Math.round(pie.getBoundingClientRect().top - prev.getBoundingClientRect().bottom));
  });
}
document.body.setAttribute('data-listo', '1');
</script>
"""


def documento(titulo, css, hojas):
    return f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><title>{html.escape(titulo)}</title>
<style>{CSS_BASE}{css}</style></head><body>{''.join(hojas)}{JS_AJUSTE}</body></html>"""


def planchas_cartas(cartas, dilemas, version):
    lista = []
    for c in cartas:
        for k in range(1, c["copias"] + 1):
            lista.append(html_carta(c, k, c["copias"], dilemas))
    hojas = []
    for h in range(0, len(lista), 9):
        grupo = lista[h:h + 9]
        n = h // 9 + 1
        hojas.append(
            f'<section class="hoja" id="h{n}"><div class="rotulo" style="left:10.5mm;top:5mm">MIGAJEROS · cartas comunes 63 × 88 mm · '
            f'hoja {n}/{(len(lista) + 8) // 9} · {html.escape(version)} · imprimir al 100%</div>'
            f'<div class="grilla">{"".join(grupo)}</div>{marcas_corte(3, 3, 63, 88, 10.5, 16.5, largo=4)}</section>')
    return hojas, len(lista)


def planchas_conquistas(conquistas, version):
    """Conquistas tarot (70 × 120 mm), 4 por hoja A4 vertical (2 × 2), centradas en la hoja.

    Desde el 6 dic. 2026 la grilla es simétrica de arriba abajo y de izquierda a derecha, y todas las hojas del juego
    son verticales: el dorso calza detrás de cada Conquista se dé vuelta la hoja por el borde largo o por el corto.
    (Antes iban 3 por hoja apaisada con el Mapa al costado: al mezclar hojas verticales y apaisadas en un mismo trabajo
    doble faz, muchas impresoras giran las apaisadas y el dorso quedaba corrido.) El Mapa pasó a la hoja de referencia."""
    hojas = []
    metas = metas_por_escala()
    por_hoja, x0, y0 = 4, (210 - 2 * 70) / 2, (297 - 2 * 120) / 2
    total_h = (len(conquistas) + por_hoja - 1) // por_hoja
    for h in range(0, len(conquistas), por_hoja):
        grupo = [html_conquista(q, metas) for q in conquistas[h:h + por_hoja]]
        n = h // por_hoja + 1
        filas = (len(grupo) + 1) // 2
        hojas.append(
            f'<section class="hoja" id="q{n}"><div class="rotulo" style="left:{x0}mm;top:8mm">MIGAJEROS · Conquistas tarot 70 × 120 mm · '
            f'hoja {n}/{total_h} · {html.escape(version)} · imprimir al 100%</div>'
            f'<div class="grilla" style="left:{x0}mm;top:{y0}mm">{"".join(grupo)}</div>'
            f'{marcas_corte(2, filas, 70, 120, x0, y0, largo=6)}</section>')
    return hojas



# ----------------------------------------------------------------------------- tarjetas de referencia y Migajas
def leer_extras(ruta):
    """Tabla por cantidad de jugadores (sección 3) y cantidad de fichas de Migajas (sección 4) del .md."""
    lineas = Path(ruta).read_text(encoding="utf-8").splitlines()
    tabla = {}
    for i, l in enumerate(lineas):
        if l.startswith("| Parámetro") and "3J" in l:
            for c in filas_tabla(lineas, i):
                tabla[limpiar(c[0]).split("(")[0].strip()] = [limpiar(x) for x in c[1:5]]
            break
    if not tabla:
        avisos.append("No encontré la tabla por cantidad de jugadores (sección 3): la tarjeta de referencia sale sin ella")
    texto = "\n".join(lineas)
    m = re.search(r"(\d+)\s+de\s+1\s+y\s+(\d+)\s+de\s+5", texto)
    fichas = (int(m.group(1)), int(m.group(2))) if m else (60, 12)
    if not m:
        avisos.append("No encontré la cantidad de fichas de Migajas: uso 60 de 1 y 12 de 5")
    return tabla, fichas


def html_referencia(tabla):
    """Revisión 1.7: cara B de la tarjeta de referencia: solo lo que suma el juego completo a «Amor Fugaz»."""
    filas_t = ""
    for clave, etiqueta in (("Red Flags para Darse Cuenta", "🚩 para salir"),
                            ("Tope de Migajas para salir", "🍞 máx. al salir"), ("Migajas iniciales", "🍞 al empezar")):
        vals = tabla.get(clave)
        if vals:
            vals = [v.replace(" o menos", "").replace("sin tope", "—").replace(" · ", "·") for v in vals]
            filas_t += f"<tr><th>{etiqueta}</th>" + "".join(f"<td>{html.escape(v)}</td>" for v in vals) + "</tr>"
    return f"""
<div class="carta ref" style="--c:#7A1C24;--t:#FAF3E8">
  <div class="cab"><span class="fam">📋 JUEGO COMPLETO</span><span class="tags"><span class="tag">CARA B · LO QUE SE SUMA</span></span></div>
  <p class="gana">Es «Amor Fugaz» con <b>tres cosas más</b> (y más 🚩 para salir):</p>
  <ol class="pasos">
    <li><b>👑 Meta:</b> la impresa en la Conquista para tu mesa (3 · 4 · 5 · 6J).</li>
    <li><b>🌀 Manía</b> de la Conquista: vale toda la partida.</li>
    <li><b>📜 Releer el Chat:</b> 1 acción, 3 🍞, cualquier carta del Archivo.</li>
  </ol>
  <table class="esc"><tr><th></th><th>3J</th><th>4J</th><th>5J</th><th>6J</th></tr>{filas_t}</table>
  <p class="nota"><b>💡 Salir:</b> 🚩 en mano + tope de 🍞 + no ser líder + Inversión vacía.</p>
  <p class="nota"><b>🙋 Con 5–6: «¿Quién me da bola?»</b> Decí qué buscás, cada uno ofrece una vez, elegís una o ninguna.</p>
  <div class="pie"><span>MIGAJEROS</span><span>referencia · cara B</span></div>
</div>"""


# Modo introductorio «Amor Fugaz» (revisión 1.7: meta 22 en todas las escalas). Si el GDD trae la fila "Meta Amor Fugaz", se usa esa.
AMOR_FUGAZ = {"meta": "22", "red_flags": "2"}


def html_amor_fugaz(tabla):
    """Revisión 1.7: cara A de la tarjeta de referencia: «Amor Fugaz» completo."""
    meta = AMOR_FUGAZ["meta"]
    fila = next((v for k, v in tabla.items() if "amor fugaz" in k.lower() and "meta" in k.lower()), None)
    if fila and len(fila) == 4 and len(set(fila)) == 1:
        meta = fila[0]
    elif fila:
        avisos.append(f"La meta de «Amor Fugaz» no es igual en todas las escalas: {fila}")
    return f"""
<div class="carta ref fugaz" style="--c:#7A1C24;--t:#F6EBDD">
  <div class="cab"><span class="fam">💘 AMOR FUGAZ</span><span class="tags"><span class="tag">CARA A · 15 MIN</span></span></div>
  <div class="ganar">
    <div><b>👑 {html.escape(meta)} 🍞</b><span>con cualquier cantidad de jugadores</span></div>
    <div><b>💡 {AMOR_FUGAZ["red_flags"]} 🚩</b><span>(3 con 5–6 J) · sin tope de 🍞 · no ser líder · Inversión vacía</span></div>
  </div>
  <ol class="pasos">
    <li><b>Robá.</b> Montón de 3 = +1 🍞. Robá 1.</li>
    <li><b>Tratá</b> con uno: cartas y/o 🍞. Socio +1 🍞.
      <span class="prom">👀 Visto: contá hasta 10 · 1 contraoferta · 🤞 prometer vale.</span></li>
    <li><b>2 acciones:</b> Capricho (máx. 1) · carta · Mercado 2 🍞 · Renovar.
      <span class="prom">🫂 Un «¡Date Cuenta!» por turno no gasta acción.</span></li>
    <li><b>Cerrá</b> con máx. 5 en mano.</li>
  </ol>
  <p class="nota"><b>Inversión</b> máx. 5: la 6.ª es <b>Crisis</b> (te quedás 1, pagás 1 🍞). <b>⚡</b> una por efecto, sin respuesta.</p>
  <p class="nota prim">1.ª partida: <b>El Casi Algo</b>, sin su Manía.</p>
  <div class="pie"><span>MIGAJEROS</span><span>referencia · cara A</span></div>
</div>"""


CSS_REF = """
.ref { gap: 1.1mm; }
.ref .pie { margin-top: auto; }
.ref .gana { margin: 0; font-size: 7.2pt; line-height: 1.2; text-align: center; }
.ref .pasos { margin: 0; padding-left: 3.8mm; font-size: 6.9pt; line-height: 1.2; display: flex; flex-direction: column; gap: .6mm; }
.ref .pasos b { color: var(--c); }
.ref .prom { display: block; margin-top: .4mm; font-weight: 700; color: #232323; }
.ref .nota { margin: 0; font-size: 6.4pt; line-height: 1.18; background: var(--t); border-radius: 1.2mm; padding: .8mm 1.3mm; }
.ref .esc { border-collapse: collapse; width: 100%; font-size: 6pt; line-height: 1.1; }
.ref .esc th, .ref .esc td { border: .15mm solid #d9cfc0; padding: .25mm .6mm; text-align: center; }
.ref .esc th:first-child { text-align: left; white-space: nowrap; }
.ref .esc tr:first-child th { background: #7A1C24; color: #fff; }
.fugaz .pasos { font-size: 7.2pt; gap: .9mm; }
.fugaz .nota { font-size: 6.6pt; padding: 1mm 1.4mm; }
.fugaz { gap: 1.6mm; }
.fugaz .lema { margin: 0; font-size: 7.6pt; font-style: italic; text-align: center; color: #555; }
.fugaz .ganar { display: grid; grid-template-columns: 1fr 1fr; gap: 1mm; }
.fugaz .ganar div { background: radial-gradient(ellipse at 50% 30%, #8A2530 0%, #6B1A21 60%, #4A1117 100%); color: #FAF3E8; box-shadow: inset 0 0 0 .3mm #D9A43A; border-radius: 1.4mm; padding: 1.2mm 1.2mm; font-size: 6.2pt; line-height: 1.15; text-align: center; }
.fugaz .ganar b { display: block; font-size: 12pt; line-height: 1.1; margin-bottom: .3mm; }
.fugaz .ganar b { color: #F2C14E; }
.fugaz .cab { border-bottom-color: #7A1C24; box-shadow: 0 .5mm 0 #D9A43A; }
.fugaz .fuera { background: #fff; border: .25mm dashed var(--c); }
.fugaz .prim { font-size: 7pt; text-align: center; background: none; padding: 0; }
"""

CSS_FICHAS = """
@page { size: 210mm 297mm; }
@font-face { font-family: 'Lilita One'; src: url(../assets/fonts/i7dPIFZ9Zz-WBtRtedDbYEF8RQ.woff2) format('woff2'); }
.hoja { width: 210mm; height: 297mm; }
.fichas { position: absolute; left: 6mm; top: 18mm; display: grid; grid-template-columns: repeat(9, 22mm); gap: 0; }
.ficha { width: 22mm; height: 22mm; display: flex; align-items: center; justify-content: center; }
.ficha .disco { position: relative; width: 20mm; height: 20mm; border-radius: 50%; overflow: hidden;
  background: radial-gradient(circle at 50% 38%, #8A2530 0%, #6B1A21 58%, #4A1117 100%);
  box-shadow: 0 0 0 .2mm #232323; }
.ficha .anillo { position: absolute; inset: 1.1mm; border-radius: 50%; border: .45mm solid #FAF3E8; }
.ficha .anillo::after { content: ""; position: absolute; inset: .6mm; border-radius: 50%; border: .25mm dashed #D9A43A; }
.ficha .num { position: absolute; left: 0; right: 0; top: 3.6mm; text-align: center; font-family: 'Lilita One';
  font-size: 22pt; line-height: 1; color: #FAF3E8; text-shadow: 0 .35mm 0 #3A0A0F; }
.ficha .migas { position: absolute; left: 5.5mm; width: 9mm; height: 4.4mm; bottom: 2.3mm; overflow: visible; }
.ficha .miga { fill: #D9A15A; stroke: #5A2E12; stroke-width: .2; stroke-linejoin: round; }
.ficha .miga-luz { fill: #F5DFAE; }
.ficha .miga-poro { fill: #C9924E; }
.ficha.cinco .miga { fill: #C98A45; }
.ficha.cinco .migas { bottom: 3.3mm; }
.ficha .est { position: absolute; top: 2.3mm; font-size: 4.5pt; line-height: 1; color: #D9A43A; }
.ficha.cinco .disco { background: radial-gradient(circle at 50% 38%, #F6D77A 0%, #E5B44A 55%, #B98322 100%); }
.ficha.cinco .anillo { border-color: #6B1A21; border-width: .6mm; }
.ficha.cinco .anillo::after { border-color: #6B1A21; }
.ficha.cinco .num { color: #6B1A21; text-shadow: 0 .35mm 0 #FAF3E8; }
.ficha.cinco .est { color: #6B1A21; }
.titulo-fichas { position: absolute; left: 6mm; top: 6mm; font-size: 9pt; color: #555; }
"""


# Migas dibujadas (no emoji): pedacitos irregulares de pan, 1 en la ficha de 1 y 5 en la de 5.
_MIGAS = [
    "M-1.7,-0.4 Q-1.5,-1.4 -0.6,-1.3 Q-0.1,-1.9 0.7,-1.4 Q1.7,-1.3 1.6,-0.3 Q2.1,0.6 1.2,1.1 Q0.8,1.8 -0.1,1.4 Q-1.0,1.7 -1.4,0.9 Q-2.1,0.5 -1.7,-0.4 Z",
    "M-1.4,-0.8 Q-0.9,-1.6 0.1,-1.3 Q1.2,-1.6 1.5,-0.6 Q1.9,0.3 1.1,0.9 Q0.6,1.6 -0.4,1.2 Q-1.5,1.3 -1.6,0.3 Q-2.0,-0.3 -1.4,-0.8 Z",
    "M-1.2,-1.1 Q-0.2,-1.7 0.8,-1.1 Q1.8,-0.9 1.4,0.2 Q1.5,1.3 0.4,1.3 Q-0.5,1.8 -1.1,1.0 Q-1.9,0.4 -1.6,-0.4 Q-1.6,-0.9 -1.2,-1.1 Z",
]


def svg_migas(n):
    if n == 1:
        pos = [(0, 0.1, 1.15, 15)]
    else:
        pos = [(-3.0, 0.5, .55, 0), (-1.5, -0.2, .62, 50), (0.1, 0.6, .58, 110), (1.6, -0.1, .6, 160), (3.0, 0.6, .5, 230)]
    migas = []
    for i, (x, y, s, r) in enumerate(pos):
        d = _MIGAS[i % len(_MIGAS)]
        migas.append(f'<g transform="translate({x} {y}) rotate({r}) scale({s})">'
                     f'<path d="{d}" class="miga"/><path d="{d}" class="miga-luz" transform="translate(-.15 -.2) scale(.62)"/>'
                     f'<circle cx=".45" cy=".35" r=".17" class="miga-poro"/><circle cx="-.35" cy="-.15" r=".12" class="miga-poro"/>'
                     f'<circle cx=".1" cy="-.55" r=".1" class="miga-poro"/></g>')
    return f'<svg class="migas" viewBox="-4.5 -2.2 9 4.4">{"".join(migas)}</svg>'


VACIA = '<div class="vacia"></div>'


def planchas_referencia_y_fichas(tabla, fichas, version, copias_ref=6, copias_fugaz=6):
    """Hoja 1: 6 caras A («Amor Fugaz») en la fila de arriba y la de abajo, y los 2 Mapas de la mesa a los costados de la
    fila del medio. Hoja 2: las 6 caras B en los mismos lugares (dorso de la hoja 1). Hoja 3: fichas de Migajas.

    Las caras A están en filas simétricas (1 y 3) y todas son iguales, igual que las B: impresa la hoja 1 y 2 a doble faz,
    cada A tiene una B detrás se dé vuelta la hoja por el borde largo o por el corto. Los mapas no llevan dorso."""
    if copias_fugaz != 6 or copias_ref != 6:
        avisos.append("La hoja de referencia está pensada para 6 tarjetas (una por jugador, máx. 6)")
    a, b = html_amor_fugaz(tabla), html_referencia(tabla)
    mapa = f'<div class="mapa-celda">{html_mapa()}</div>'
    frente = [a] * 3 + [mapa, VACIA, mapa] + [a] * 3
    dorso = [b] * 3 + [VACIA] * 3 + [b] * 3
    hojas = []
    for celdas, rot in ((frente, "cara A «Amor Fugaz» (arriba y abajo) + 2 Mapas de la mesa (al medio, sin dorso)"),
                        (dorso, "cara B «juego completo»: dorso de la hoja anterior")):
        hojas.append(
            f'<section class="hoja"><div class="rotulo" style="left:10.5mm;top:5mm">MIGAJEROS · tarjeta de referencia 63 × 88 mm, 1 por jugador: '
            f'{rot} · {html.escape(version)} · doble faz (borde largo o corto) o recortá y pegá A con B · imprimir al 100%</div>'
            f'<div class="grilla">{"".join(celdas)}</div>{marcas_corte(3, 3, 63, 88, 10.5, 16.5, largo=4)}</section>')
    unos, cincos = fichas
    def ficha(n, clase=""):
        return (f'<div class="ficha {clase}"><div class="disco"><div class="anillo"></div>'
                f'<span class="est" style="left:5.6mm">★</span><span class="est" style="right:5.6mm">★</span>'
                f'<div class="num">{n}</div>{svg_migas(n)}</div></div>')
    lista = [ficha(1)] * unos + [ficha(5, "cinco")] * cincos
    por_hoja = 9 * 12
    for h in range(0, max(len(lista), 1), por_hoja):
        hojas.append(
            f'<section class="hoja"><div class="titulo-fichas">MIGAJEROS · fichas de Migajas: '
            f'{unos} de 1 y {cincos} de 5 (= {unos + 5 * cincos} Migajas) · círculos de 20 mm · recortá por la línea · imprimir al 100% (una sola cara)</div>'
            f'<div class="fichas">{"".join(lista[h:h + por_hoja])}</div></section>')
    return hojas

# ----------------------------------------------------------------------------- PDF con Chrome
NAVEGADORES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
]


def buscar_navegador():
    for ruta in NAVEGADORES:
        if Path(ruta).exists():
            return ruta
    for nombre in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge", "chrome"):
        r = shutil.which(nombre)
        if r:
            return r
    return None


def _imprimir(navegador, html_path, pdf_path):
    Path(pdf_path).unlink(missing_ok=True)  # que un PDF viejo no pase por nuevo si Chrome falla
    cmd = [navegador, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--virtual-time-budget=5000",
           "--run-all-compositor-stages-before-draw", f"--print-to-pdf={pdf_path}", html_path.as_uri()]
    subprocess.run(cmd, check=True, capture_output=True, timeout=120)
    return Path(pdf_path).exists()


def imprimir_pdf(navegador, html_path, pdf_path):
    """Imprime el HTML a PDF. Chrome headless a veces falla en silencio («Printing failed») con ciertas mezclas de
    hojas (pasó con la hoja de caras A + la de caras B de la referencia, 6 dic. 2026): si no sale el PDF, imprime
    cada hoja por separado y las une."""
    if _imprimir(navegador, html_path, pdf_path):
        return
    texto = Path(html_path).read_text(encoding="utf-8")
    partes = re.split(r'(?=<section class="hoja")', texto)
    cabeza, hojas = partes[0], partes[1:]
    if len(hojas) < 2:
        raise RuntimeError(f"Chrome no pudo imprimir {html_path}")
    fin = hojas[-1].rfind("</section>") + len("</section>")
    cola, hojas[-1] = hojas[-1][fin:], hojas[-1][:fin]
    temporales = []
    try:
        for i, h in enumerate(hojas):
            th = Path(html_path).with_name(f"_hoja{i}_{Path(html_path).name}")
            tp = th.with_suffix(".pdf")
            temporales += [th, tp]
            th.write_text(cabeza + h + cola, encoding="utf-8")
            if not _imprimir(navegador, th, tp):
                raise RuntimeError(f"Chrome no pudo imprimir la hoja {i + 1} de {html_path}")
        unir_pdfs(pdf_path, [p for p in temporales if p.suffix == ".pdf"])
    finally:
        for p in temporales:
            p.unlink(missing_ok=True)


def unir_pdfs(destino, origenes):
    """Une PDF completos en orden. Usa PDFKit (macOS, con `swift`) o, si no está, pypdf."""
    if shutil.which("swift"):
        codigo = """
import PDFKit
let a = CommandLine.arguments
let out = PDFDocument()
for ruta in a.dropFirst(2) { let d = PDFDocument(url: URL(fileURLWithPath: ruta))!
  for n in 0..<d.pageCount { out.insert(d.page(at: n)!.copy() as! PDFPage, at: out.pageCount) } }
guard out.write(to: URL(fileURLWithPath: a[1])) else { fatalError("no pude escribir") }
"""
        script = Path(destino).with_name("_unir_planchas.swift")
        script.write_text(codigo)
        try:
            subprocess.run(["swift", str(script), str(destino)] + [str(o) for o in origenes], check=True)
        finally:
            script.unlink(missing_ok=True)
        return
    from pypdf import PdfReader, PdfWriter
    out = PdfWriter()
    for o in origenes:
        for p in PdfReader(str(o)).pages:
            out.add_page(p)
    with open(destino, "wb") as f:
        out.write(f)


def paginas_pdf(pdf_path):
    datos = Path(pdf_path).read_bytes()
    return len(re.findall(rb"/Type\s*/Page[^s]", datos))


# ----------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description="Planchas A4 imprimibles de Migajeros")
    ap.add_argument("--md", default=str(MD_POR_DEFECTO), help="reglamento .md con el catálogo de cartas")
    ap.add_argument("--salida", default=str(AQUI / "salida"))
    ap.add_argument("--solo-html", action="store_true")
    a = ap.parse_args()

    md = Path(a.md)
    version, cartas, dilemas, conquistas = leer_md(md)
    salida = Path(a.salida)
    salida.mkdir(parents=True, exist_ok=True)

    # Chequeos del listado
    por_fam = {}
    for c in cartas:
        por_fam[c["familia"]] = por_fam.get(c["familia"], 0) + c["copias"]
    total = sum(por_fam.values())
    rf = sum(c["copias"] for c in cartas if any("SEÑAL" in t for t in c["etiquetas"]))
    dc = sum(c["copias"] for c in cartas if c["nombre"].startswith("Darse Cuenta"))
    kit = {}
    for c in cartas:
        kit[c["familia"]] = kit.get(c["familia"], 0) + c.get("kit", 0)
    if any(kit.get(f, 0) != 6 for f in ("ATENCION", "HISTERIQUEO", "EXCUSAS")):
        avisos.append(f"Marcas de kit ✦ por familia: {kit} (se esperaban 6 en Atención, Histeriqueo y Excusas)")
    # Mazo fijo (reglamento v1.4, igual que v1.3): 72 cartas comunes + 8 Conquistas, iguales en 3, 4, 5 y 6 jugadores
    if total != 72:
        avisos.append(f"El catálogo suma {total} cartas (el mazo es fijo de 72)")
    if rf != 9:
        avisos.append(f"El catálogo tiene {rf} Red Flags (el mazo fijo lleva 9)")
    if dc != 4:
        avisos.append(f"El catálogo tiene {dc} Darse Cuenta (el mazo fijo lleva 4)")
    if len(conquistas) != 8:
        avisos.append(f"Hay {len(conquistas)} Conquistas (se esperaban 8)")

    hojas_c, n_cartas = planchas_cartas(cartas, dilemas, version)
    hojas_q = planchas_conquistas(conquistas, version)
    html_c = salida / "cartas_comunes_A4.html"
    html_q = salida / "conquistas_A4.html"
    html_c.write_text(documento("Migajeros · cartas comunes", CSS_CARTAS, hojas_c), encoding="utf-8")
    html_q.write_text(documento("Migajeros · Conquistas", CSS_CONQ, hojas_q), encoding="utf-8")
    tabla, fichas = leer_extras(md)
    hojas_r = planchas_referencia_y_fichas(tabla, fichas, version)
    html_r = salida / "referencia_y_migajas_A4.html"
    # las tarjetas de referencia usan el mismo formato de carta; las fichas, su propia hoja
    html_r.write_text(documento("Migajeros · referencia y Migajas", CSS_CARTAS + CSS_MAPA + CSS_REF + CSS_FICHAS.replace("@page { size: 210mm 297mm; }", ""), hojas_r),
                      encoding="utf-8")

    print(f"Reglamento: {md.name} ({version})")
    print(f"Cartas comunes: {n_cartas} ({', '.join(f'{k} {v}' for k, v in por_fam.items())}; {rf} Red Flags, {dc} Darse Cuenta)")
    print(f"Conquistas: {len(conquistas)} · marcas de kit ✦: {sum(c.get('kit', 0) for c in cartas)}")
    print(f"Hojas A4: {len(hojas_c)} de cartas comunes (63×88 mm, 9 por hoja) + {len(hojas_q)} de Conquistas "
          f"(tarot 70×120 mm, 4 por hoja) + {len(hojas_r)} de referencia, mapas y Migajas (6 caras A «Amor Fugaz» + 2 mapas / 6 caras B / "
          f"{sum(fichas)} fichas de 20 mm) = {len(hojas_c) + len(hojas_q) + len(hojas_r)}")

    if not a.solo_html:
        nav = buscar_navegador()
        if not nav:
            print("\nNo encontré Chrome/Edge/Brave. Abrí los .html en el navegador e imprimí a PDF (A4, márgenes: ninguno, escala 100%).")
        else:
            for h, nombre in ((html_c, "cartas_comunes_A4.pdf"), (html_q, "conquistas_A4.pdf"),
                              (html_r, "referencia_y_migajas_A4.pdf")):
                destino = salida / nombre
                imprimir_pdf(nav, h, destino)
                print(f"PDF: {destino}  ({paginas_pdf(destino)} páginas)")

    if avisos:
        print("\nAvisos sobre el listado:")
        for x in avisos:
            print(f"  - {x}")
    else:
        print("\nListado completo: sin campos vacíos.")


if __name__ == "__main__":
    sys.exit(main())
