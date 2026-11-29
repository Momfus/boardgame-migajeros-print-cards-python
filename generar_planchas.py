"""Genera planchas A4 imprimibles de Migajeros a partir del reglamento en Markdown.

Uso:
  python3 generar_planchas.py                     # usa ../Migajeros_GDD_v1-2.md y genera los PDF en ./salida
  python3 generar_planchas.py --md OTRO.md        # otro reglamento con el mismo formato de tablas
  python3 generar_planchas.py --solo-html         # solo genera el HTML (se puede imprimir desde el navegador)

Salida (en imprimibles/salida/):
  cartas_comunes_A4.pdf   · cartas de 63 × 88 mm, 9 por hoja (3 × 3), con marcas de corte
  conquistas_A4.pdf       · cartas de 100 × 150 mm, 2 por hoja (A4 apaisada), con marcas de corte
  referencia_y_migajas_A4.pdf · 6 tarjetas de referencia (63 × 88 mm) + fichas de Migajas (60 de 1 y 12 de 5)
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
MD_POR_DEFECTO = AQUI.parent / "Migajeros_GDD_v1-2.md"

FAMILIAS = {
    "ATENCION": {"nombre": "ATENCIÓN", "color": "#E06A55", "tinte": "#FCECE8", "icono": "💬"},
    "HISTERIQUEO": {"nombre": "HISTERIQUEO", "color": "#D9A800", "tinte": "#FDF6DA", "icono": "⚡"},
    "RED_FLAG": {"nombre": "HISTERIQUEO", "color": "#B82025", "tinte": "#F9E1E2", "icono": "🚩"},
    "EXCUSAS": {"nombre": "EXCUSAS", "color": "#E88D2A", "tinte": "#FDF0E1", "icono": "💭"},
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
                carta = {
                    "nombre": nombre, "copias": copias, "familia": familia, "icono": c[1].strip(),
                    "etiquetas": [e.strip() for e in limpiar(c[2]).split("·") if e.strip()],
                    "regla": limpiar(c[3]), "frase": italica(c[4]),
                }
                for campo in ("icono", "regla", "frase"):
                    if not carta[campo] or carta[campo] in ("—", "-"):
                        avisos.append(f"«{nombre}»: campo '{campo}' vacío")
                cartas.append(carta)

        # Dilemas de «¡Amigo, Date Cuenta!» (tabla 6.2)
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
            '<p class="regla modo"><b>B · ¡Amigo!:</b> apuntá a otro. Elige (vos no cobrás):</p>'
            f'<div class="dilema"><div><span class="dt">NEGARSE</span>{e(d["negarse"])}</div><div><span class="dt">ACEPTAR</span>{e(d["aceptar"])}</div></div>'
        )

    return f"""
<div class="carta" style="--c:{fam['color']};--t:{fam['tinte']}">
  <div class="cab"><span class="fam">{fam['icono']} {fam['nombre']}</span><span class="tags">{etiquetas}</span></div>
  <div class="tit"><span class="ico">{html.escape(c['icono'])}</span><div><h2>{html.escape(titulo)}</h2>{f'<div class="sub">{html.escape(subtitulo)}</div>' if subtitulo else ''}</div></div>
  <div class="ins-fila">{''.join(insignias)}</div>
  <div class="cuerpo">{cuerpo}</div>
  <p class="frase">“{html.escape(c['frase'])}”</p>
  <div class="pie"><span>MIGAJEROS</span><span>{idx}/{total}</span></div>
</div>"""


def html_conquista(q):
    estrellas = "★" * q["estrellas"] + "☆" * (5 - q["estrellas"])
    caps = "".join(
        f'<div class="cap"><span class="cn">C{c["n"]}</span><span class="cp">{e(c["pide"])}</span><span class="pago">{c["paga"]} 🍞</span></div>'
        for c in q["caprichos"])
    return f"""
<div class="conquista">
  <div class="qcab"><span>👑 LA CONQUISTA</span><span class="estr" title="Dificultad">{estrellas}</span></div>
  <h2>{html.escape(q['nombre'])}</h2>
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
.frase { margin: 0; font-size: 6.6pt; font-style: italic; line-height: 1.2; color: #555; text-align: center; min-height: 7mm; display: flex; align-items: center; justify-content: center; }
"""

CSS_CONQ = """
@page { size: 297mm 210mm; }
.hoja { width: 297mm; height: 210mm; }
.grilla { position: absolute; left: 48.5mm; top: 30mm; display: grid; grid-template-columns: repeat(2, 100mm); grid-template-rows: 150mm; }
.conquista { width: 100mm; height: 150mm; border: .25mm solid #d6d6d6; padding: 5mm; display: flex; flex-direction: column; gap: 2.4mm; overflow: hidden; }
.qcab { display: flex; justify-content: space-between; font-size: 8pt; font-weight: 800; letter-spacing: .08em; color: #7A1C24; border-bottom: 1mm solid #7A1C24; padding-bottom: 1.4mm; }
.estr { color: #D9A800; font-size: 11pt; letter-spacing: .05em; }
.conquista h2 { margin: 0; font-size: 18pt; line-height: 1.05; }
.qfrase { margin: 0; font-style: italic; font-size: 9pt; color: #555; }
.ilus { height: 30mm; border: .3mm dashed #ccc; border-radius: 2mm; display: flex; align-items: center; justify-content: center; color: #bbb; font-size: 8pt; }
.caps { display: flex; flex-direction: column; gap: 1.6mm; }
.capt { font-size: 7pt; font-weight: 800; letter-spacing: .06em; color: #7A1C24; }
.cap { display: grid; grid-template-columns: 8mm 1fr 14mm; align-items: center; gap: 2mm; background: #FAF3E8; border-radius: 1.6mm; padding: 2mm; }
.cn { font-weight: 800; font-size: 10pt; color: #7A1C24; }
.cp { font-size: 8.8pt; line-height: 1.2; }
.pago { font-weight: 800; font-size: 11pt; text-align: right; }
.mania { margin-top: auto; border: .4mm solid #2E6F5E; border-radius: 2mm; padding: 2.2mm; font-size: 8.4pt; line-height: 1.25; display: flex; flex-direction: column; gap: 1mm; }
.mania b { color: #2E6F5E; font-size: 8pt; letter-spacing: .04em; }
.pie { font-size: 6.5pt; }
"""

# Achica la tipografía de una carta si el texto no entra (nada se desborda).
JS_AJUSTE = """
<script>
for (const sel of ['.carta', '.conquista']) {
  document.querySelectorAll(sel).forEach(card => {
    for (let paso = 0; paso < 25 && card.scrollHeight > card.clientHeight + 1; paso++) {
      card.querySelectorAll('.regla, .dilema div, .frase, .tit h2, .cp, .mania').forEach(el => {
        const fs = parseFloat(getComputedStyle(el).fontSize);
        if (fs > 6.5) el.style.fontSize = (fs * 0.95) + 'px';
      });
    }
    if (card.scrollHeight > card.clientHeight + 1) card.setAttribute('data-desborde', '1');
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
    hojas = []
    for h in range(0, len(conquistas), 2):
        grupo = [html_conquista(q) for q in conquistas[h:h + 2]]
        n = h // 2 + 1
        hojas.append(
            f'<section class="hoja" id="q{n}"><div class="rotulo" style="left:48.5mm;top:10mm">MIGAJEROS · Conquistas 100 × 150 mm · '
            f'hoja {n}/{(len(conquistas) + 1) // 2} · {html.escape(version)} · imprimir al 100%, A4 apaisada</div>'
            f'<div class="grilla">{"".join(grupo)}</div>{marcas_corte(len(grupo), 1, 100, 150, 48.5, 30)}</section>')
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
    filas_t = ""
    for clave, etiqueta in (("Meta del Rey", "👑 Meta"), ("Red Flags para Darse Cuenta", "🚩 para salir"),
                            ("Tope de Migajas para salir", "🍞 máx. para salir"), ("Migajas iniciales", "🍞 al empezar")):
        vals = tabla.get(clave)
        if vals:
            vals = [v.replace(" o menos", "").replace("sin tope", "—").replace(" · ", "·") for v in vals]
            filas_t += f"<tr><th>{etiqueta}</th>" + "".join(f"<td>{html.escape(v)}</td>" for v in vals) + "</tr>"
    return f"""
<div class="carta ref" style="--c:#7A1C24;--t:#FAF3E8">
  <div class="cab"><span class="fam">📋 REFERENCIA</span><span class="tags"><span class="tag">TU TURNO</span></span></div>
  <ol class="pasos">
    <li><b>Renta y robo:</b> 3 en un montón = +1 🍞. Robá 1.</li>
    <li><b>Un trato</b> con otro jugador. Tu socio cobra +1 🍞.</li>
    <li><b>Dos acciones:</b> Capricho (máx. 1) · jugar carta · Mercado 2 🍞 · Releer 3 🍞 · Renovar.</li>
    <li><b>Cierre:</b> máx. 5 en mano + 1 en el Borrador.</li>
  </ol>
  <p class="nota"><b>Inversión:</b> máx. 5. La 6.ª = <b>Crisis</b>: conservás 1, el resto al mazo, 1 🍞 a tu derecha.</p>
  <table class="esc"><tr><th></th><th>3J</th><th>4J</th><th>5J</th><th>6J</th></tr>{filas_t}</table>
  <p class="nota"><b>💡 Salir:</b> no ser líder + Inversión vacía. <b>«¡Amigo!»:</b> el otro elige negarse o aceptar; vos no cobrás.</p>
  <div class="pie"><span>MIGAJEROS</span><span>referencia</span></div>
</div>"""


CSS_REF = """
.ref .pasos { margin: 0; padding-left: 4mm; font-size: 6.6pt; line-height: 1.22; display: flex; flex-direction: column; gap: .7mm; }
.ref .nota { margin: 0; font-size: 6.2pt; line-height: 1.2; background: var(--t); border-radius: 1.2mm; padding: 1mm 1.4mm; }
.ref .esc { border-collapse: collapse; width: 100%; font-size: 6pt; }
.ref .esc th, .ref .esc td { border: .15mm solid #d9cfc0; padding: .5mm .6mm; text-align: center; }
.ref .esc th:first-child { text-align: left; white-space: nowrap; }
.ref .esc tr:first-child th { background: #7A1C24; color: #fff; }
"""

CSS_FICHAS = """
@page { size: 210mm 297mm; }
.hoja { width: 210mm; height: 297mm; }
.fichas { position: absolute; left: 6mm; top: 18mm; display: grid; grid-template-columns: repeat(9, 22mm); gap: 0; }
.ficha { width: 22mm; height: 22mm; display: flex; align-items: center; justify-content: center; }
.ficha div { width: 20mm; height: 20mm; border-radius: 50%; border: .3mm solid #232323; display: flex; flex-direction: column;
  align-items: center; justify-content: center; line-height: 1; }
.ficha b { font-size: 15pt; }
.ficha span { font-size: 9pt; }
.ficha.cinco div { border: 1.2mm solid #D9A800; }
.titulo-fichas { position: absolute; left: 6mm; top: 6mm; font-size: 9pt; color: #555; }
"""


def planchas_referencia_y_fichas(tabla, fichas, version, copias_ref=6):
    refs = [html_referencia(tabla) for _ in range(copias_ref)]
    hojas = []
    for h in range(0, len(refs), 9):
        grupo = refs[h:h + 9]
        filas = (len(grupo) + 2) // 3
        hojas.append(
            f'<section class="hoja"><div class="rotulo" style="left:10.5mm;top:5mm">MIGAJEROS · tarjetas de referencia 63 × 88 mm '
            f'(1 por jugador) · {html.escape(version)} · imprimir al 100%</div>'
            f'<div class="grilla">{"".join(grupo)}</div>{marcas_corte(3, filas, 63, 88, 10.5, 16.5, largo=4)}</section>')
    unos, cincos = fichas
    lista = [f'<div class="ficha"><div><b>1</b><span>🍞</span></div></div>'] * unos + \
            [f'<div class="ficha cinco"><div><b>5</b><span>🍞</span></div></div>'] * cincos
    for h in range(0, len(lista), 9 * 12):
        hojas.append(
            f'<section class="hoja"><div class="titulo-fichas">MIGAJEROS · fichas de Migajas: {unos} de 1 y {cincos} de 5 '
            f'(= {unos + 5 * cincos} Migajas) · círculos de 20 mm · recortá por la línea · imprimir al 100%</div>'
            f'<div class="fichas">{"".join(lista[h:h + 108])}</div></section>')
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


def imprimir_pdf(navegador, html_path, pdf_path):
    cmd = [navegador, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--virtual-time-budget=5000",
           "--run-all-compositor-stages-before-draw", f"--print-to-pdf={pdf_path}", html_path.as_uri()]
    subprocess.run(cmd, check=True, capture_output=True, timeout=120)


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
    if total != 72:
        avisos.append(f"El catálogo suma {total} cartas (se esperaban 72)")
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
    html_r.write_text(documento("Migajeros · referencia y Migajas", CSS_CARTAS + CSS_REF + CSS_FICHAS.replace("@page { size: 210mm 297mm; }", ""), hojas_r),
                      encoding="utf-8")

    print(f"Reglamento: {md.name} ({version})")
    print(f"Cartas comunes: {n_cartas} ({', '.join(f'{k} {v}' for k, v in por_fam.items())}; {rf} Red Flags, {dc} Darse Cuenta)")
    print(f"Conquistas: {len(conquistas)}")
    print(f"Hojas A4: {len(hojas_c)} de cartas comunes (63×88 mm, 9 por hoja) + {len(hojas_q)} de Conquistas "
          f"(100×150 mm, 2 por hoja apaisada) + {len(hojas_r)} de referencia y Migajas (6 tarjetas 63×88 mm + "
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
