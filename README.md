# Planchas imprimibles (cartas proxy) · revisión 1.7

Genera PDFs A4 listos para imprimir en casa, recortar y jugar, a partir del catálogo del reglamento
(`../reglas/Migajeros_GDD.md`, secciones 3, 6.2, 7 y 8) y de las metas de `../simulador-python/data/conquistas.json`.

```bash
cd imprimibles
python3 generar_planchas.py            # PDFs en ./salida
python3 generar_planchas.py --solo-html
```

- `salida/cartas_comunes_A4.pdf`: 72 cartas de 63 × 88 mm, 9 por hoja (3 × 3), 8 hojas.
  - Revisión 1.7: **Excusas en violeta** (antes mostaza), **ícono de familia grande** en el borde, **✦ KIT** en el pie de las 18 cartas del kit, **↺ AL MAZO** en las 9 Red Flags, y en las 4 Darse Cuenta «B · ¡Date Cuenta! (no gasta acción, 1 por turno)» con el renglón *Esta vez va a cambiar porque…* debajo de NEGARSE.
- `salida/conquistas_A4.pdf`: 8 Conquistas **tarot de 70 × 120 mm**, 4 por hoja A4 vertical (2 × 2, centradas), 2 hojas. Cada una trae **la meta del Rey para 3 · 4 · 5 · 6 jugadores** en números grandes.
- `salida/referencia_y_migajas_A4.pdf`, 3 hojas:
  - **Hoja 1:** 6 **caras A «Amor Fugaz»** de la tarjeta de referencia (63 × 88 mm; filas de arriba y de abajo) y, en la fila del medio, los 2 **🗺️ Mapas de la mesa** (sin dorso).
  - **Hoja 2:** las 6 **caras B «juego completo»** en los mismos lugares: es el dorso de la hoja 1. A doble faz cada A queda con una B detrás; si imprimís de una sola cara, recortá y pegá una A con una B.
  - **Hoja 3:** 72 fichas de Migajas de 20 mm (60 de 1 y 12 de 5, que suman 120). Una sola cara.
  - Son **6 tarjetas de referencia, una por jugador (máximo 6)**. Cada una tiene dos caras, por eso ves «Amor Fugaz» 6 veces en la hoja 1 y la B también lo nombra («es Amor Fugaz con tres cosas más»).

## Dorsos (doble faz)

```bash
python3 generar_dorsos.py              # después de generar_planchas.py
```

- `salida/cartas_doble_faz_A4.pdf`: **todo el juego en un solo trabajo doble faz**, 24 páginas A4 verticales (12 hojas): 8 de cartas comunes, 2 de Conquistas, la referencia (A con B detrás) y las fichas (con la vuelta en blanco).
- `salida/dorsos_A4.pdf`: solo los dorsos (8 de cartas comunes + 2 de Conquistas + las caras B), para volver a pasar por la impresora hojas de frente ya impresas.
- **Doble faz por el borde largo o por el corto: las dos funcionan.** Desde el 6/12/2026 todas las hojas son verticales y cada grilla está centrada y es simétrica (cartas 3 × 3, Conquistas 2 × 2, referencias en las filas 1 y 3). Como todos los dorsos de un tipo son iguales, cada uno cae detrás de su carta se dé vuelta la hoja como se dé vuelta. Antes las Conquistas iban en hojas apaisadas con el Mapa al costado: en un mismo trabajo con hojas verticales, muchas impresoras giran las apaisadas y el dorso quedaba corrido.
- Imprimí al **100% / tamaño real** (nunca «ajustar a la página»: achica distinto frente y dorso).
- Cada bloque de dorsos tiene 3 mm de sangrado: si la impresora corre la cara de atrás 1 o 2 mm, no aparecen bordes blancos. Imprimí primero una hoja de prueba y mirala a contraluz.
- Los recursos (logo, medallón de la paloma y la tipografía Lilita One) están en `assets/` (copiados del manual comercial).
- Para unir páginas usa PDFKit (`swift`, macOS) o, si no está, `pypdf` (`pip install pypdf`).

**En total: 13 hojas A4 de frente (+ 11 de dorsos) = 12 hojas a doble faz.** Las copias salen según el número entre paréntesis del catálogo, por ejemplo `(3)`; la marca `✦` (o `✦1`) después de las copias indica cuántas llevan la marca de kit.

**Para imprimir:** tamaño real o escala 100% (nunca "ajustar a la página"). Cortá siguiendo las marcas finas del margen.
Las cartas están pegadas entre sí, así que cada línea de corte sirve para dos cartas. Si querés que se sientan como cartas,
metelas en folios protectores con una carta común atrás.

**Requisitos:** Python 3.9+ y Google Chrome, Microsoft Edge o Brave instalados (se usan en modo headless para generar el PDF).
No hay paquetes de Python que instalar. Si no tenés navegador, `--solo-html` genera los HTML: abrilos e imprimí a PDF
(A4, márgenes: ninguno, escala 100%).

Si cambiás el reglamento, volvé a correr el script. Lee las tablas del `.md`: mientras se mantenga el formato
`| **Nombre** (copias) | Ícono | Etiqueta | Regla | Frase |`, las cartas nuevas aparecen solas. El rótulo de cada hoja dice la revisión que lee del GDD.
Las planchas de la revisión 1.6 (Conquistas 100 × 150 con modificador de meta) están en `../historico/rev-1.6/imprimibles/`.


## Archivo para imprenta (pliegos SRA3 o A3, doble faz)

```bash
python3 generar_imprenta.py            # → imprenta/
```

- `imprenta/Migajeros_imprenta_SRA3.pdf`: 6 pliegos de 450 × 320 mm = 12 páginas (impar = frente, par = dorso). **Es el recomendado.**
- `imprenta/Migajeros_imprenta_A3.pdf`: lo mismo en 7 pliegos A3 (297 × 420 mm), por si la imprenta no trabaja SRA3.
- `imprenta/especificaciones_imprenta.pdf`: hoja para la imprenta (papel, volteo, demasía, cortes, contenido de cada pliego).
- Todo el juego: 72 cartas, 8 Conquistas, 6 tarjetas de referencia (A al frente, B al dorso), 2 mapas y 72 fichas de Migajas en bloques de 12 (21 × 22 mm; guillotina, o sacabocado de 20 mm si las querés redondas).
- Cada pieza lleva 3 mm de demasía y hay calles de 6 mm entre piezas, así que todos los cortes son rectas de lado a lado. Las marcas de corte van en el margen.
- Los dorsos están espejados para **volteo lateral** (el pliego se da vuelta como la hoja de un libro). Si la máquina voltea por la cabeza, hay que rearmar el pliego 5.
- El PDF sale en RGB con las fuentes incrustadas. Chrome no exporta CMYK ni PDF/X: se le pide a la imprenta que convierta en su RIP y una prueba de color.
