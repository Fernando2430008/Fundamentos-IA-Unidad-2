# Árboles de expresiones

<!-- impeccable:product-schema 1 -->

## Platform

Escritorio nativo para Windows; Python, sin interfaz web.

## Stack

Elección delegada por el usuario: PySide6 (Qt Widgets), NumPy y Matplotlib.
Construcción directa de la interfaz funcional, confirmada por el usuario.

## Product Purpose

Introducir operaciones matemáticas, construir diferentes árboles de expresiones,
evaluarlos y visualizar la función en el plano cartesiano. Ajustar una ecuación a
observaciones CSV o generadas desde una función mediante regresión simbólica
evolutiva y revisar sus generaciones.

## Capabilities and Constraints

- Carpeta independiente; preservar los proyectos vecinos.
- Selector de árbol binario y n-ario, recorridos y resolución paso a paso.
- Gráfica de funciones y valores editables de las variables.
- Paso de muestreo Δx configurable, con un límite de 20,001 puntos por gráfica.
- Biblioteca de operaciones con sintaxis, ejemplos, inserción y selección para
  el generador; incluye módulo o resto con `%`.
- Altura máxima configurable (1–15 niveles, hoja = 1), medida en el árbol
  binario original y validada también para expresiones escritas manualmente.
- Generación aleatoria basada únicamente en las operaciones marcadas, con
  resultado finito en los valores actuales y dentro de la altura elegida.
- Interfaz y documentación en español.
- Por petición del usuario, vista principal despejada: expresión, generación,
  resultado, árbol y gráfica; sin selector de ejemplos estáticos.
- Opciones en un panel oculto inicialmente, con secciones colapsables. Pasos
  de evaluación cerrados inicialmente. Abrir, guardar y exportar están en Archivo.
- Tres espacios de trabajo: Explorar, Datos y fórmulas y Evolución. Datos y
  fórmulas tiene pestañas de Métricas y Fórmulas; Evolución separa Configuración,
  Población e Historial y conserva accesibles las acciones de búsqueda.
- Importación CSV: primera columna independiente, segunda y; superposición de
  observaciones y comparación con la función mediante MSE, NMSE, RMSE y R².
  Límite de 100,000 observaciones y archivos de 8 MB.
- NMSE usa energía de forma inicial: Σ(error²) / Σ(y²), como en el pizarrón.
  Puede elegirse normalización por varianza poblacional de y; las sesiones antiguas
  sin este ajuste conservan varianza. Se informa un denominador nulo y los puntos
  fuera del dominio no se excluyen silenciosamente de las métricas.
- Colección de fórmulas con parámetros y modo de raíces; exportación CSV de la
  colección con métricas o de observaciones con predicciones y errores.
- Regresión simbólica con población aleatoria, evaluación sobre todas las filas,
  selección por torneo, cruce de subárboles, mutación y conservación de élites.
  Población de 4–300, 1–1,000 generaciones y altura de 1–15; operaciones, semilla,
  probabilidades y métrica configurables. Las expresiones respetan 120 nodos y
  600 caracteres.
- Evolución permite escribir una Función objetivo o copiarla explícitamente de
  Explorar. Generar puntos o Enter crea observaciones x,y con Desde, Hasta y Paso
  Δx; valores iniciales −10, 10 y 0.001. Acepta expresión, y = o f(x) =, solo x y
  altura hasta 15, independiente de las operaciones y altura de la búsqueda.
  Incluye ambos extremos hasta 100,000 puntos y aplica la política de raíces
  seleccionada; cualquier muestra inválida conserva los datos anteriores.
  Los puntos son el objetivo de ajuste y la población inicial es aleatoria.
- Generar puntos válidos reinicia el historial y muestra las observaciones verdes
  hasta la primera evaluación. Cambios de función, intervalo o paso pendientes de
  aplicar impiden iniciar sobre sus puntos anteriores. La sesión conserva borrador,
  rango, paso, datos y firma aplicada; navegar o cambiar datos conserva el texto.
- Cada generación completa grafica su élite: curva y predicciones en cada x
  objetivo en naranja frente a las observaciones verdes. Población, origen, padres e
  historial permiten inspección; se puede pausar, continuar, detener, exportar
  historial y aplicar y guardar el élite de la última generación completa.
- La búsqueda usa un hilo separado y espera la actualización visual de cada
  generación. La prueba del pizarrón genera 20,001 observaciones sintéticas de
  6.87 + 11*cos(7.23*x^3), en [−10, 10] con Δx = 0.001; no introduce esa solución
  como individuo inicial oculto ni garantiza recuperarla.
- El usuario pidió usar valor absoluto en raíces negativas; es el modo inicial,
  con ajustes explícitos en pasos y gráfica, y opción de dominio real estricto.
- El usuario retiró la sustitución del divisor cero por épsilon; se informa como
  indefinido y se corta el gráfico en polos detectados.
- La interpretación de «árbol cartesiano» como plano cartesiano se comunicó al usuario.

## Users

Contexto inferido: uso educativo universitario para estudiar expresiones y árboles.

## Product Principles

- La estructura del árbol debe conservar el significado de la expresión.
- Cada cálculo debe poder relacionarse con su nodo.
- Los errores deben explicar cómo corregir la entrada.
- La expresión se analiza con un parser propio; nunca se ejecuta como código.
