#!/usr/bin/env python3
"""Dorsos de las 80 cartas de Migajeros (72 comunes + 8 Conquistas), alineados con las planchas de frente.

Salidas en ./salida:
  dorsos_A4.pdf               · solo los dorsos (8 hojas de cartas comunes + 2 de Conquistas + 1 de caras B de la
                                referencia), para volver a pasar por la impresora las hojas de frente ya impresas
  cartas_doble_faz_A4.pdf     · todo el juego en un solo trabajo doble faz (24 páginas A4 verticales): cada hoja de
                                frente seguida de su dorso; la hoja de fichas lleva una página en blanco detrás

Cómo calza (corrección del 6 dic. 2026): todas las hojas son A4 vertical y cada grilla está centrada y es simétrica
de izquierda a derecha y de arriba abajo (cartas 3 × 3, Conquistas 2 × 2, referencia con las caras A/B en las filas
1 y 3). Como los dorsos de un mismo tipo son todos iguales, cada dorso cae detrás de su carta se dé vuelta la hoja
por el borde largo o por el corto. Antes las Conquistas iban en hojas apaisadas con el Mapa al costado: al mezclar
orientaciones, muchas impresoras giran las apaisadas y el dorso quedaba corrido.

El dorso es simétrico al girarlo 180° (logo arriba y abajo, paloma al centro): da igual cómo quede la carta en la mano.
Cada bloque de dorsos tiene 3 mm de sangrado alrededor para que un corrimiento chico de la impresora no deje bordes blancos.

Uso:  python3 generar_dorsos.py   (primero corré generar_planchas.py: lee sus PDF de frente para el intercalado)
"""
import shutil
import subprocess
import sys
from pathlib import Path

import generar_planchas as gp

AQUI = Path(__file__).resolve().parent
SALIDA = AQUI / "salida"
SANGRADO = 3  # mm

FUENTES = """
@font-face { font-family: 'Lilita One'; src: url(../assets/fonts/i7dPIFZ9Zz-WBtRtedDbYEF8RQ.woff2) format('woff2');
  unicode-range: U+0000-00FF, U+0131, U+0152-0153, U+2000-206F; }
@font-face { font-family: 'Lilita One'; src: url(../assets/fonts/i7dPIFZ9Zz-WBtRtedDbYE98RWq7.woff2) format('woff2');
  unicode-range: U+0100-02BA, U+1E00-1E9F; }
"""

CSS = """
@page { margin: 0; }
* { box-sizing: border-box; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
html, body { margin: 0; padding: 0; font-family: "Helvetica Neue", Helvetica, Arial, sans-serif; }
.hoja { position: relative; overflow: hidden; break-after: page; background: #fff; }
.hoja:last-child { break-after: auto; }
.v { width: 210mm; height: 297mm; }
.h { width: 297mm; height: 210mm; }
.rotulo { position: absolute; font-size: 7pt; color: #999; }
.bloque { position: absolute; background: #561319; }
.dorso { position: absolute; overflow: hidden;
  background: radial-gradient(ellipse at 50% 50%, #8A2530 0%, #6B1A21 55%, #4A1117 100%); }
.marco { position: absolute; inset: 2.6mm; border: .55mm solid #FAF3E8; border-radius: 3mm; }
.marco::after { content: ""; position: absolute; inset: .9mm; border: .25mm solid #D9A43A; border-radius: 2.2mm; }
.esq { position: absolute; color: #D9A43A; font-size: 6pt; line-height: 1; }
.logo { position: absolute; left: 50%; transform: translateX(-50%); clip-path: inset(3% 0 0 0); }
.logo.abajo { transform: translateX(-50%) rotate(180deg); }
.medalla { position: absolute; left: 50%; top: 50%; transform: translate(-50%, -50%); border-radius: 50%;
  box-shadow: 0 0 0 .5mm #FAF3E8, 0 0 0 1mm #4A1117; overflow: hidden; }
.medalla img { width: 106%; height: 106%; margin: -3%; display: block; }
.cinta { position: absolute; left: 0; right: 0; text-align: center; font-family: 'Lilita One'; color: #D9A43A;
  letter-spacing: .18em; }
.cinta.abajo { transform: rotate(180deg); }
"""


def html_dorso(x, y, w, h, conquista=False, leyenda=None, clase=""):
    """Un dorso de w × h mm con su esquina superior izquierda en (x, y). `leyenda` agrega una cinta (p. ej. el Mapa)."""
    if conquista:
        logo_w, logo_top, med = 58, 6.5, 50
        cinta = ('<div class="cinta" style="top:29.6mm;font-size:7.5pt">✦ LA CONQUISTA ✦</div>'
                 '<div class="cinta abajo" style="bottom:29.6mm;font-size:7.5pt">✦ LA CONQUISTA ✦</div>')
    elif leyenda:
        logo_w, logo_top, med = 46, 4.6, 30
        cinta = (f'<div class="cinta" style="top:23.4mm;font-size:6pt">✦ {leyenda} ✦</div>'
                 f'<div class="cinta abajo" style="bottom:23.4mm;font-size:6pt">✦ {leyenda} ✦</div>')
    else:
        logo_w, logo_top, med = 50, 5, 35
        cinta = ""
    logo_h = logo_w * 530 / 1360
    esq = "".join(f'<div class="esq" style="{v}:4.4mm;{hz}:4.4mm">★</div>'
                  for v in ("top", "bottom") for hz in ("left", "right"))
    return (f'<div class="dorso {clase}" style="left:{x}mm;top:{y}mm;width:{w}mm;height:{h}mm">'
            f'<div class="marco"></div>{esq}'
            f'<img class="logo" src="../assets/logo.png" style="width:{logo_w}mm;top:{logo_top}mm" alt="Migajeros">'
            f'<div class="medalla" style="width:{med}mm;height:{med}mm"><img src="../assets/medal.png" alt=""></div>'
            f'<img class="logo abajo" src="../assets/logo.png" style="width:{logo_w}mm;bottom:{logo_top}mm;height:{logo_h:.2f}mm" alt="">'
            f'{cinta}</div>')


def bloque(x0, y0, cols, filas, w, h, conquista=False):
    s = SANGRADO
    partes = [f'<div class="bloque" style="left:{x0 - s}mm;top:{y0 - s}mm;width:{cols * w + 2 * s}mm;height:{filas * h + 2 * s}mm"></div>']
    for j in range(filas):
        for i in range(cols):
            partes.append(html_dorso(x0 + i * w, y0 + j * h, w, h, conquista))
    return "".join(partes)


def hojas_comunes(n_hojas, por_hoja_ult):
    """Misma grilla que planchas_cartas(): 3 × 3 desde (10,5 ; 16,5) mm, centrada en la hoja."""
    hojas = []
    for n in range(1, n_hojas + 1):
        cartas = 9 if n < n_hojas else por_hoja_ult
        filas = (cartas + 2) // 3
        hojas.append(f'<section class="hoja v"><div class="rotulo" style="left:10.5mm;top:5mm">MIGAJEROS · dorsos de cartas comunes · '
                     f'detrás de la hoja {n}/{n_hojas} · doble faz (borde largo o corto) · imprimir al 100%</div>'
                     f'{bloque(10.5, 16.5, 3, filas, 63, 88)}</section>')
    return hojas


def hojas_conquistas(n_conq):
    """Mismas posiciones que planchas_conquistas(): 2 × 2 de 70 × 120 mm centradas en A4 vertical."""
    hojas, por_hoja = [], 4
    x0, y0 = (210 - 2 * 70) / 2, (297 - 2 * 120) / 2
    total_h = (n_conq + por_hoja - 1) // por_hoja
    for h in range(0, n_conq, por_hoja):
        k = min(por_hoja, n_conq - h)
        n = h // por_hoja + 1
        hojas.append(f'<section class="hoja v"><div class="rotulo" style="left:{x0}mm;top:8mm">MIGAJEROS · dorsos de Conquistas · '
                     f'detrás de la hoja {n}/{total_h} · doble faz (borde largo o corto) · imprimir al 100%</div>'
                     f'{bloque(x0, y0, 2, (k + 1) // 2, 70, 120, conquista=True)}</section>')
    return hojas


def documento(titulo, pagina, hojas):
    return (f'<!doctype html><html lang="es"><head><meta charset="utf-8"><title>{titulo}</title>'
            f'<style>{FUENTES}{CSS}@page {{ size: {pagina}; }}</style></head><body>{"".join(hojas)}</body></html>')


def unir(destino, paginas):
    """Une páginas de varios PDF. paginas: lista de (pdf, índice 0-based); (None, _) = página A4 en blanco.
    Usa PDFKit (macOS, con `swift`) o, si no está, pypdf."""
    if shutil.which("swift"):
        codigo = """
import PDFKit
let a = CommandLine.arguments
let out = PDFDocument(); var docs = [String: PDFDocument]()
var i = 2
while i < a.count { let ruta = a[i], n = Int(a[i + 1])!
  if ruta == "-" { out.insert(PDFPage(), at: out.pageCount); let p = out.page(at: out.pageCount - 1)!
    p.setBounds(CGRect(x: 0, y: 0, width: 595.28, height: 841.89), for: .mediaBox); i += 2; continue }
  if docs[ruta] == nil { docs[ruta] = PDFDocument(url: URL(fileURLWithPath: ruta))! }
  out.insert(docs[ruta]!.page(at: n)!.copy() as! PDFPage, at: out.pageCount); i += 2 }
guard out.write(to: URL(fileURLWithPath: a[1])) else { fatalError("no pude escribir") }
"""
        script = SALIDA / "_unir.swift"
        script.write_text(codigo)
        args = [str(destino)] + [x for p, n in paginas for x in (str(p) if p else "-", str(n))]
        try:
            subprocess.run(["swift", str(script)] + args, check=True)
        finally:
            script.unlink(missing_ok=True)
        return
    from pypdf import PdfReader, PdfWriter
    out, lectores = PdfWriter(), {}
    for p, n in paginas:
        if p is None:
            out.add_blank_page(595.28, 841.89)
            continue
        lectores.setdefault(str(p), PdfReader(str(p)))
        out.add_page(lectores[str(p)].pages[n])
    with open(destino, "wb") as f:
        out.write(f)


def main():
    version, cartas, _, conquistas = gp.leer_md(gp.MD_POR_DEFECTO)
    total = sum(c["copias"] for c in cartas)
    n_hojas = (total + 8) // 9
    ult = total - 9 * (n_hojas - 1)
    SALIDA.mkdir(exist_ok=True)
    html_c = SALIDA / "dorsos_comunes_A4.html"
    html_q = SALIDA / "dorsos_conquistas_A4.html"
    html_c.write_text(documento("Migajeros · dorsos de cartas comunes", "210mm 297mm", hojas_comunes(n_hojas, ult)), encoding="utf-8")
    html_q.write_text(documento("Migajeros · dorsos de Conquistas", "210mm 297mm", hojas_conquistas(len(conquistas))), encoding="utf-8")
    nav = gp.buscar_navegador()
    if not nav:
        print("No encontré Chrome/Edge/Brave: abrí los .html de salida/ e imprimí a PDF (A4, sin márgenes, 100%).")
        return 1
    pdf_c, pdf_q = SALIDA / "_dorsos_comunes.pdf", SALIDA / "_dorsos_conquistas.pdf"
    gp.imprimir_pdf(nav, html_c, pdf_c)
    gp.imprimir_pdf(nav, html_q, pdf_q)
    nq = gp.paginas_pdf(pdf_q)
    ref = SALIDA / "referencia_y_migajas_A4.pdf"  # hoja 1: caras A + mapas · hoja 2: caras B · hoja 3: fichas
    dorsos = [(pdf_c, i) for i in range(n_hojas)] + [(pdf_q, i) for i in range(nq)]
    if ref.exists():
        dorsos.append((ref, 1))
    unir(SALIDA / "dorsos_A4.pdf", dorsos)
    frente_c, frente_q = SALIDA / "cartas_comunes_A4.pdf", SALIDA / "conquistas_A4.pdf"
    if frente_c.exists() and frente_q.exists() and ref.exists():
        inter = [x for i in range(n_hojas) for x in ((frente_c, i), (pdf_c, i))]
        inter += [x for i in range(nq) for x in ((frente_q, i), (pdf_q, i))]
        inter += [(ref, 0), (ref, 1)]
        for i in range(2, gp.paginas_pdf(ref)):
            inter += [(ref, i), (None, 0)]  # fichas: una cara, con la vuelta en blanco
        unir(SALIDA / "cartas_doble_faz_A4.pdf", inter)
        print(f"PDF: {SALIDA / 'cartas_doble_faz_A4.pdf'}  ({len(inter)} páginas: frente y dorso intercalados)")
    else:
        print("Faltan los PDF de frente: corré antes generar_planchas.py para el intercalado.")
    pdf_c.unlink()
    pdf_q.unlink()
    print(f"PDF: {SALIDA / 'dorsos_A4.pdf'}  ({len(dorsos)} páginas: {total} dorsos comunes + {len(conquistas)} de Conquistas + caras B de la referencia · {version})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
