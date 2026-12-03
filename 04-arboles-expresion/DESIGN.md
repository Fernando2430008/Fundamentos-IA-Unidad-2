---
name: "Árboles de expresiones"
description: "Sistema visual del laboratorio matemático nativo de Windows"
colors:
  ink: "#24374a"
  heading: "#203346"
  muted: "#586b7c"
  node-detail: "#3d5266"
  window: "#eef2f6"
  paper: "#ffffff"
  canvas: "#f8fafc"
  accent: "#2445a5"
  focus-curve: "#3155b5"
  primary: "#2c4ea7"
  primary-hover: "#203d8d"
  field-border: "#bbc8d5"
  field-selection: "#d4e2ff"
  button: "#f3f6f9"
  button-border: "#cbd5df"
  button-hover: "#e5edf7"
  button-hover-border: "#8fa6c4"
  button-pressed: "#d3def0"
  disabled-ink: "#7b8997"
  disabled-surface: "#f2f4f6"
  disabled-border: "#dde3ea"
  row-selection: "#e2eaff"
  row-selection-ink: "#203e88"
  table-grid: "#edf1f5"
  table-heading: "#f4f7fa"
  table-heading-ink: "#53687b"
  table-heading-border: "#d7e0ea"
  splitter: "#e3e9f0"
  status: "#e6ecf3"
  status-ink: "#475f75"
  error-ink: "#9b371c"
  error-surface: "#fff0e9"
  invalid-border: "#b64b2c"
  adjustment-ink: "#88520d"
  step-error: "#800000"
  operator-surface: "#e6edff"
  function-surface: "#fff1d8"
  function-ink: "#87510a"
  variable-surface: "#d9f1eb"
  variable-ink: "#146452"
  number-ink: "#314252"
  constant-surface: "#f0e8fa"
  constant-ink: "#694099"
  node-border: "#c2ccd6"
  tree-connector: "#a4b3c3"
  plot-grid: "#e7edf3"
  plot-axis: "#8393a5"
  plot-border: "#d7e0e9"
  plot-ink: "#526477"
  plot-empty: "#8b4b18"
  plot-marker: "#c2731b"
  scroll-track: "#f1f4f7"
  scroll-handle: "#aab9c8"
  library-border: "#dae2e9"
  navigation-surface: "#e3eaf2"
  elite-prediction: "#b45b18"
typography:
  title:
    fontFamily: "Segoe UI"
    fontSize: "24px"
    fontWeight: 650
  section:
    fontFamily: "Segoe UI"
    fontSize: "16px"
    fontWeight: 650
  body:
    fontFamily: "Segoe UI"
    fontSize: "13px"
  label:
    fontFamily: "Segoe UI"
    fontSize: "12px"
  result:
    fontFamily: "Segoe UI"
    fontSize: "22px"
    fontWeight: 650
  expression:
    fontFamily: "Cascadia Code, Consolas"
    fontSize: "19px"
  node:
    fontFamily: "Segoe UI"
    fontSize: "12pt"
    fontWeight: 600
  node-long:
    fontFamily: "Segoe UI"
    fontSize: "9pt"
    fontWeight: 600
rounded:
  control: "5px"
  scroll-handle: "3px"
spacing:
  table-cell-vertical: "4px"
  field-vertical: "6px"
  field-horizontal: "8px"
  form: "9px"
  section-gap: "10px"
  button-horizontal: "11px"
  panel-gap: "12px"
  outer-gap: "14px"
  panel-horizontal: "16px"
  outer-horizontal: "20px"
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.paper}"
    rounded: "{rounded.control}"
    padding: "7px 11px"
  button-primary-hover:
    backgroundColor: "{colors.primary-hover}"
  button-secondary:
    backgroundColor: "{colors.button}"
    textColor: "{colors.ink}"
    rounded: "{rounded.control}"
    padding: "7px 11px"
  button-secondary-hover:
    backgroundColor: "{colors.button-hover}"
  button-secondary-pressed:
    backgroundColor: "{colors.button-pressed}"
  button-disabled:
    backgroundColor: "{colors.disabled-surface}"
    textColor: "{colors.disabled-ink}"
  field:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    rounded: "{rounded.control}"
    padding: "6px 8px"
  expression-field:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    typography: "{typography.expression}"
    rounded: "{rounded.control}"
    padding: "10px"
  pane:
    backgroundColor: "{colors.paper}"
    padding: "14px 16px"
  tree-node-operator:
    backgroundColor: "{colors.operator-surface}"
    textColor: "{colors.accent}"
    typography: "{typography.node}"
    size: "56px"
  tree-node-active:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.paper}"
    size: "56px"
  step-row-selected:
    backgroundColor: "{colors.row-selection}"
    textColor: "{colors.row-selection-ink}"
    height: "32px"
  error-message:
    backgroundColor: "{colors.error-surface}"
    textColor: "{colors.error-ink}"
    rounded: "{rounded.control}"
    padding: "8px"
  operation-list:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
  operation-list-item:
    padding: "6px 3px"
  button-options-checked:
    backgroundColor: "{colors.row-selection}"
    textColor: "{colors.row-selection-ink}"
  section-toggle:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    padding: "10px 6px"
  section-toggle-open:
    backgroundColor: "{colors.table-heading}"
  options-panel:
    backgroundColor: "{colors.paper}"
    width: "300px"
  workspace-scroll:
    backgroundColor: "transparent"
  data-metric:
    textColor: "{colors.ink}"
    typography: "{typography.body}"
  data-point:
    backgroundColor: "{colors.variable-ink}"
  workspace-tab:
    backgroundColor: "{colors.navigation-surface}"
    textColor: "{colors.ink}"
    padding: "9px 15px"
  workspace-tab-selected:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.accent}"
  data-sidebar:
    backgroundColor: "{colors.paper}"
    width: "345px"
  evolution-prediction:
    backgroundColor: "{colors.elite-prediction}"
---

# Design System: Árboles de expresiones

## Overview

**Creative North Star: "El cuaderno de laboratorio"**

Una aplicación de escritorio nativa para Windows, construida con Qt Widgets y el estilo Fusion. Su material visual es un cuaderno de laboratorio: superficies claras, tinta azul y categorías suaves que permiten reconocer la estructura matemática sin competir con ella.

La interfaz separa exploración, comparación de datos y búsqueda evolutiva en espacios de trabajo. Dentro de cada tarea, los controles secundarios se revelan mediante Opciones, pestañas y secciones plegables; el árbol, los pasos y los datos conservan vínculos claros entre selección, cálculo y representación. La profundidad procede del contraste entre superficies y trazos, con convenciones del escritorio.

**Key Characteristics:**

- Superficies blancas sobre un fondo gris frío, sin sombras añadidas.
- Tipografía Segoe UI y entrada matemática monoespaciada.
- Azul tinta para acción, resultado, selección y foco; verde para puntos objetivo y naranja para predicciones evolutivas.
- Tres espacios de trabajo, Opciones ocultas al inicio y detalles plegables.
- Áreas desplazables que preservan los mínimos de los controles.
- Movimiento discreto y voluntario que enlaza cada paso con su nodo.

La fuente visual es `expression_lab/interface.py` (`STYLE` y `build_interface`), junto con `theme.py`, `collapsible.py`, `library_view.py`, `data_view.py`, `evolution_view.py`, `tree_view.py` y `plot_view.py`. `window.py` coordina acciones, menús y estados; `csv_data.py` define los resultados de comparación. El frontmatter es normativo. QSS expresa píxeles lógicos; QFont y Matplotlib conservan los puntos usados al dibujar. No hay escala tipográfica proporcional ni interlineado personalizado.

La paleta clara completa se aplica a QApplication y a la ventana, y el arranque solicita el esquema Light: los fondos y textos conservan el laboratorio claro también con Windows oscuro. Menús y listas desplegables usan papel y tinta; las selecciones mantienen texto azul oscuro sobre azul claro.

El sidecar `.impeccable/design.json` añade metadatos, rampas tonales derivadas para inspección y muestras documentales de los controles Qt. Las muestras no sustituyen la aplicación nativa. No se requieren composiciones ni assets bitmap.

## Colors

Papel frío, azul tinta y categorías semánticas discretas. Los valores normativos se conservan en el frontmatter; los nombres describen su uso.

### Primary

- **Azul de acción** (`primary`, `primary-hover`): «Resolver» y su estado de puntero.
- **Azul de inspección** (`accent`): resultado, operadores y nodo activo o visitado.
- **Azul de foco y curva** (`focus-curve`): foco de controles y curva matemática.
- **Selección azul clara** (`field-selection`, `row-selection`, `row-selection-ink`): texto seleccionado, filas y botón Opciones marcado.

### Secondary

- **Verde** (`variable-surface`, `variable-ink`): variables del árbol; la tinta verde también identifica los puntos objetivo importados o generados.
- **Ámbar de función** (`function-surface`, `function-ink`): nodos de funciones.
- **Violeta** (`constant-surface`, `constant-ink`): constantes.
- **Ámbar de lectura** (`adjustment-ink`, `plot-marker`): ajuste de raíz y punto correspondiente a los parámetros actuales.
- **Rojo de corrección** (`error-ink`, `error-surface`, `invalid-border`, `step-error`): entrada inválida, operación fuera del dominio y mensaje de comparación; `step-error` conserva `Qt.darkRed`.
- **Ámbar de intervalo vacío** (`plot-empty`): ausencia de valores reales.
- **Naranja de predicción** (`elite-prediction`): curva del individuo y puntos de predicción en la vista evolutiva, frente a las observaciones verdes.

### Neutral

- **Superficies** (`window`, `paper`, `canvas`): fondo de ventana, paneles y lienzo del árbol. QScrollArea es transparente.
- **Tintas** (`ink`, `heading`, `muted`, `node-detail`, `number-ink`): lectura, jerarquía, ayudas y detalle.
- **Controles** (`field-border`, familia `button`, familia `disabled`): límites y disponibilidad.
- **Datos y encabezados** (`table-grid`, `table-heading`, `table-heading-ink`, `table-heading-border`, `library-border`): tablas, listas y líneas de acordeón. El encabezado abierto o bajo el puntero reutiliza `table-heading`.
- **Estructura** (`splitter`, `status`, `status-ink`, `scroll-track`, `scroll-handle`, `node-border`, `tree-connector`): divisores, estado, desplazamiento y árbol.
- **Plano cartesiano** (`plot-grid`, `plot-axis`, `plot-border`, `plot-ink`): rejilla, ejes y etiquetas.
- **Pestaña en reposo** (`navigation-surface`): navegación de espacios de trabajo y pestañas internas; la selección recupera papel blanco, tinta azul y subrayado de foco.

**The Shared Ink Rule.** El azul identifica acción y estado; las categorías conservan sus fondos suaves hasta que un nodo queda activo.

## Typography

**Body Font:** Segoe UI. La aplicación establece 10 pt y QSS fija el texto común mediante `body`.

**Label/Mono Font:** Cascadia Code con Consolas para la expresión. Qt resuelve las fuentes instaladas; no se empaquetan fuentes.

La jerarquía reduce la prominencia del resultado para integrarlo junto a la expresión. Los encabezados distinguen áreas de trabajo y los textos de ayuda permanecen secundarios.

### Hierarchy

- **Title** (`title`): nombre de la aplicación.
- **Section** (`section`): Árbol y Gráfica.
- **Body** (`body`): controles, listas, tabla y métricas CSV.
- **Label** (`label`): notas de dominio, comparación, muestreo y estado.
- **Result** (`result`): resultado de 22 px o «Indefinido», en la fila bajo la expresión.
- **Expression** (`expression`): entrada matemática de una línea.
- **Función objetivo:** el editor de Evolución reutiliza Cascadia Code/Consolas con tamaño local de 15 px.
- **Node** (`node`, `node-long`): QPainter usa el rol largo para más de cuatro caracteres; desde nueve muestra seis y una elipsis. El tooltip conserva la expresión.
- **Plot labels:** 10 pt para ejes, 9 pt para marcas y leyenda CSV, 11 pt para el mensaje de intervalo vacío. La familia se hereda de Matplotlib.

Los encabezados plegables y las cabeceras de tabla usan peso 600; el nombre de aplicación y los títulos de sección conservan sus pesos del frontmatter.

## Layout

La ventana prefiere 1450 × 940, limitada por el área disponible de pantalla. El mínimo es 980 × 640. La revisión cubre escritorio de 1450 × 940, ventana compacta de 1100 × 780 y el mínimo de 980 × 640 para datos y evolución; estos son tamaños de comprobación, no puntos de quiebre.

Los márgenes exteriores son 20/16/20/12 y la separación exterior y entre columna y área principal es 14. Los paneles usan 16/14/16/14 y separación 12. La fila de expresión separa controles por 10. Los valores de márgenes describen izquierda/superior/derecha/inferior en píxeles lógicos.

Una barra de pestañas bajo el título elige Explorar, Datos y fórmulas o Evolución. Explorar es inicial: muestra Opciones; expresión, «Generar aleatoria» y «Resolver»; resultado; árbol y gráfica lado a lado; y el encabezado cerrado de «Resolución paso a paso». El selector Binario/N-ario y «Ajustar» permanecen junto al árbol. Datos conserva la entrada sin la fila de resultado; Evolución tiene su propio editor de fórmula sobre configuración y gráfica. La barra de menú nativa concentra Archivo, Ver y Ayuda.

Opciones pertenece a Explorar y muestra u oculta una columna de ancho 300 dentro de QScrollArea. Sus márgenes son 8 y su separación 3. Un acordeón exclusivo contiene Variables y dominio, Generación y biblioteca, Árbol y recorridos, Gráfica y Detalle del nodo. Abrir una sección cierra las demás y lleva su encabezado a la vista. El contenido de cada sección usa márgenes 8/10/8/12 y separación 10. Los formularios usan separación 9 y permiten crecer a los campos no fijos.

El árbol y la gráfica usan un QSplitter horizontal no colapsable, con proporción inicial 700/700 y divisor de 8. El área derecha los reúne con los pasos en una columna de separación 12, dentro de QScrollArea. El contenido respeta su tamaño mínimo y se desplaza verticalmente al abrir controles o mostrar avisos; ambas áreas de desplazamiento desactivan el horizontal. No se comprimen controles bajo sus mínimos.

El árbol conserva mínimo 240 × 200 y la gráfica 230 × 110. La tabla de pasos reserva mínimo 140 y filas de 32. La biblioteca limita su lista entre 110 y 220; la colección de fórmulas entre 75 y 150. La barra vertical mide 8, con tirador de mínimo 24 y radio `rounded.scroll-handle`, sin botones de incremento. Las herramientas de Matplotlib y la nota de muestreo viven en la sección Gráfica de Opciones.

Datos y fórmulas dispone de una columna de 345, con contenido desplazable y acciones de exportar y buscar ecuación en un pie fijo; la gráfica ocupa el resto. Evolución separa una columna de configuración de 320–410 y un área derecha expansible, con separación 12. Configuración se desplaza dentro de su pestaña; progreso, estado y acciones permanecen fuera de ese desplazamiento. El área derecha tiene desplazamiento vertical independiente para conservar gráfica, árbol desplegado y métricas al mínimo de ventana. La gráfica evolutiva reserva altura mínima 230 y el árbol altura fija 200; las tablas admiten desplazamiento horizontal para sus columnas.

## Elevation & Depth

La interfaz es plana, sin sombras añadidas. El fondo frío, el espacio y los trazos separan superficies; las listas y los encabezados plegables usan bordes finos. Las áreas de desplazamiento transparentes conservan el material de su contenedor.

En el árbol, las conexiones quedan detrás de los nodos. La selección cambia relleno y grosor; el foco añade un anillo discontinuo exterior.

**The Flat Laboratory Rule.** Las superficies se separan por tono, espacio y borde. No se añaden sombras decorativas.

## Shapes

Campos, botones y avisos comparten `rounded.control`; los paneles y encabezados plegables conservan contornos rectos. El tirador usa `rounded.scroll-handle`. Los nodos son círculos de diámetro lógico 56 y su anillo de foco mide 64.

Los controles generales usan borde de 1 y foco de 2, compensado por una unidad menos de padding. La expresión conserva su padding específico 10. Los encabezados de sección tienen línea inferior de 1 y foco de 1.

## Components

### Buttons and fields

«Resolver» es el único botón primario de la fila de entrada: azul, texto blanco, peso 600. «Generar aleatoria», Opciones y las acciones internas usan el secundario. Los botones tienen padding 7/11 y altura de contenido mínima 19. El foco usa borde 2 y padding 6/10; el primario conserva su color de borde específico. El secundario cambia al pasar el puntero y al pulsarlo, y usa la familia `disabled` cuando no está disponible. Opciones es marcable y usa los colores de selección al estar abierto.

QLineEdit, QDoubleSpinBox, QSpinBox y QComboBox comparten fondo blanco, borde, radio y selección de texto; padding 6/8 y altura mínima de contenido 21. El foco usa padding 5/7 y borde 2. La expresión aplica el rol monoespaciado y padding 10. Los valores de variables y límites muestran cuatro decimales, paso 0.5 y rango de −1 000 000 a 1 000 000. La edición numérica se confirma antes de recalcular.

El resultado se puede seleccionar con el ratón. Una expresión inválida recibe borde rojo y mensaje textual bajo su fila; conserva la última expresión válida. Editar comunica cambios pendientes y detiene la reproducción.

### Panels and collapsible options

Los paneles son QFrame blancos sin borde decorativo. CollapsibleSection usa QToolButton con texto, flecha derecha al cerrar y flecha abajo al abrir, foco fuerte, altura fija y ancho expansible. El encabezado usa padding 10/6, peso 600 y línea inferior; su estado abierto o bajo el puntero aclara el fondo. El cambio de contenido es inmediato, sin animación de altura.

La columna de Opciones está oculta al iniciar. Su acordeón exclusivo y el desplegable anidado «Sintaxis y ejemplo» evitan mostrar todos los detalles a la vez. La colección de fórmulas tiene su propia pestaña en Datos. Detalle del nodo se abre al inspeccionar un nodo; el texto se envuelve, admite selección y preserva una altura suficiente. El área principal y la columna mantienen desplazamiento propio.

### Operation library and generation

Generación y biblioteca contiene el QSpinBox de altura 1–15, valor inicial 6. La altura se mide en el árbol binario original, con hoja = 1, tanto para entradas escritas como generadas y aunque la vista sea n-aria.

La lista presenta 18 operaciones con casillas nativas, incluido «Módulo (resto)» para `%`. Usa borde de 1 y padding de elemento 6/3. Selección de fila y marcas tienen funciones distintas: seleccionar elige el detalle o la inserción; marcar define el conjunto del generador. «Todas» y «Ninguna» cambian marcas, y el contador informa la selección.

Espacio marca. Enter, doble clic o «Insertar en la expresión» inserta la plantilla con el texto seleccionado como argumento, o x si no hay selección, y devuelve el foco a la entrada. «Sintaxis y ejemplo» comienza cerrado; los tooltips también conservan esa información.

«Generar aleatoria» usa solo operaciones marcadas, respeta la altura y produce resultado finito en los valores actuales. Una selección vacía o combinación inviable muestra error y abre esta sección.

### Tree canvas

El lienzo nativo se arrastra y se acerca con la rueda. Las categorías conservan sus pares de color. El nodo activo usa relleno azul, texto blanco y contorno de 3; los visitados mantienen relleno de categoría y contorno azul de 1.5. El borde normal mide 1.5 y las conexiones 1.7.

La distribución jerárquica reserva 84 por unidad de anchura y 103 por nivel; la radial usa un radio por nivel mínimo de 110. Ambas representan el mismo árbol. Su elección, los recorridos y las métricas se encuentran en Árbol y recorridos.

Al recibir foco se enfoca la raíz si no hay nodo enfocado. Derecha/Abajo avanzan y Izquierda/Arriba retroceden en preorden; Inicio/Fin alcanzan extremos; Enter/Espacio inspeccionan. El anillo de foco azul es discontinuo, con grosor 1.5.

La rueda usa factor 1.15 y las acciones del menú 1.2. La escala resultante queda estrictamente entre 0.08 y 4. «Ajustar» preserva proporción y limita la ampliación a 1.25; redimensionar ajusta de nuevo. El zoom se ancla bajo el puntero.

### Resolution steps and motion

«Resolución paso a paso» empieza plegado. Al abrir muestra caption, Siguiente, Reproducir, Reiniciar y la tabla de lectura. Solo se selecciona una fila completa; la selección resalta su nodo y los anteriores quedan visitados. Las celdas usan padding 4/9; cabeceras, padding 7 y peso 600. La primera columna se ajusta al contenido y las demás se expanden.

Siguiente abre los pasos si es necesario. Reproducir inicia avance discreto cada 750 ms, con primer avance inmediato, y cambia a Pausar. Animar recorrido usa el mismo intervalo y cambia a Detener recorrido. No se reproduce al abrir la aplicación. Plegar pasos, ocultar Opciones, editar, reconstruir o recalcular detiene la reproducción. No hay interpolaciones ni movimiento ambiental.

### Cartesian plot

FigureCanvasQTAgg está integrado en Qt. Usa papel blanco, rejilla de 0.7, ejes de 0.9 y curva de 1.6, por encima de los datos CSV; el marcador de parámetros es ámbar con borde blanco. La barra de Matplotlib conserva restablecer, historial, desplazamiento y zoom con traducciones: vive en Gráfica de Opciones para Explorar y bajo la gráfica en Datos y Evolución. La nota de cursor y muestreo acompaña esa barra.

Gráfica contiene eje horizontal, Desde, Hasta, Paso Δx y Aplicar gráfica. El paso usa seis decimales, valor y avance 0.05 y rango 0.000001–2 000 000. Se incluye el extremo derecho y se limita a 20,001 muestras. Hasta 120 muestras se añaden puntos de tamaño 4 a la curva; las más densas usan línea. La nota comunica cantidad, Δx y política de dominio. Los cortes permanecen en saltos y polos detectados.

Los errores de intervalo o muestreo conservan la gráfica anterior, muestran explicación y abren Gráfica. Un intervalo sin valores reales presenta un mensaje centrado. El cursor actualiza coordenadas y valor.

### CSV data, metrics and formula collection

Datos y fórmulas ofrece Importar CSV; Quitar datos solo aparece tras importar. La indicación inicial explica primera columna x y segunda y. Después muestra nombre del archivo y cantidad de puntos. Las pestañas Métricas y Fórmulas separan comparación y colección; MSE, NMSE, RMSE y R² aparecen únicamente con un conjunto importado y permiten seleccionar sus valores.

La comparación usa f(x) − y. El selector NMSE inicia con «Energía (pizarrón)», Σ(error²) / Σ(y²), y permite «Varianza», MSE / varianza(y). La nota muestra la fórmula elegida; denominador cero indica «No definida» y R² sin variación indica «No definido». Las sesiones antiguas sin normalización guardada conservan varianza. Cuando una observación no tiene predicción real finita, las métricas muestran guiones y un mensaje rojo explica el problema; no se omiten observaciones. La gráfica superpone las observaciones dentro del intervalo como puntos verdes sin borde, reutilizando `variable-ink`. Conserva todos los puntos: hasta 300 usa tamaño 20 y opacidad 0.9; hasta 3,000, tamaño 6 y opacidad 0.5; para más puntos, tamaño 2 y opacidad 0.25. La leyenda sin marco ocupa dos columnas arriba a la derecha, fuera del área de datos; sus símbolos son opacos.

La pestaña Fórmulas muestra directamente la lista con nombre y expresión; sus tooltips conservan parámetros y política de raíces. Enter o doble clic carga la fórmula. Agregar actual abre esta pestaña; Quitar elimina la seleccionada y Exportar fórmulas CSV guarda la colección. El pie fijo ofrece Exportar datos y predicciones CSV y Buscar ecuación con evolución. Archivo permite además importar, agregar fórmula y exportar datos con predicciones. Las métricas ausentes o indefinidas se explican mediante texto, sin presentar un valor inventado.

### Evolution workspace

Configuración, Población e Historial usan las mismas pestañas claras y selección azul de la navegación principal. La pestaña activa tiene fondo blanco y línea inferior de 2; las pestañas usan padding 9/15 y separación derecha 3. La configuración incluye datos, parámetros numéricos, métrica, normalización, dominio y operaciones marcables. El botón del pizarrón crea datos sintéticos y declara su procedencia en el estado.

«Función objetivo» ocupa el ancho completo sobre el cuerpo, fuera del desplazamiento de configuración: QLineEdit monoespaciado, Generar puntos primario y Copiar de Explorar. Debajo, Desde, Hasta y Paso Δx usan seis decimales y valores iniciales −10, 10 y 0.001; una nota comunica datos activos o cambios sin aplicar. Generar puntos o Enter crea observaciones finitas en todas las muestras, incluidos ambos extremos, hasta 100,000 puntos; acepta expresión, y = o f(x) =, solo x y altura hasta 15, independiente de las restricciones de la población. Usa la política de raíces seleccionada. Un error conserva los datos anteriores y reutiliza borde y aviso textual; generar datos válidos reinicia el historial y muestra solo puntos objetivo verdes hasta evaluar. La población se inicia aleatoriamente. Cambios pendientes de función, rango o paso impiden iniciar sobre sus datos anteriores. Copiar es explícito; navegar o sustituir datos conserva el borrador. El editor se bloquea durante la búsqueda; la sesión guarda texto, rango, paso, datos y firma aplicada.

El pie mantiene progreso, estado textual, Iniciar búsqueda, Pausar/Continuar, Detener y Usar élite y guardar fórmula. Iniciar búsqueda reutiliza el primario azul. Durante la búsqueda se bloquea la edición de configuración; se conserva la navegación y los controles para pausa o cancelación. Población e Historial son tablas de lectura con selección de fila, tooltips para contenidos completos y ayudas para inspeccionar al pausar o terminar.

La derecha muestra generación, identificador y expresión, con tooltip completo si se abrevia. Cada generación completa actualiza curva, métricas y predicciones en todas las x objetivo antes de continuar; verde identifica observaciones y naranja al individuo. Las predicciones no tienen borde y se dibujan sobre curva y observaciones: hasta 300 usan tamaño 12 y opacidad 0.9; hasta 3,000, tamaño 4 y opacidad 0.8; para más puntos, tamaño 1.4 y opacidad 0.7. La leyenda exterior muestra «Élite» o «Individuo» junto a «Puntos objetivo» para todas las fuentes, sin duplicar los puntos de predicción. La barra visible permite zoom, desplazamiento y restablecer. «Árbol del élite» empieza plegado y ofrece Ajustar árbol al abrir. Seleccionar una población o una generación pausada permite inspección; aplicar usa el élite de la última generación completa y lo guarda en Fórmulas.

### Domain policy and native navigation

Usar valor absoluto es el modo inicial: sqrt(u) se evalúa como sqrt(abs(u)). Las notas, operaciones ajustadas, contador, resultado y detalle lo explican. Dominio real estricto exige argumento no negativo; puede mostrar Indefinido y filas de error. La gráfica conserva únicamente los valores correspondientes a la política elegida y corta los polos detectados.

Archivo reúne sesiones, importación CSV, agregar fórmula y exportación; Ver reúne Opciones, pasos, biblioteca, Datos y fórmulas, Evolución y zoom; Ayuda abre la guía. Enter desde la entrada, Ctrl+Enter o F5 resuelve; Ctrl+O abre, Ctrl+S guarda, Ctrl+I importa, Ctrl+D agrega fórmula, Ctrl+, alterna Opciones, F6 alterna pasos, Ctrl+L abre biblioteca, Ctrl+J abre Datos y fórmulas, Ctrl+E abre Evolución y F1 abre ayuda. Los controles mantienen teclado y foco de Qt; los desplegables tienen nombre accesible y se activan con teclado. Los diálogos de archivo y mensajes son nativos. La barra de estado comunica acciones con texto breve.

## Do's and Don'ts

### Do:

- **Do** mantener expresión, resultado, árbol y gráfica como contenido inicial.
- **Do** revelar herramientas mediante Opciones y secciones plegables con foco visible.
- **Do** mostrar ajustes de raíces y errores mediante texto además de color.
- **Do** mantener accesibles los controles mediante desplazamiento al abrir secciones o mostrar avisos.
- **Do** mostrar métricas CSV solo con datos importados y explicar los estados no definidos.
- **Do** iniciar la reproducción únicamente por acción del usuario y detenerla al plegar los pasos.

### Don't:

- **Don't** volver a distribuir todos los controles secundarios de forma permanente alrededor de los lienzos.
- **Don't** ocultar una raíz ajustada ni confundir valor absoluto con dominio real estricto.
- **Don't** omitir observaciones inválidas para obtener métricas aparentes.
- **Don't** añadir sombras, degradados ni movimiento automático ajenos al sistema.
- **Don't** comprimir los controles bajo sus mínimos ni sustituir divisiones entre cero por épsilon.
