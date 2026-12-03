# Árboles de expresiones

Aplicación de escritorio en Python para construir y explorar árboles matemáticos,
resolver operaciones paso a paso y graficar funciones en el plano cartesiano.
La interfaz está hecha con **Qt Widgets (PySide6)** y la gráfica con **Matplotlib**.
Se ejecuta localmente, sin navegador ni servidor.
La paleta clara se aplica también a menús, fondos y selecciones cuando Windows
usa el tema oscuro, para mantener legibles las etiquetas y los campos.

## Iniciar en Windows

**Abre `iniciar.bat` con doble clic.** El entorno y las dependencias ya están
instalados en `.venv` dentro de esta carpeta.

En otro equipo: instala Python 3.11 o superior y ejecuta primero `instalar.bat`
(necesita conexión para descargar dependencias). Después abre `iniciar.bat`.

Desde PowerShell, situado en esta carpeta:

```powershell
.\.venv\Scripts\python.exe main.py
```

Instalación manual:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

## Uso

1. Escribe una expresión y pulsa **Enter** o **Resolver**, o usa **Generar aleatoria**.
2. La ventana principal muestra el resultado, el árbol y la gráfica. El tipo
   **Binario / N-ario** se elige junto al árbol. La rueda acerca y el arrastre
   desplaza el árbol; **Ajustar** lo encuadra completo.
3. Pulsa **Opciones** para abrir sus secciones colapsables. Solo una sección
   principal permanece abierta a la vez; el panel completo se puede ocultar.
4. En **Variables y dominio** modifica parámetros o el tratamiento de raíces.
   En **Árbol y recorridos** cambia distribución y recorrido.
5. En **Gráfica** modifica eje, intervalo o **Paso Δx** y pulsa **Aplicar gráfica**.
   Esta sección también contiene las herramientas de zoom y desplazamiento.
6. Abre **Resolución paso a paso** debajo de los lienzos para ver la tabla,
   avanzar o reproducir el cálculo. Se evalúa en postorden. Al cerrar los pasos
   se pausa la animación. Haz clic en un nodo para abrir su detalle.
7. **Archivo** contiene sesiones, importación CSV y exportaciones. Los selectores
   de ejemplos estáticos y los textos repetidos se retiraron para dar más espacio
   a las visualizaciones.

Opciones y pasos comienzan cerrados. En ventanas pequeñas las áreas pueden
desplazarse sin comprimir ni superponer controles.

## Datos CSV y comparación con una función

Abre la pestaña **Datos y fórmulas** o **Archivo → Importar datos CSV** (Ctrl+I).
Las subpestañas **Métricas** y **Fórmulas** separan los controles; las acciones
para exportar predicciones y abrir la búsqueda permanecen visibles al pie.
La primera columna es la coordenada independiente y la segunda contiene el
valor observado `y`. El encabezado `x,y` es opcional:

```csv
x,y
0,1
1,3
2,5
```

También se admiten separadores punto y coma o tabulación, UTF-8 con o sin BOM y
UTF-16 con BOM. Usa punto decimal con CSV separado por comas; con punto y coma
se permite coma decimal. Las columnas adicionales se ignoran. Las filas vacías
se omiten; una fila con un valor ausente, no numérico o infinito rechaza la
importación e identifica la fila, conservando los datos anteriores.

Se admiten hasta **100,000 puntos** y archivos de **8 MB**. Para la gráfica,
las coordenadas independientes deben estar entre −1,000,000 y 1,000,000.
La importación ajusta el intervalo visible y, si hace falta, aumenta el paso
para respetar el límite de muestreo. Los puntos se dibujan junto a la curva.
La primera columna recorre la variable del eje horizontal elegido (`x` por
defecto); las demás variables de la fórmula mantienen sus valores asignados.

Las métricas comparan **todos los puntos**, aunque después reduzcas el intervalo
visible. Se actualizan al resolver otra fórmula o cambiar sus parámetros:

| Métrica | Definición aplicada |
|---|---|
| MSE | Promedio de `(f(x) - y)^2` |
| RMSE | Raíz cuadrada del MSE |
| NMSE (energía, predeterminado) | `Σ(f(x)-y)² / Σ(y²)`, como en el pizarrón |
| NMSE (varianza, opcional) | `MSE / varianza(y)`, con varianza poblacional (`ddof=0`) |
| R² | `1 - Σ(f(x)-y)² / Σ(y-media(y))²` |

El selector indica qué denominador se utiliza. Las sesiones anteriores, sin
este campo, conservan la normalización por varianza que utilizaban.

NMSE no está definida si su denominador es cero. R² no está definido cuando
`y` es constante. MSE y RMSE siguen disponibles. Si la función no tiene un valor real finito para alguno de los
puntos, se informa cuántos fallan y no se calculan métricas sobre una selección
silenciosa de observaciones. El modo de raíces elegido también se aplica aquí.

`datos_demo.csv` contiene datos artificiales próximos a `2*x+1` para probar
esta función. No son mediciones reales.

### Fórmulas y exportación CSV

Usa **Archivo → Agregar fórmula actual** (Ctrl+D), o abre **Fórmulas guardadas**
en la sección CSV y pulsa **Agregar actual**. Cada fórmula conserva el texto,
la variable independiente, los parámetros y el modo de raíces. Enter o doble
clic sobre una fórmula guardada la carga para visualizarla. Se admiten hasta
500 fórmulas; **Quitar** elimina la seleccionada.

- **Archivo → Exportar → Fórmulas como CSV** guarda una fila por fórmula, con
  nombre, expresión, variable, parámetros JSON, modo de raíces, altura y métricas
  MSE/NMSE/RMSE/R² y normalización NMSE frente al CSV activo. Cada fila indica su estado o el motivo por
  el que no puede calcularse. Sin datos importados, exporta las fórmulas con las
  columnas de métricas vacías. Si no hay ninguna fórmula guardada, agrega la actual.
- **Archivo → Exportar → Datos y predicciones como CSV** conserva cada `x,y` e
  incluye predicción, error `f(x)-y`, error al cuadrado, fórmula y modo de raíces.
  Los puntos fuera del dominio se conservan con resultados vacíos y su estado.

Los archivos se escriben con UTF-8 BOM y comillas CSV estándar para conservar
correctamente expresiones y parámetros. Las sesiones JSON también guardan los
datos y las fórmulas de la colección.

## Buscar una ecuación con algoritmos evolutivos

La pestaña **Evolución** implementa regresión simbólica por programación genética.
Cada individuo es un árbol de expresión con la variable `x` y constantes. No
necesitas conocer ni introducir la ecuación que produjo los puntos.

**Función objetivo** permite obtener los puntos sin un archivo CSV. Escribe una
expresión, `y = expresión` o `f(x) = expresión`, elige **Desde**, **Hasta** y
**Paso Δx**, y pulsa **Generar puntos** o Enter. Por ejemplo, `x^2+1` entre −2 y 2
con paso 1 crea `(-2,5), (-1,2), (0,1), (1,2), (2,5)`. Después pulsa **Iniciar
búsqueda**: la evolución recibe esos pares `x,y` y crea una población aleatoria.
La función introducida es una fuente de observaciones y no se inserta como
individuo de la población. Los puntos verdes son el objetivo; el élite naranja
se calcula al completar cada generación.

Se admiten hasta 100,000 puntos y se incluyen ambos extremos; el último tramo
puede ser más corto. El valor inicial es [−10,10] con paso 0.001. La función debe
usar solo `x` y producir un valor real finito en todos los puntos, aplicando el
modo de raíces seleccionado en **Validación**. Si falla un punto se informa el
motivo y se conservan los datos anteriores. La altura y las operaciones de la
población limitan los candidatos, no la función que genera las observaciones.
Esta última conserva los límites del parser y un máximo de 15 niveles.

**Copiar de Explorar** copia únicamente el texto para generar otros puntos.
Navegar o importar datos conserva el borrador. Si cambias una función ya aplicada
o su muestreo, debes pulsar Generar puntos otra vez antes de comenzar. Generar
un nuevo conjunto sustituye los datos activos y reinicia el historial. El editor
se bloquea durante la búsqueda. La sesión JSON conserva borrador, intervalo,
paso y datos activos; las sesiones antiguas no activan ningún individuo inicial.

1. Genera los puntos de una función o importa un CSV desde **Configuración**.
   También puedes cargar **Prueba del
   pizarrón**, que genera 20,001 puntos sintéticos de
   `6.87 + 11*cos(7.23*x^3)` entre −10 y 10 con paso 0.001. Esos mismos puntos
   están en `puntos_pizarron.csv`. Este botón no agrega la solución a la población
   y conserva cualquier fórmula que hayas escrito explícitamente.
2. Elige tamaño de población, generaciones, altura máxima, torneo y élites.
   Marca las operaciones permitidas de la biblioteca y selecciona MSE, NMSE o
   RMSE como error a minimizar. Las constantes iniciales están entre 0 y 12;
   la mutación puede cambiarlas y generar valores negativos.
3. **Iniciar búsqueda** crea la población y evalúa todos los puntos. La
   generación 0 es esa evaluación inicial. Cada ciclo selecciona padres por
   torneo, cruza subárboles, muta subárboles o constantes y vuelve a evaluar.
   Los mejores individuos pasan intactos como élites; los empates favorecen
   árboles más pequeños. Cruce y mutación son probabilidades independientes:
   un descendiente puede recibir ambos. Si una modificación excede los límites,
   se reintenta y finalmente se conserva el árbol anterior.
4. **Al terminar cada generación**, se dibuja automáticamente el élite en
   naranja, con sus predicciones en cada coordenada x de los datos objetivo, junto a las
   observaciones verdes. La línea usa una malla de aproximadamente 1,501 muestras;
   la evaluación y los puntos de predicción siempre usan todos los datos objetivo.
   El árbol del élite se puede desplegar debajo de la gráfica.
   Las nubes densas usan puntos pequeños sin borde y con transparencia; todos
   los puntos se conservan. La predicción se dibuja por encima de las observaciones.
   La leyenda se sitúa fuera del área de datos. Usa las herramientas de zoom,
   desplazamiento y restablecer vista debajo de la gráfica para estudiar detalles.
5. **Pausar** permite inspeccionar cualquier fila de **Población** o el élite
   de una generación en **Historial**. La población muestra ID, error, fórmula,
   origen y padres. El historial muestra errores y conteos reales de cruces y
   mutaciones. **Continuar** retoma el ciclo; **Detener** conserva la última
   generación completa. La interfaz sigue respondiendo durante el cálculo.
6. Al terminar o detener, **Usar élite y guardar fórmula** aplica el mejor
   individuo final y lo agrega a la colección exportable. **Exportar historial
   CSV** conserva los élites, métricas y contadores por generación.

Una semilla aleatoria fija reproduce la búsqueda con los mismos datos y ajustes.
Las fuentes de puntos (CSV, función o pizarrón) se evalúan de la misma manera.
Un candidato sin valor real finito en cualquier observación
recibe aptitud infinita; nunca se elimina esa observación ni se reemplaza un
divisor por una constante pequeña. NMSE con denominador cero requiere cambiar
la métrica. La altura (1–15), los 120 nodos y los 600 caracteres limitan el
crecimiento de los árboles.

Es una búsqueda heurística: una fórmula oscilatoria como la del pizarrón puede
necesitar más generaciones, otras operaciones o varias semillas, y no hay
garantía de recuperar su expresión exacta. Las métricas indican el ajuste
obtenido sobre los datos usados; no constituyen una validación fuera de ellos.
No se agregaron dependencias para el algoritmo. Referencias conceptuales:
[árboles de programación genética](https://deap.readthedocs.io/en/master/tutorials/advanced/gp.html)
y [selección y operadores genéticos](https://deap.readthedocs.io/en/master/api/tools.html).

## Biblioteca y generación aleatoria

Abre **Opciones → Generación y biblioteca** (o Ctrl+L). La lista
muestra las operaciones admitidas: suma, resta, multiplicación, división,
**módulo (%)**, potencia, raíz cuadrada, logaritmos, seno, coseno, tangente,
funciones trigonométricas inversas, exponencial y valor absoluto.

Selecciona una operación y despliega **Sintaxis y ejemplo** para consultar sus
condiciones. **Insertar en la expresión**, Enter o doble clic inserta una
plantilla en el cursor; utiliza el texto seleccionado como argumento. Puedes
editarla antes de construir el árbol.

Las casillas determinan las operaciones que utilizará **Generar aleatoria**.
**Todas** y **Ninguna** cambian la selección. Las operaciones desmarcadas siguen
siendo válidas para introducirlas manualmente.

El generador crea expresiones de distinta forma y tamaño, con números y la
variable `x`, respetando las operaciones marcadas y la altura máxima. Comprueba
que el resultado sea finito con los valores actuales y el modo de raíces activo.
Si `x` queda fuera del dominio de las únicas operaciones seleccionadas, puede
generar una expresión constante válida. Con altura 1 genera solamente una hoja
(variable o número). Las expresiones generadas son funciones u operaciones,
sin un signo `=`.

**Altura máxima** admite de 1 a 15 niveles y se aplica también al escribir una
expresión o cargar una sesión. Una hoja tiene altura 1; un operador con hojas,
altura 2. La medida siempre corresponde al árbol binario original, antes de
agrupar sumas y productos como n-ario. Si se supera el límite se informa la
altura real y se conserva la última vista válida.

El paso inicial es `0.05`. Se incluye el extremo derecho del intervalo; si no es
múltiplo exacto del paso, el último tramo es más corto. Pasos grandes muestran
los puntos de muestreo sobre la curva. Se rechazan pasos que produzcan más de
20,001 puntos y se solicita aumentarlos o reducir el intervalo. Las sesiones
guardan el paso, la altura máxima y las operaciones seleccionadas.

## Validaciones matemáticas

El selector **Raíces cuadradas** está en **Opciones → Variables y dominio**:

- **Usar valor absoluto** (predeterminado): `sqrt(u)` se calcula como
  `sqrt(abs(u))`. Por ejemplo, `sqrt(-9)` produce `3`. Los pasos indican
  `sqrt(abs(-9))` y marcan el resultado como **ajustado**. El resultado general
  indica cuántas raíces negativas se ajustaron. La gráfica y el inspector
  de nodos aplican la misma regla. Esta regla cambia la función para argumentos
  negativos; la estructura mostrada conserva la expresión introducida.
- **Dominio real estricto**: `sqrt(-9)` se informa como indefinido y la gráfica
  de `sqrt(x)` aparece solamente para valores de `x >= 0`.

La **división entre cero** muestra un error localizado en el paso correspondiente.
La gráfica interrumpe los segmentos que cruzan polos detectados, como en `1/x`.
Los logaritmos requieren argumentos positivos, `asin` y `acos` argumentos entre
−1 y 1, y se detectan resultados infinitos o fuera del dominio real.

Las expresiones se analizan con un **parser propio**; nunca se ejecuta el texto
como código Python. Hay límites de 600 caracteres, 120 nodos y 40 niveles de
anidación del parser para conservar una interacción ágil.

## Sintaxis admitida

| Elemento | Ejemplos |
|---|---|
| Suma, resta, producto, división | `2 + 3 * 4`, `(8-2)/3` |
| Módulo o resto | `7 % 3` da `1`; el divisor debe ser distinto de cero |
| Potencia | `x^2`, `x**2`, `2^3^2` |
| Signos y paréntesis | `-x`, `(-2)^2`, `(x+2)*(x-1)` |
| Producto implícito | `2x`, `2(x+1)`, `(x+1)(x-1)`, `2sin(x)` |
| Trigonometría, en radianes | `sin(x)` / `sen(x)`, `cos(x)`, `tan(x)` |
| Trigonometría inversa | `asin(x)`, `acos(x)`, `atan(x)` |
| Raíz y valor absoluto | `sqrt(x)` / `raiz(x)`, `abs(x)` |
| Logaritmos y exponencial | `ln(x)`, `log(x)` (natural), `log10(x)`, `exp(x)` |
| Constantes | `pi` / `π`, `e` |
| Variables | Una letra: `x`, `y`, `a`, `b`, `c`; `e` se reserva para la constante |
| Decimales y notación científica | `2.5`, `.75`, `1e-3` |

La potencia asocia a la derecha: `2^3^2 = 2^(3^2) = 512`.
El signo negativo tiene menor precedencia que la potencia: `-2^2 = -4`.
Escribe las funciones con paréntesis y los decimales con punto.

Se evalúan **expresiones**; no se resuelven ecuaciones con `=`. El gráfico es
de una variable a la vez, con valores fijos para las demás. La gráfica usa
el paso Δx seleccionado y una escala vertical basada en percentiles: algunos valores
extremos pueden quedar fuera de la vista inicial. Ajusta el intervalo o usa
los controles del gráfico para estudiar detalles. El muestreo numérico no
garantiza detectar todas las discontinuidades de cualquier expresión.

## Diferencias entre árboles

**Binario:** cada operador de dos argumentos conserva su asociación y su
precedencia. Las funciones y los signos unarios tienen un hijo. Ejemplo:
`x+2+3+4` forma una cadena de sumas binarias.

**N-ario:** fusiona únicamente las sumas y los productos consecutivos;
`x+2+3+4` tiene un nodo `+` con cuatro hijos. Conserva restas, divisiones y
potencias con sus operandos originales. El agrupamiento preserva el significado
algebraico; la precisión de cálculo es la de punto flotante.

**Jerárquico / radial** son distribuciones visuales del mismo árbol. No se usan
árboles de búsqueda, AVL o balanceos que cambien el significado matemático.

Recorridos: preorden, inorden, postorden y por niveles. En la generalización
n-aria de inorden, el padre se visita después del primer hijo. Cada nodo
aparece una vez; los recorridos pre/post muestran la estructura, no sustituyen
una expresión textual parentizada. Los niveles del árbol se cuentan desde 1.

## Teclado

| Atajo | Acción |
|---|---|
| Enter, Ctrl+Enter o F5 | Resolver |
| Ctrl+S / Ctrl+O | Guardar / abrir sesión |
| F1 | Guía integrada |
| F6 | Mostrar / ocultar resolución paso a paso |
| Ctrl+L / Ctrl+, | Biblioteca / panel de opciones |
| Ctrl+I / Ctrl+D | Importar puntos CSV / agregar fórmula actual |
| Ctrl+J / Ctrl+E | Datos y fórmulas / evolución |
| Tab / Mayús+Tab | Mover el foco entre controles |
| Flechas, con el árbol enfocado | Recorrer todos los nodos en preorden |
| Inicio / Fin, con el árbol enfocado | Primer / último nodo |

## Estructura del proyecto

```text
arboles-expresiones/
  main.py                    Entrada de la aplicación
  iniciar.bat                Lanzador de escritorio para Windows
  instalar.bat               Instalador de dependencias en .venv
  expression_lab/
    engine.py                Parser, árbol, recorridos, evaluación y muestreo
    operations.py            Biblioteca y generación aleatoria con altura acotada
    library_view.py          Lista nativa, selección e inserción de operaciones
    tree_view.py             Lienzo Qt interactivo y exportación del árbol
    plot_view.py             Plano cartesiano con Matplotlib integrado
    window.py                Interfaz, controles y sesiones
    interface.py             Composición de la vista y estilos nativos
    theme.py                 Paleta clara independiente del tema de Windows
    collapsible.py           Secciones desplegables accesibles
    csv_data.py              Datos, métricas y exportaciones CSV
    data_view.py             Panel de datos y colección de fórmulas
    evolution.py             Programación genética y exportación del historial
    evolution_worker.py      Cálculo en segundo plano, pausa y cancelación
    evolution_view.py        Población, historial y predicciones del élite en vivo
  puntos_pizarron.csv         Prueba sintética de 20,001 observaciones
  tests/                     Pruebas matemáticas y de interacción Qt
  scripts/verify_visuals.py   Capturas de la interfaz real para revisión
  requirements.txt           Dependencias de ejecución
  requirements-dev.txt       Dependencias para pruebas
```

## Pruebas

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe scripts\verify_visuals.py
.\.venv\Scripts\python.exe scripts\verify_plot_readability.py
.\.venv\Scripts\python.exe scripts\verify_evolution_formula.py
```

Las pruebas cubren precedencia, dominio, ajustes de raíces, árboles n-arios,
recorridos, polos, sesiones, controles, navegación por teclado y exportación.
También verifican mejora real del ajuste, conservación de élites, restricciones
de los árboles, reproducibilidad, predicciones en cada generación y pausa/cierre
sin dejar hilos activos.
Las capturas se guardan en `.impeccable/review/`.

Referencias técnicas: [Qt Graphics View](https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QGraphicsView.html)
y [Matplotlib integrado en Qt](https://matplotlib.org/stable/gallery/user_interfaces/embedding_in_qt_sgskip.html).
