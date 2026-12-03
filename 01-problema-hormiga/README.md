# 01 — Problema de la Hormiga (BFS, Dijkstra y A*)

Aplicación de escritorio (PySide6) y CLI en Python para resolver y visualizar el **problema de la hormiga** en una cuadrícula 2D con:

- **Celda inicial (`S`)**, **celda meta (`G`)** y **múltiples alimentos (`F`)** que pueden recolectarse en **cualquier orden**.
- **Paredes (`#`)** y **terrenos con costos variables**:
  - Llanura (`.`): costo `1`
  - Pasto (`,`): costo `2`
  - Arena (`:`): costo `3`
  - Lodo (`~`): costo `5`

## Algoritmos implementados desde cero

El espacio de estados se modela como `(fila, columna, máscara_alimentos)`, donde `máscara_alimentos` es una máscara de bits que registra qué alimentos ya fueron recolectados:

1. **BFS (`ant_solver/algorithms.py`)**: Búsqueda en anchura con cola FIFO. Encuentra la ruta con menor número de pasos ignorando los pesos de terreno.
2. **Dijkstra (`ant_solver/algorithms.py`)**: Búsqueda de costo uniforme con cola de prioridad (`heapq`). Garantiza el menor costo total de terreno.
3. **A\* (`ant_solver/algorithms.py`)**: Búsqueda informada `f(s) = g(s) + h(s)` usando una **heurística admisible** que combina la cota `max(d(pos, f) + d(f, meta))` y el Árbol de Expansión Mínima (MST Manhattan) sobre `{pos} ∪ alimentos_restantes ∪ {meta}`, escalado por el costo mínimo transitable `c_min`.

## Ejecución

### Interfaz gráfica (PySide6)

Haz doble clic en **`iniciar.bat`** (detecta o crea `.venv` automáticamente) o ejecuta con el entorno virtual:

```powershell
..\.venv\Scripts\python.exe main.py
```

Incluye editor de mapa por clic/arrastre, selector de tamaño para mapas aleatorios, botón **Limpiar mapa**, **Exportar PNG**, atajos de teclado (`Espacio`, `Izq`/`Der`, `Ctrl+R`), escenarios predefinidos, tabla comparativa entre BFS/Dijkstra/A\* (con resaltado del algoritmo óptimo) y reproductor paso a paso de la exploración.

### Línea de comandos (CLI)

```powershell
python main.py --cli --preset terrenos_variables --algo all --steps
python main.py --cli --random --rows 8 --cols 10 --foods 3 --seed 42
```

## Pruebas

```powershell
python -m pytest -q
```
