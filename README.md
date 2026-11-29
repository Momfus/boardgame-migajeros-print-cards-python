# Planchas imprimibles (cartas proxy)

Genera PDFs A4 listos para imprimir en casa, recortar y jugar, a partir del catálogo del reglamento
(`../Migajeros_GDD_v1-2.md`, secciones 6.2, 7 y 8).

```bash
cd ~/Downloads/Migajeros/Proyecto-claude/imprimibles
python3 generar_planchas.py
```

- `salida/cartas_comunes_A4.pdf`: 72 cartas de 63 × 88 mm, 9 por hoja (3 × 3), 8 hojas.
- `salida/conquistas_A4.pdf`: 8 Conquistas de 100 × 150 mm, 2 por hoja A4 apaisada, 4 hojas.
- `salida/referencia_y_migajas_A4.pdf`: 6 tarjetas de referencia de 63 × 88 mm (1 por jugador; la tabla por escala sale de la sección 3 del GDD) y 72 fichas de Migajas de 20 mm (60 de 1 y 12 de 5, que suman 120), 2 hojas.

**En total: 14 hojas A4.**
- Las copias salen multiplicadas según el número entre paréntesis del catálogo, por ejemplo `(3)`.

**Para imprimir:** tamaño real o escala 100% (nunca "ajustar a la página"). Cortá siguiendo las marcas finas del margen.
Las cartas están pegadas entre sí, así que cada línea de corte sirve para dos cartas. Si querés que se sientan como cartas,
metelas en folios protectores con una carta común atrás.

**Requisitos:** Python 3.9+ y Google Chrome, Microsoft Edge o Brave instalados (se usan en modo headless para generar el PDF).
No hay paquetes de Python que instalar. Si no tenés navegador, `--solo-html` genera los HTML: abrilos e imprimí a PDF
(A4, márgenes: ninguno, escala 100%).

Si cambiás el reglamento, volvé a correr el script. Lee las tablas del `.md`: mientras se mantenga el formato
`| **Nombre** (copias) | Ícono | Etiqueta | Regla | Frase |`, las cartas nuevas aparecen solas.
