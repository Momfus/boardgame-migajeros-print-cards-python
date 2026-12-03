#!/usr/bin/env python3
"""Archivo de imprenta de Migajeros: pliegos SRA3 (32 × 45 cm) y A3, frente y dorso, con demasía y marcas de corte.

Salidas en ./imprenta:
  Migajeros_imprenta_SRA3.pdf   · 6 pliegos = 12 páginas (impares: frente, pares: dorso)
  Migajeros_imprenta_A3.pdf     · 7 pliegos = 14 páginas
  especificaciones_imprenta.pdf · hoja para la imprenta: medidas, volteo, cortes, cantidades

Qué entra (todo el juego):
  · 72 cartas comunes 63 × 88 mm (dorso común)        · 8 Conquistas 70 × 120 mm (dorso «La Conquista»)
  · 6 tarjetas de referencia 63 × 88 (cara A «Amor Fugaz» al frente, cara B «Juego completo» al dorso)
  · 2 Mapas de la mesa 63 × 88 (dorso «Mapa de la mesa»)
  · 72 fichas de Migajas (60 de 1 y 12 de 5) de 21 × 22 mm con un disco de 20 mm: 6 bloques de 63 × 88 con 12 fichas
    cada uno, misma cara de los dos lados. Se cortan cuadradas con guillotina o redondas con sacabocado de 20 mm.

Imposición: grilla regular centrada en el pliego, cada pieza con 3 mm de demasía y calles de 6 mm entre piezas, así que
todos los cortes son rectas de lado a lado. Marcas de corte en el margen, fuera de la demasía. El dorso de cada pliego es la
página siguiente, espejado para voltear el pliego de costado (como la hoja de un libro): la pieza de la columna 1 del frente
tiene su dorso en la última columna de la página de dorso.

Uso:  python3 generar_imprenta.py   (Chrome/Edge/Brave para el PDF; en macOS une las páginas con PDFKit)
"""
import html
import subprocess
import sys
from pathlib import Path

import generar_planchas as gp
import generar_dorsos as gd

AQUI = Path(__file__).resolve().parent
SALIDA = AQUI / "imprenta"
SANG = 3        # demasía (mm)
CALLE = 6       # separación entre piezas = 2 × demasía
MARGEN_MIN = 12  # del borde del pliego a la línea de corte: 3 de demasía + marcas de 5 mm + aire para la pinza

PLIEGOS = {"SRA3": (320, 450), "A3": (297, 420)}

CSS_IMPRENTA = """
@page { margin: 0; }
* { box-sizing: border-box; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
html, body { margin: 0; padding: 0; font-family: "Helvetica Neue", Helvetica, Arial, sans-serif; color: #232323; }
.pliego { position: relative; overflow: hidden; break-after: page; background: none; }
.pliego:last-child { break-after: auto; }
.pieza { position: absolute; overflow: hidden; }
.pieza > .carta, .pieza > .conquista, .pieza > .mapa { border: none !important; position: absolute; }
.sang { position: absolute; }
.dorso.sin-fondo { background: none !important; }
.cv, .ch { position: absolute; background: #000; }
.cv { width: .12mm; margin-left: -.06mm; }
.ch { height: .12mm; margin-top: -.06mm; }
.slug { position: absolute; font-size: 6.5pt; color: #444; white-space: nowrap; }
.slug b { color: #000; }
.reg { position: absolute; width: 5mm; height: 5mm; margin: -2.5mm 0 0 -2.5mm; border: .12mm solid #000; border-radius: 50%; }
.reg::before, .reg::after { content: ""; position: absolute; background: #000; }
.reg::before { left: 50%; top: -1mm; bottom: -1mm; width: .12mm; margin-left: -.06mm; }
.reg::after { top: 50%; left: -1mm; right: -1mm; height: .12mm; margin-top: -.06mm; }
.celda-fichas { position: absolute; display: grid; grid-template-columns: repeat(3, 21mm); grid-template-rows: repeat(4, 22mm); }
.celda-fichas .ficha { width: 21mm; height: 22mm; }
.celda-fichas .ficha .disco { box-shadow: none; }
"""

FONDO_DORSO = "radial-gradient(ellipse at 50% 50%, #8A2530 0%, #6B1A21 55%, #4A1117 100%)"
FONDO_FICHA = {"1": "#4A1117", "5": "#B98322"}


def limpiar_css(css):
    """Saca @page y las reglas de hoja/grilla de las planchas caseras (acá cada pieza se ubica sola)."""
    fuera = ("@page", ".hoja {", ".grilla {", ".mapa-zona", ".fichas {", ".titulo-fichas", ".rotulo", ".v {", ".h {", ".bloque", "html, body")
    return "\n".join(l for l in css.splitlines() if not l.strip().startswith(fuera))


# ----------------------------------------------------------------------------- piezas
# Cada pieza es (ancho, alto, html_frente(x, y), html_dorso(x, y)); x, y = esquina de la línea de corte en mm.

def con_sangrado(x, y, w, h, fondo, interior):
    return (f'<div class="sang" style="left:{x - SANG}mm;top:{y - SANG}mm;width:{w + 2 * SANG}mm;height:{h + 2 * SANG}mm;'
            f'background:{fondo}"></div>'
            f'<div class="pieza" style="left:{x}mm;top:{y}mm;width:{w}mm;height:{h}mm">{interior}</div>')


def frente_blanco(contenido):
    return lambda x, y, w, h: con_sangrado(x, y, w, h, "#fff", contenido)


def dorso(conquista=False, leyenda=None):
    def f(x, y, w, h):
        inner = gd.html_dorso(0, 0, w, h, conquista=conquista, leyenda=leyenda, clase="sin-fondo")
        return con_sangrado(x, y, w, h, FONDO_DORSO, inner)
    return f


def celda_fichas(valor):
    clase = "cinco" if valor == "5" else ""
    una = (f'<div class="ficha {clase}"><div class="disco"><div class="anillo"></div>'
           f'<span class="est" style="left:5.6mm">★</span><span class="est" style="right:5.6mm">★</span>'
           f'<div class="num">{valor}</div>{gp.svg_migas(int(valor))}</div></div>')

    def f(x, y, w, h):
        return con_sangrado(x, y, w, h, FONDO_FICHA[valor], f'<div class="celda-fichas">{una * 12}</div>')
    return f


def piezas_del_juego():
    version, cartas, dilemas, conquistas = gp.leer_md(gp.MD_POR_DEFECTO)
    tabla, (unos, cincos) = gp.leer_extras(gp.MD_POR_DEFECTO)
    metas = gp.metas_por_escala()
    chicas, grandes = [], []
    for c in cartas:
        for k in range(1, c["copias"] + 1):
            chicas.append(("carta", frente_blanco(gp.html_carta(c, k, c["copias"], dilemas)), dorso()))
    for _ in range(6):
        chicas.append(("referencia", frente_blanco(gp.html_amor_fugaz(tabla)), frente_blanco(gp.html_referencia(tabla))))
    for _ in range(2):
        chicas.append(("mapa", frente_blanco(gp.html_mapa()), dorso(leyenda="MAPA DE LA MESA")))
    if unos % 12 or cincos % 12:
        gp.avisos.append(f"Las fichas ({unos} de 1 y {cincos} de 5) no llenan bloques de 12: se redondea hacia arriba")
    for valor, n in (("1", unos), ("5", cincos)):
        for _ in range(-(-n // 12)):
            chicas.append((f"fichas{valor}", celda_fichas(valor), celda_fichas(valor)))
    for q in conquistas:
        grandes.append(("conquista", frente_blanco(gp.html_conquista(q, metas)), dorso(conquista=True)))
    return version, chicas, grandes, (unos, cincos)


# ----------------------------------------------------------------------------- imposición
def mejor_grilla(pliego, w, h):
    """Prueba el pliego vertical y apaisado y se queda con el que entra más piezas."""
    corto, largo = PLIEGOS[pliego]
    opciones = []
    for W, H in ((corto, largo), (largo, corto)):
        cols = (W - 2 * MARGEN_MIN + CALLE) // (w + CALLE)
        filas = (H - 2 * MARGEN_MIN + CALLE) // (h + CALLE)
        opciones.append((cols * filas, W, H, int(cols), int(filas)))
    return max(opciones)


def marcas(xs, ys, x0, y0, x1, y1):
    """Marcas de corte en el margen: empiezan 1 mm más allá de la demasía y miden 5 mm."""
    m, ini, largo = [], SANG + 1, 5
    for x in xs:
        m.append(f'<div class="cv" style="left:{x}mm;top:{y0 - ini - largo}mm;height:{largo}mm"></div>')
        m.append(f'<div class="cv" style="left:{x}mm;top:{y1 + ini}mm;height:{largo}mm"></div>')
    for y in ys:
        m.append(f'<div class="ch" style="top:{y}mm;left:{x0 - ini - largo}mm;width:{largo}mm"></div>')
        m.append(f'<div class="ch" style="top:{y}mm;left:{x1 + ini}mm;width:{largo}mm"></div>')
    return "".join(m)


def pliegos_de(piezas, pliego, w, h, nombre, n0, total, resumen):
    por, W, H, cols, filas = mejor_grilla(pliego, w, h)
    ancho, alto = cols * (w + CALLE) - CALLE, filas * (h + CALLE) - CALLE
    x0, y0 = (W - ancho) / 2, (H - alto) / 2
    xs = sorted({x0 + c * (w + CALLE) + d for c in range(cols) for d in (0, w)})
    ys = sorted({y0 + r * (h + CALLE) + d for r in range(filas) for d in (0, h)})
    paginas = []
    for i in range(0, len(piezas), por):
        grupo = piezas[i:i + por]
        n = n0 + i // por
        cuenta = {}
        for tipo, _, _ in grupo:
            cuenta[tipo] = cuenta.get(tipo, 0) + 1
        resumen.append((n, W, H, w, h, cols, filas, cuenta))
        for cara in ("FRENTE", "DORSO"):
            cuerpo = []
            for k, (tipo, fr, do) in enumerate(grupo):
                c, r = k % cols, k // cols
                if cara == "DORSO":
                    c = cols - 1 - c  # espejo para el volteo lateral
                x, y = x0 + c * (w + CALLE), y0 + r * (h + CALLE)
                cuerpo.append((fr if cara == "FRENTE" else do)(x, y, w, h))
            detalle = " + ".join(f"{v} {DESCR[t]}" for t, v in cuenta.items())
            slug = (f'<div class="slug" style="left:{x0}mm;top:{max(2, y0 - 13)}mm">MIGAJEROS · <b>pliego {n}/{total} · {cara}</b>'
                    f' · {pliego} {W} × {H} mm · {detalle} · {nombre} {w} × {h} mm + 3 mm de demasía · '
                    f'{"dorso: volteo lateral (como la hoja de un libro)" if cara == "FRENTE" else "dorso del pliego " + str(n) + ": va detrás del frente " + str(n)}</div>')
            paginas.append((cuerpo, marcas(xs, ys, x0, y0, x0 + ancho, y0 + alto) + slug))
    return paginas, n0 + -(-len(piezas) // por)


DESCR = {"carta": "cartas", "referencia": "referencias (A/B)", "mapa": "mapas", "fichas1": "bloques de 12 fichas de 1",
         "fichas5": "bloques de 12 fichas de 5", "conquista": "Conquistas"}


def documento(paginas, W, H):
    css = (gp.CSS_BASE + limpiar_css(gp.CSS_CARTAS) + limpiar_css(gp.CSS_CONQ) + limpiar_css(gp.CSS_MAPA)
           + limpiar_css(gp.CSS_REF) + limpiar_css(gp.CSS_FICHAS) + gd.FUENTES + limpiar_css(gd.CSS)
           + CSS_IMPRENTA)
    # Las páginas pueden ser verticales o apaisadas: tamaño por página con @page con nombre.
    return (f'<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Migajeros · imprenta</title>'
            f'<style>{css}@page {{ size: {W}mm {H}mm; }}</style></head><body>{"".join(paginas)}{gp.JS_AJUSTE}</body></html>')


def unir(destino, pdfs):
    codigo = """
import PDFKit
let a = CommandLine.arguments; let out = PDFDocument()
for r in a.dropFirst(2) { let d = PDFDocument(url: URL(fileURLWithPath: r))!
  for i in 0..<d.pageCount { out.insert(d.page(at: i)!, at: out.pageCount) } }
guard out.write(to: URL(fileURLWithPath: a[1])) else { fatalError("no pude escribir") }
"""
    s = SALIDA / "_unir.swift"
    s.write_text(codigo)
    try:
        subprocess.run(["swift", str(s), str(destino)] + [str(p) for p in pdfs], check=True)
    finally:
        s.unlink(missing_ok=True)


def armar(pliego, nav, chicas, grandes):
    """Un PDF por tamaño de página (Chrome imprime un solo tamaño por documento) y después se unen."""
    resumen, partes, n = [], [], 1
    total = (-(-len(chicas) // mejor_grilla(pliego, 63, 88)[0])) + (-(-len(grandes) // mejor_grilla(pliego, 70, 120)[0]))
    for piezas, w, h, nombre in ((chicas, 63, 88, "piezas"), (grandes, 70, 120, "Conquistas")):
        pags, n = pliegos_de(piezas, pliego, w, h, nombre, n, total, resumen)
        W, H = mejor_grilla(pliego, w, h)[1:3]
        for k, (cuerpo, extra) in enumerate(pags):
            partes.append(pagina_pdf(nav, cuerpo, extra, W, H, SALIDA / f"_{pliego}_{w}x{h}_{k:02d}"))
    destino = SALIDA / f"Migajeros_imprenta_{pliego}.pdf"
    unir(destino, partes)
    for p_ in partes:
        p_.unlink()
    return destino, resumen


def pagina_pdf(nav, cuerpo, extra, W, H, base):
    """Una página a PDF. Chrome headless no imprime páginas muy cargadas (muchos emoji y SVG): en ese caso la página se
    parte en dos mitades de piezas, cada una se imprime sola (fondo transparente) y se superponen en una sola página."""
    html_p, pdf_p = base.with_suffix(".html"), base.with_suffix(".pdf")
    html_p.write_text(documento([f'<section class="pliego" style="width:{W}mm;height:{H}mm">{"".join(cuerpo)}{extra}</section>'], W, H),
                      encoding="utf-8")
    for _ in range(2):
        gp.imprimir_pdf(nav, html_p, pdf_p)
        if pdf_p.exists():
            break
    html_p.unlink()
    if pdf_p.exists():
        return pdf_p
    if len(cuerpo) < 2:
        raise SystemExit(f"Chrome no pudo imprimir {html_p.name}")
    m = len(cuerpo) // 2
    a = pagina_pdf(nav, cuerpo[:m], extra, W, H, Path(str(base) + "a"))
    b = pagina_pdf(nav, cuerpo[m:], "", W, H, Path(str(base) + "b"))
    superponer(pdf_p, [a, b])
    a.unlink()
    b.unlink()
    return pdf_p


def superponer(destino, pdfs):
    """Dibuja la primera página de cada PDF, una encima de la otra, en una sola página (vectorial, con Quartz)."""
    codigo = """
import Quartz
let a = CommandLine.arguments
let docs = a.dropFirst(2).map { CGPDFDocument(URL(fileURLWithPath: $0) as CFURL)! }
var caja = docs[0].page(at: 1)!.getBoxRect(.mediaBox)
let ctx = CGContext(URL(fileURLWithPath: a[1]) as CFURL, mediaBox: &caja, nil)!
ctx.beginPDFPage(nil)
for d in docs { ctx.drawPDFPage(d.page(at: 1)!) }
ctx.endPDFPage(); ctx.closePDF()
"""
    s = SALIDA / "_superponer.swift"
    s.write_text(codigo)
    try:
        subprocess.run(["swift", str(s), str(destino)] + [str(p) for p in pdfs], check=True)
    finally:
        s.unlink(missing_ok=True)


def especificaciones(resumenes, version, unos_cincos):
    unos, cincos = unos_cincos
    bloques = []
    for pliego, (archivo, resumen) in resumenes.items():
        filas = "".join(
            f"<tr><td>{n}</td><td>{W} × {H}</td><td>{cols} × {filas} de {w} × {h}</td><td>{html.escape(' + '.join(f'{v} {DESCR[t]}' for t, v in c.items()))}</td></tr>"
            for n, W, H, w, h, cols, filas, c in resumen)
        bloques.append(f"<h2>{pliego} · <code>{archivo.name}</code> · {len(resumen)} pliegos = {2 * len(resumen)} páginas</h2>"
                       f"<table><tr><th>Pliego</th><th>Página (mm)</th><th>Grilla</th><th>Contenido</th></tr>{filas}</table>")
    return f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Migajeros · especificaciones de imprenta</title>
<style>@page {{ size: 210mm 297mm; margin: 14mm 15mm; }} body {{ font-family: "Helvetica Neue", Arial, sans-serif; font-size: 9.5pt; color: #232323; line-height: 1.35; }}
h1 {{ color: #6B1A21; font-size: 18pt; margin: 0 0 1mm; }} h2 {{ color: #6B1A21; font-size: 11pt; margin: 5mm 0 1.5mm; }}
table {{ border-collapse: collapse; width: 100%; font-size: 8.5pt; }} th, td {{ border: .2mm solid #cbb; padding: 1mm 1.5mm; text-align: left; vertical-align: top; }}
th {{ background: #6B1A21; color: #fff; }} ul {{ margin: 1mm 0; padding-left: 5mm; }} li {{ margin: .6mm 0; }} code {{ font-size: 8.5pt; }}
.sub {{ color: #777; margin: 0 0 4mm; }}</style></head><body>
<h1>Migajeros · especificaciones para la imprenta</h1>
<p class="sub">{html.escape(version)} · archivo generado por <code>generar_imprenta.py</code></p>
<h2>Trabajo</h2>
<ul>
<li><b>Papel:</b> ilustración (estucado) de 300 g, mate o brillo. Impresión digital láser color, <b>frente y dorso</b> (4/4).</li>
<li><b>Páginas:</b> impares = frente, pares = dorso del mismo pliego. <b>Volteo lateral</b>: el dorso está espejado para dar vuelta el pliego sobre su borde izquierdo/derecho, como la hoja de un libro. Cada página lleva en el margen «pliego N · FRENTE / DORSO».</li>
<li><b>Demasía:</b> 3 mm alrededor de cada pieza; calles de 6 mm entre piezas. <b>Marcas de corte</b> en el margen, a 4 mm de la línea de corte.</li>
<li><b>Escala:</b> 100 %. No ajustar a la página.</li>
<li><b>Color:</b> el PDF está en RGB (sRGB) con las fuentes incrustadas. Pedir que el RIP convierta a CMYK con su perfil y <b>una prueba de color</b> del pliego 1 frente y dorso antes de tirar todo (el bordó #6B1A21 es el color a cuidar).</li>
</ul>
<h2>Piezas y medidas finales</h2>
<table><tr><th>Pieza</th><th>Medida final</th><th>Cantidad</th><th>Dorso</th></tr>
<tr><td>Cartas comunes</td><td>63 × 88 mm</td><td>72</td><td>Dorso común (paloma con corona + «Migajeros»)</td></tr>
<tr><td>Conquistas (tarot)</td><td>70 × 120 mm</td><td>8</td><td>Dorso «La Conquista»</td></tr>
<tr><td>Tarjetas de referencia</td><td>63 × 88 mm</td><td>6</td><td>Cara A «Amor Fugaz» / cara B «Juego completo»</td></tr>
<tr><td>Mapa de la mesa</td><td>63 × 88 mm</td><td>2</td><td>Dorso «Mapa de la mesa»</td></tr>
<tr><td>Fichas de Migajas</td><td>21 × 22 mm (disco de 20 mm)</td><td>{unos} de 1 + {cincos} de 5</td><td>Igual a los dos lados</td></tr></table>
<h2>Corte</h2>
<ul>
<li>Todo se corta con guillotina en rectas de lado a lado: primero las tiras horizontales siguiendo las marcas de los costados, después cada tira en vertical. En cada calle de 6 mm van dos cortes (se descarta la tira de 6 mm).</li>
<li><b>Fichas:</b> vienen en bloques de 63 × 88 mm (12 fichas, 3 columnas × 4 filas). Después de separar el bloque como si fuera una carta, cortarlo cada <b>21 mm</b> en vertical y cada <b>22 mm</b> en horizontal: quedan fichas casi cuadradas con el disco al centro y el fondo del mismo color hasta el borde. Si se quieren <b>redondas</b>, usar un <b>sacabocado de 20 mm</b> centrado en cada disco en lugar de los cortes internos.</li>
<li>Opcional: <b>puntas redondeadas de 3 mm</b> en cartas, Conquistas, referencias y mapas (el marco del dorso está pensado para ese radio).</li>
</ul>
{"".join(bloques)}
<h2>Si la imprenta pide otra cosa</h2>
<ul>
<li>Si su máquina da vuelta el pliego <b>por la cabeza</b> (de arriba hacia abajo) en lugar de lateral, avisar: hay que rearmar los dorsos (los pliegos con cartas comunes solas no cambian, pero el de referencias, mapas y fichas sí).</li>
<li>Si exigen <b>PDF/X o CMYK</b>, se puede convertir este PDF con Ghostscript o Acrobat; no se hizo acá.</li>
</ul>
</body></html>"""


def main():
    SALIDA.mkdir(exist_ok=True)
    nav = gp.buscar_navegador()
    if not nav:
        print("Necesito Chrome, Edge o Brave para generar el PDF.")
        return 1
    version, chicas, grandes, uc = piezas_del_juego()
    resumenes = {}
    for pliego in ("SRA3", "A3"):
        destino, resumen = armar(pliego, nav, chicas, grandes)
        resumenes[pliego] = (destino, resumen)
        print(f"PDF: {destino}  ({len(resumen)} pliegos, {2 * len(resumen)} páginas)")
    esp_html = SALIDA / "_especificaciones.html"
    esp_html.write_text(especificaciones(resumenes, version, uc), encoding="utf-8")
    gp.imprimir_pdf(nav, esp_html, SALIDA / "especificaciones_imprenta.pdf")
    esp_html.unlink()
    print(f"PDF: {SALIDA / 'especificaciones_imprenta.pdf'}")
    if gp.avisos:
        print("Avisos:", *gp.avisos, sep="\n  - ")
    return 0


if __name__ == "__main__":
    sys.exit(main())
