# Planchas imprimibles (cartas proxy)

Genera PDFs A4 listos para imprimir en casa, recortar y jugar, a partir del catálogo del reglamento
(`Migajeros_GDD_v1-2.md`, secciones 6.2, 7 y 8).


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

# Proyecto Migajeros (Estructura general)

| Carpeta / archivo | Qué es |
|---|---|
| `imprimibles/` | **Planchas A4 en PDF**: 72 cartas, 8 Conquistas, 6 tarjetas de referencia y fichas de Migajas (`python3 generar_planchas.py`) |
| `simulador-python/` | **Motor de simulación y datos** (Python 3.9+, sin dependencias) |
| `dashboard-angular/` | **Tablero de control y visualización** (Angular 22, Tailwind 4, Chart.js 4) |

## Requisitos (una sola vez)

| Herramienta | Versión | Cómo verificar | Dónde conseguirla |
|---|---|---|---|
| Python | 3.9 o más nuevo | `python3 --version` | Viene con macOS · https://www.python.org/downloads/ |
| Node.js | 22.22+, 24.15+ o 26+ (lo pide Angular 22) | `node -v` | https://nodejs.org (versión LTS) |
| Git | cualquiera | `git --version` | macOS lo instala con `xcode-select --install` |

## Paso a paso: motor de Python (simulador)

1. Abrí la Terminal y entrá a la carpeta del simulador:
   ```bash
   cd ~/simulador-python
   ```
2. Chequeá que el mazo y las reglas estén bien (tiene que decir "Todo OK"):
   ```bash
   python3 simular.py --validar
   ```
3. Corré una simulación rápida y abrí el reporte:
   ```bash
   python3 simular.py --partidas 50 --variantes v1_3_oficial --abrir
   ```
4. (Opcional) Mirá una partida narrada jugada a jugada:
   ```bash
   python3 simular.py --narrar --jugadores 4 --variantes v1_3_oficial
   ```
5. Para usarlo desde el tablero, dejá corriendo el servidor (no se cierra hasta Ctrl+C):
   ```bash
   python3 servidor.py
   ```
   Tiene que mostrar `Servidor de Migajeros en http://localhost:8765`.

No hay que instalar paquetes de Python.

## Paso a paso: tablero de Angular

1. En otra Terminal, entrá a la carpeta del tablero:
   ```bash
   cd ~/dashboard-angular
   ```
2. Instalá las dependencias (solo la primera vez, o después de clonar el repo):
   ```bash
   npm install
   ```
3. Levantá todo con un solo comando (arranca también el servidor de Python y abre el navegador):
   ```bash
   npm start
   ```
   Si ya tenés `python3 servidor.py` corriendo en otra terminal, usá `npm run web` en su lugar.
4. Entrá a http://localhost:4200. En la barra lateral, abajo, tiene que decir **Motor Python conectado** en verde.
5. Para cortar, apretá Ctrl+C en la terminal.

Problemas comunes:
- **"Motor Python desconectado"**: el servidor no está corriendo. Hacé el paso 5 de Python.
- **`Address already in use`**: ya hay un servidor abierto en ese puerto. Cerralo, o usá el que ya está.
- **Error de versión de Node al hacer `npm install`**: actualizá Node a una versión LTS.

## Compartir una configuración

En el tablero, **💾 Configuraciones → Exportar a archivo .json** genera un archivo con todas las reglas, variantes, bots, cartas
y Conquistas. En otra compu, con el programa corriendo: **Configuraciones → Importar archivo** (podés aplicarlo ya o guardarlo como set).
Los sets con nombre se guardan en `simulador-python/sets/` y viajan con el repo de GitHub.


## Cómo se conectan

```
Angular (localhost:4200) ──/api──▶ servidor.py (localhost:8765) ──▶ motor de simulación
        ▲                                   │
        └──────── resumen.json ◀────────────┘   config/variantes.json ◀── lo que editás en el tablero
```

Todo lo que cambiás en el tablero se guarda en `simulador-python/config/variantes.json`
(con una copia del estado anterior en `variantes.backup.json`), así que también sirve para la línea de comandos.