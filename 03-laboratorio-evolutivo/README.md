# 03 — Laboratorio Evolutivo (AG Binario, Real y N-Reinas)

Laboratorio de algoritmos genéticos construido tomando como base el script original `algoritmosgeneticos.py` y ampliado con codificación real, funciones de prueba clásicas, curvas de convergencia/diversidad y un módulo independiente para el problema de las N-Reinas.

## Contenido

- `benchmarks.py`: Funciones objetivo clásicas:
  - `multimodal_base`: función multimodal 1D del script base `algoritmosgeneticos.py` en `[0, 1]`.
  - `sphere`: función convexa unimodal `f(x) = Σ x_i²`.
  - `rastrigin`: función multimodal no convexa.
  - `ackley`: función con múltiples óptimos locales.
- `ga_continuo.py`:
  - **Representación binaria**: longitud calculada por precisión `l = ceil(log2(1 + (xmax - xmin) / prec))`, decodificación entera a real, selección por ruleta o torneo, cruce en 1 punto, mutación bit a bit y elitismo.
  - **Representación real**: cruce **BLX-α** y **aritmético**, **mutación gaussiana**, selección por torneo o ruleta y elitismo.
  - Métricas por generación: mejor fitness, fitness promedio, desviación estándar, diversidad fenotípica (distancia media al centroide) y diversidad genotípica (Hamming normalizado para binario).
- `n_reinas_ga.py`: Módulo independiente para resolver **N-Reinas** (`N = 8, 12, ...`) mediante permutaciones, cruce **OX** / **PMX**, mutación por **intercambio (swap)**, minimización de colisiones en diagonales y dibujo del tablero final.

## Ejecución

Haz doble clic en **`iniciar.bat`** para abrir el menú interactivo o ejecuta desde consola:

```powershell
# Comparar AG Binario vs AG Real (BLX-alpha y Aritmético) en Rastrigin y exportar resumen CSV
python main.py --mode compare --func rastrigin --dims 4 --export-csv resumen.csv

# Ejecutar solo la función multimodal base en representación binaria
python main.py --mode single --func multimodal_base --repr binary

# Resolver N-Reinas directamente desde el módulo independiente
python n_reinas_ga.py --n 8 --crossover ox
python n_reinas_ga.py --n 12 --crossover pmx
```

## Pruebas

```powershell
python -m pytest -q
```
