# Laboratorio de escritorio

Modo: Operate. Plataforma: Qt Widgets nativo en Windows. Construcción directa
confirmada por el usuario; elección de herramientas e interfaz delegada.

## Dirección

Mecanismo: una expresión se convierte en estructura navegable, evaluación y curva;
una población de expresiones evoluciona para aproximar observaciones CSV.
Material: cuaderno de laboratorio; superficies claras para uso educativo diurno,
trazos azul tinta y categorías semánticas discretas.

Candidatos considerados, por afinidad: libro de álgebra; calculadora científica;
cuaderno de laboratorio; pizarra de clase; depurador; atlas de funciones;
papel milimétrico. La asignación 3 corresponde al cuaderno de laboratorio.

Los referentes de catálogo se declinan por identificación y claridad: espécimen
tipográfico (se conserva sincronización de vistas), catálogo de personajes
(clasificación consistente), notación de danza (secuencia visible), catálogo
industrial (disciplina de espacio), metro nocturno (identificación de nodos),
panorama de mosaicos (jerarquía tipográfica). No se importa su decoración.

## Contrato de la primera ventana

- Título y navegación Explorar, Datos y fórmulas y Evolución; acciones en Archivo.
- Explorar: entrada de expresión, generación, resolución y resultado; árbol y
  gráfica lado a lado. Opciones ocultas y pasos plegados inicialmente.
- Tabla de pasos desplegable que vincula cada cálculo con el nodo de origen.
- Interacción distintiva: seleccionar o reproducir un paso resalta su nodo;
  modificar un parámetro actualiza resultado, pasos y curva.
- Movimiento: avance discreto de 750 ms, controlado por reproducir/pausar;
  ningún movimiento inicial automático.
- Arrastre y zoom nativos; dos distribuciones del mismo árbol, jerárquica y radial.
- Capturas requeridas: desktop.png (1450×940) y compact.png (1100×780).
- Biblioteca en Generación y biblioteca dentro de Opciones, con casillas para el
  generador, altura máxima y Sintaxis y ejemplo plegado; paso Δx en Gráfica.
  Conservar el sistema visual existente.
- Capturas adicionales de la ampliación: library-desktop.png y library-compact.png.
- Riesgo a comprobar: densidad y texto recortado en ventana compacta.

No se ejecuta detector web: no hay HTML, CSS web ni navegador.

## Simplificación y datos CSV

El usuario consideró saturada la interfaz y pidió menús colapsables y retirar
el selector de ejemplos. La pantalla inicial conserva expresión, generar,
resolver, resultado y los dos lienzos. Archivo concentra sesiones y exportación.
Opciones abre una columna de 300 con un acordeón exclusivo; los pasos son otra
sección, cerrada inicialmente. Sintaxis y ejemplo es un desplegable anidado.

Datos y fórmulas es un espacio propio: columna desplazable de 345 con importación,
pestañas Métricas y Fórmulas y pie fijo para exportar o abrir Evolución; gráfica a
la derecha. Conserva entrada y resolución sin repetir el resultado numérico.
MSE, NMSE, RMSE y R² aparecen con datos; NMSE declara energía como valor inicial
y permite varianza. Las observaciones verdes se superponen a la curva azul.

## Búsqueda evolutiva

Evolución dedica su columna izquierda a Configuración, Población e Historial.
Los controles extensos se desplazan y el pie con progreso, estado, inicio,
pausa/continuación, parada y aplicación del élite permanece accesible. La derecha
muestra fórmula y generación, gráfica, métricas y Árbol del élite plegado.
El desplazamiento derecho conserva el árbol completo y sus métricas a 980 × 640.

Cada generación completa se dibuja antes de continuar: observaciones verdes y
predicciones naranjas en cada x objetivo, además de la curva del individuo.
La generación 0 es la población inicial; Población muestra error, fórmula,
origen y padres; Historial permite revisar élites al pausar o terminar. Usar élite
y guardar fórmula aplica el mejor de la última generación completa.

La prueba del pizarrón se identifica como sintética y crea 20,001 puntos de
6.87 + 11*cos(7.23*x^3), de −10 a 10 con Δx = 0.001. No incluye una solución
oculta. Función objetivo ocupa el ancho superior, fuera del desplazamiento;
Generar puntos o Enter crea observaciones con Desde, Hasta y Paso Δx, inicialmente
−10, 10 y 0.001. Copiar de Explorar es explícito. La función aporta datos objetivo;
la población se inicia aleatoriamente. Generar datos válidos reinicia historial y
muestra solo puntos verdes hasta la primera evaluación; un error conserva los datos.
La nota exige aplicar cambios de función, rango o paso antes de iniciar sobre
sus puntos anteriores. El borrador persiste al navegar o cambiar datos; la sesión
conserva también rango, paso, datos y firma aplicada. La leyenda usa Puntos objetivo.

Referencia visual actual:
desktop.png, compact.png, options-library.png, options-graph.png,
steps-compact.png, height-error-compact.png, csv-desktop.png, csv-compact.png y
formulas-compact.png; evolution-empty.png, evolution-desktop.png,
evolution-population.png, evolution-history.png, evolution-operations.png,
evolution-tree.png, data-minimum.png, evolution-minimum.png,
evolution-minimum-tree.png y evolution-minimum-tree-bottom.png,
todas en .impeccable/review/.

La reparación de legibilidad fija la paleta clara, conserva todos los puntos sin borde y reduce su tinta según densidad; la leyenda queda fuera de los datos y Evolución ofrece zoom, desplazamiento y restablecer.
Evidencia final a DPR 1.25: text-points-user-125.png, text-points-compact-125.png, text-points-zoom-125.png y text-points-tree-125.png, en .impeccable/review/.
Evidencia vigente del editor a DPR 1.25: evolution-target-points.png, evolution-target-compact.png, evolution-target-error.png, evolution-target-result.png y evolution-target-population.png, en .impeccable/review/.
