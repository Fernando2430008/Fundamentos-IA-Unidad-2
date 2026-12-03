# Graph Explorer

Aplicación **nativa de escritorio**, escrita en Python con Qt (PySide6), para visualizar y explicar caminos mínimos. La interfaz y los reportes están en español. No requiere navegador ni servidor.

## Iniciar en Windows

Haz doble clic en **`iniciar.bat`**. La primera ejecución prepara el entorno e instala las dependencias si hace falta. Requiere Python 3.11 o posterior y conexión a Internet solamente para esa instalación. Después funciona localmente.

También puedes instalar y ejecutar desde PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe main.py
```

Con `uv`:

```powershell
uv venv
uv pip install --python .venv\Scripts\python.exe -r requirements.txt
.venv\Scripts\python.exe main.py
```

En macOS/Linux, crea un entorno con `python3 -m venv .venv`, instala `requirements.txt` y ejecuta `python main.py` desde el entorno activado.

## Visualizar un recorrido

1. Elige **Bellman-Ford**, **Dijkstra**, **Floyd-Warshall** o **A\***.
2. Selecciona el nodo de inicio y el nodo de fin. Pueden ser el mismo nodo.
3. Pulsa **Calcular recorrido**.
4. Avanza, retrocede, reproduce, cambia la velocidad o salta con la barra de progreso. El estado de cada paso se conserva.
5. Consulta **Historial** para saltar a una decisión, **Distancias** para ver los vectores, o **Matrices** para seguir Floyd-Warshall.

El grafo resalta el nodo y la arista evaluados, los costos actualizados y el recorrido final. La rueda permite acercar/alejar; arrastrar el fondo desplaza el lienzo.

Al seleccionar **Bellman-Ford** se muestran automáticamente los pesos originales, incluidos los negativos. Al seleccionar otro algoritmo se muestran sus valores absolutos. El botón **Usar valores absolutos / Volver a pesos originales** permite alternar sin modificar el grafo guardado; cambiar inicio o fin conserva el modo elegido. Los pesos negativos se resaltan en rojo y con un signo menos más visible.

**Dijkstra y A\*** no admiten pesos negativos: la interfaz lo avisa y bloquea el cálculo si se eligen pesos originales negativos. Bellman-Ford y Floyd-Warshall admiten negativos y detectan ciclos negativos. Por ejemplo, con inicio **6** y fin **9**, Bellman-Ford encuentra costo **−7** con pesos originales y **7** con valores absolutos.

El botón superior del menú izquierdo lo colapsa a una barra de iconos; también puedes usar **Ctrl+B**. Las secciones y pestañas tienen transiciones breves que se pueden interrumpir. **Ver → Reducir animaciones** las desactiva; la preferencia se conserva. El zoom manual se mantiene al cambiar de sección o colapsar el menú.

## Grafo de referencia y pesos

El grafo inicial reproduce los **30 nodos**, sus ubicaciones, las flechas, los pesos y las **64 aristas dirigidas** de la imagen suministrada. Los nodos son círculos simples, tanto en el lienzo como en Excel y PDF. Se conservan las curvas entre 12 y 16. El arco inferior entre 12 y 16 tiene flechas en ambos extremos y se representa con dos aristas, una por sentido, de peso 3. El arco superior 12 → 16 tiene peso 16. El arco de peso 10 va de 6 a 7.

- **Bellman-Ford** utiliza los pesos originales, incluidos los ocho negativos y la arista **666 → 13 de peso −777**. Recorre las aristas en el orden del modelo, detiene las pasadas cuando no hay mejoras y registra la verificación final de ciclos negativos.
- **Dijkstra, Floyd-Warshall y A\*** usan valores absolutos de manera predeterminada. El modo puede elegirse explícitamente: Floyd-Warshall admite pesos originales negativos; Dijkstra y A\* los rechazan. El editor y los archivos JSON conservan los valores originales. El reporte registra el modo utilizado y ambos pesos.
- **Floyd-Warshall** calcula todos los pares, aunque inicio y fin determinan la ruta que se presenta. La diagonal de D es **0**. R contiene el **primer salto** hacia el destino; un guion representa un recorrido inexistente. Se registra D y R al inicio y después de cada nodo intermedio, con todas las celdas que mejoraron.
- **A\*** usa `h(n) = distancia_euclidiana(n, fin) × escala`, con `escala = min(peso / longitud)` para las aristas de longitud positiva. La heurística es consistente por la desigualdad triangular. Si existe una arista de costo cero con longitud positiva, la escala es cero. Las posiciones editadas vuelven a calcular la escala.
- Dijkstra y A\* terminan al seleccionar el destino. Los costos de otros nodos todavía en la frontera son **tentativos**, tal como se indica en la interfaz y el reporte.
- Un destino inalcanzable se muestra como **∞**. Bellman-Ford marca con **−∞** los nodos alcanzables desde un ciclo negativo accesible desde el inicio; solo invalida la ruta elegida si ese ciclo afecta al destino. Floyd-Warshall en modo original marca los pares afectados por ciclos negativos con **−∞** y elimina sus recorridos de la matriz R.

Con inicio **29** y fin **70**, Bellman-Ford con pesos originales encuentra costo **−734** y la ruta `29 → 7 → 14 → 4 → 18 → 666 → 13 → 16 → 17 → 70`. Con valores absolutos, los cuatro algoritmos encuentran costo **41** y la ruta `29 → 7 → 14 → 4 → 18 → 12 → 16 → 17 → 70`.

## Editar y guardar

- Selecciona un nodo, modifica nombre o coordenadas y pulsa **Aplicar al nodo**. Arrástralo para moverlo directamente.
- Haz doble clic sobre un espacio vacío o pulsa **+ Nodo** para crear un nodo.
- Pulsa **+ Arista** y elige origen, destino y peso. Selecciona una arista para cambiar sus extremos, peso o curvatura.
- Puedes usar pesos decimales, aristas paralelas y bucles. Para un grafo no dirigido, agrega la arista inversa.
- Eliminar un nodo también elimina las aristas que lo conectan. La aplicación consulta los cambios pendientes al abrir, restaurar o cerrar.
- **Guardar grafo** y **Abrir grafo** usan JSON, incluidos pesos originales, posiciones, direcciones y curvaturas. Atajos: `Ctrl+S` y `Ctrl+O`.

Las modificaciones y los cambios de algoritmo/inicio/fin invalidan el historial anterior. El modo didáctico admite hasta **100 nodos y 2000 aristas**, para limitar el tamaño de las trazas y las exportaciones.

Los campos numéricos conservan pesos decimales pequeños y aceptan notación científica, por ejemplo `2e-12`. Seleccionar un nodo sin moverlo conserva el resultado actual. El autoajuste incluye bucles y curvas completas.

## Exportar

En **Exportar**, selecciona uno o varios algoritmos, los formatos **Excel (.xlsx)** y/o **PDF**, y una carpeta. Se usa el grafo actual y los nodos elegidos en Visualizar. Cada exportación crea una carpeta nueva para conservar los reportes anteriores. La generación se ejecuta en segundo plano.

**Pesos de los reportes** permite elegir un modo para el lote. **Automáticos por algoritmo** usa originales en Bellman-Ford y valores absolutos en los demás; también puedes elegir originales o absolutos para todos. Si se incluyen Dijkstra o A\* con negativos originales, aparece un aviso antes de crear archivos. El modo del lote se elige de forma independiente al botón de Visualizar.

**Excel** incluye resultado, imagen del grafo, datos originales y efectivos, registro de decisiones y vectores por paso. Floyd-Warshall coloca D y R lado a lado, con fila/columna del intermedio en verde y mejoras en amarillo, como las referencias. A\* añade la tabla de heurística.

**PDF** incluye resultado y grafo, seguido del proceso completo. Para Bellman-Ford, Dijkstra y A\*, cada decisión muestra el grafo, comparación, respuesta, distancias y predecesores. Para Floyd-Warshall, se presentan las matrices por iteración y las actualizaciones. Se usa A4 horizontal para grafos de hasta 16 nodos y A3 horizontal para grafos mayores. Las matrices se dividen en bloques de hasta 12 o 20 destinos, respectivamente, para conservar la legibilidad. Los procesos largos pueden producir cientos de páginas.

Los reportes son registros de una ejecución. Para reflejar un grafo modificado hay que volver a exportar.

## Desarrollo y comprobaciones

```powershell
uv pip install --python .venv\Scripts\python.exe -r requirements-dev.txt
.venv\Scripts\python.exe -m pytest -q
```

Las pruebas contrastan los cuatro algoritmos con NetworkX, reproducen los resultados del PDF de Bellman-Ford y las matrices de las imágenes de Floyd-Warshall, y cubren pesos cero, ciclos negativos, nodos desconectados, aristas paralelas, persistencia JSON, edición, reproducción, cálculo en segundo plano y reapertura de Excel/PDF. NetworkX y pytest solo son dependencias de desarrollo; los algoritmos de la aplicación se implementan directamente en Python.

`scripts/verify_visuals.py` genera reportes del grafo completo en `output/examples/` y capturas para revisar en `tmp/qa/`. `--screens-only` actualiza únicamente las capturas.

## Organización

```text
main.py                     Punto de entrada
graph_explorer/model.py      Nodos, aristas, validación, JSON y grafo de referencia
graph_explorer/algorithms.py Algoritmos e historial de estados
graph_explorer/geometry.py   Geometría compartida
graph_explorer/canvas.py     Lienzo nativo Qt y edición por arrastre
graph_explorer/window.py     Secciones, controles y tareas en segundo plano
graph_explorer/widgets.py    Transiciones nativas, iconos y controles compartidos
graph_explorer/exporters.py  Reportes Excel y PDF
tests/                      Comprobaciones independientes y de interfaz
```

Documentación de las dependencias: [Qt Graphics View](https://doc.qt.io/qtforpython-6.10/PySide6/QtWidgets/QGraphicsItem.html), [estilos de openpyxl](https://openpyxl.readthedocs.io/en/latest/styles.html).
