# Fundamentos de IA — Unidad 2: Búsqueda Ciega, Heurística y Algoritmos Evolutivos

Repositorio unificado con las cuatro prácticas de la Unidad 2, integrando aplicaciones de escritorio interactivas, interfaces CLI, implementaciones algorítmicas desde cero y suites completas de pruebas en `pytest`.

## Estructura del repositorio

```text
Fundamentos-IA-Unidad-2/
├── 01-problema-hormiga/        # Búsqueda ciega e informada en cuadrícula 2D (BFS, Dijkstra, A*)
├── 02-visualizador-grafos/     # Explorador de caminos mínimos (Bellman-Ford, Dijkstra, Floyd-Warshall, A*)
├── 03-laboratorio-evolutivo/   # AG Binario, AG Real (BLX-α / Aritmético + Gaussiana) y N-Reinas
├── 04-arboles-expresion/       # Árboles de expresiones y regresión simbólica evolutiva
├── .gitignore
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

## Inicio rápido en Windows (`iniciar.bat`)

Haz doble clic en **`iniciar.bat`** en la raíz de `Fundamentos-IA-Unidad-2/` para abrir el menú principal, o ejecuta el **`iniciar.bat`** dentro de cada práctica (`01-problema-hormiga/`, `02-visualizador-grafos/`, `03-laboratorio-evolutivo/`, `04-arboles-expresion/`). Los lanzadores detectan automáticamente el entorno `.venv` con `PySide6` o lo crean e instalan si hace falta.

## Instalación rápida (entorno unificado)

Requiere **Python 3.11 o superior**. Desde la raíz del repositorio (`Fundamentos-IA-Unidad-2/`):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

> Cada subproyecto conserva también sus propios `requirements.txt` / `requirements-dev.txt` por si se desea ejecutar de forma aislada.

---

## Prácticas

### 1. `01-problema-hormiga/` — Búsqueda en cuadrícula 2D con múltiples alimentos
Resuelve el problema de una hormiga que debe desplazarse desde una celda inicial `S`, recolectar todos los alimentos `F` en **cualquier orden** y llegar a la meta `G`, evitando obstáculos `#` y considerando costos por terreno (Llanura=1, Pasto=2, Arena=3, Lodo=5).

- **Algoritmos implementados desde cero**: `BFS`, `Dijkstra` y `A*` (con heurística admisible basada en cota vía alimento y Árbol de Expansión Mínima Manhattan).
- **Ejecución GUI (PySide6)**:
  ```powershell
  cd 01-problema-hormiga
  ..\.venv\Scripts\python.exe main.py
  ```
- **Ejecución CLI**:
  ```powershell
  cd 01-problema-hormiga
  ..\.venv\Scripts\python.exe main.py --cli --preset terrenos_variables --algo all --steps
  ```

### 2. `02-visualizador-grafos/` — Visualizador de caminos mínimos en grafos
Aplicación nativa en PySide6 para explorar y editar grafos dirigidos ponderados y analizar paso a paso los algoritmos **Bellman-Ford**, **Dijkstra**, **Floyd-Warshall** y **A\***, incluyendo pesos negativos, detección de ciclos negativos y exportación a Excel/PDF.

- **Ejecución**:
  ```powershell
  cd 02-visualizador-grafos
  ..\.venv\Scripts\python.exe main.py
  ```

### 3. `03-laboratorio-evolutivo/` — Algoritmos Genéticos (Binario, Real y N-Reinas)
Amplía el algoritmo genético binario original (`algoritmosgeneticos.py`) e incorpora codificación real, funciones de prueba clásicas, curvas de convergencia y diversidad poblacional, además de un módulo independiente para N-Reinas.

- **Representación binaria**: longitud por precisión, decodificación entera a real, ruleta/torneo, cruce en 1 punto, mutación bit a bit y elitismo.
- **Representación real**: cruce **BLX-α** y **aritmético**, **mutación gaussiana** y selección por torneo/ruleta.
- **Benchmarks**: `multimodal_base` (script original), `sphere`, `rastrigin` y `ackley`.
- **N-Reinas (`n_reinas_ga.py`)**: codificación por permutación, cruce **OX** / **PMX**, mutación por intercambio (*swap*), minimización de colisiones en diagonales y dibujo del tablero final.
- **Ejecución**:
  ```powershell
  cd 03-laboratorio-evolutivo
  ..\.venv\Scripts\python.exe main.py --mode compare --func rastrigin --dims 4
  ..\.venv\Scripts\python.exe main.py --mode single --func multimodal_base --repr binary
  ..\.venv\Scripts\python.exe n_reinas_ga.py --n 8 --crossover ox
  ..\.venv\Scripts\python.exe n_reinas_ga.py --n 12 --crossover pmx
  ```

### 4. `04-arboles-expresion/` — Árboles de expresiones y Programación Genética
Aplicación de escritorio en PySide6 + Matplotlib para analizar expresiones matemáticas, visualizar árboles binarios y n-arios, evaluar paso a paso en postorden, comparar contra datos CSV y descubrir ecuaciones mediante regresión simbólica evolutiva.

- **Ejecución**:
  ```powershell
  cd 04-arboles-expresion
  ..\.venv\Scripts\python.exe main.py
  ```

---

## Cómo ejecutar todas las pruebas (`pytest`)

Desde la raíz `Fundamentos-IA-Unidad-2/`, ejecuta cada suite en su carpeta correspondiente:

```powershell
# 01 - Problema de la hormiga
pushd 01-problema-hormiga; ..\.venv\Scripts\python.exe -m pytest -q; popd

# 02 - Visualizador de grafos
pushd 02-visualizador-grafos; ..\.venv\Scripts\python.exe -m pytest -q; popd

# 03 - Laboratorio evolutivo (AG continuo + N-Reinas)
pushd 03-laboratorio-evolutivo; ..\.venv\Scripts\python.exe -m pytest -q; popd

# 04 - Árboles de expresión
pushd 04-arboles-expresion; ..\.venv\Scripts\python.exe -m pytest -q; popd
```
