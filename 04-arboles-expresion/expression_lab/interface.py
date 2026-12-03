"""Composición de escritorio con controles secundarios desplegables."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QComboBox, QSplitter, QFrame, QFormLayout, QDoubleSpinBox, QSpinBox,
    QTableWidget, QHeaderView, QAbstractItemView, QScrollArea, QLayout, QTabBar, QStackedWidget,
)

from .collapsible import CollapsibleSection
from .tree_view import TreeView
from .plot_view import PlotView
from .library_view import OperationLibrary
from .data_view import DataPanel
from .evolution_view import EvolutionPanel


STYLE = """
QWidget { font-family: 'Segoe UI'; font-size: 13px; color: #24374a; }
QMainWindow, QWidget#root { background: #eef2f6; }
QFrame#pane, QFrame#inputPanel, QWidget#settings, QWidget#paper { background: white; }
QLabel, QCheckBox { background: transparent; }
QLabel#title { font-size: 24px; font-weight: 650; color: #203346; }
QLabel#section { font-size: 16px; font-weight: 650; }
QLabel#muted { color: #586b7c; font-size: 12px; }
QLabel#result { font-size: 22px; font-weight: 650; color: #2445a5; }
QLabel#error { color: #9b371c; background: #fff0e9; padding: 8px; border-radius: 5px; }
QLabel#nodeInfo { color: #3d5266; }
QLineEdit, QDoubleSpinBox, QSpinBox, QComboBox { background: white; border: 1px solid #bbc8d5; border-radius: 5px; padding: 6px 8px; min-height: 21px; selection-background-color: #d4e2ff; selection-color: #203e88; }
QMenuBar { background: #e6ecf3; color: #24374a; }
QMenuBar::item:selected, QMenu::item:selected { background: #e2eaff; color: #203e88; }
QMenu { background: white; color: #24374a; border: 1px solid #cbd5df; }
QComboBox QAbstractItemView { background: white; color: #24374a; selection-background-color: #e2eaff; selection-color: #203e88; }
QLineEdit:focus, QDoubleSpinBox:focus, QSpinBox:focus, QComboBox:focus { border: 2px solid #3155b5; padding: 5px 7px; }
QLineEdit#expression { font-family: 'Cascadia Code', Consolas; font-size: 19px; padding: 10px; }
QLineEdit#evolutionExpression { font-family: 'Cascadia Code', Consolas; font-size: 15px; }
QLineEdit[invalid="true"] { border: 2px solid #b64b2c; }
QPushButton { background: #f3f6f9; border: 1px solid #cbd5df; border-radius: 5px; padding: 7px 11px; min-height: 19px; }
QPushButton:hover { background: #e5edf7; border-color: #8fa6c4; }
QPushButton:pressed { background: #d3def0; }
QPushButton:focus { border: 2px solid #3155b5; padding: 6px 10px; }
QPushButton:disabled { color: #7b8997; background: #f2f4f6; border-color: #dde3ea; }
QPushButton#primary { background: #2c4ea7; color: white; border-color: #2c4ea7; font-weight: 600; }
QPushButton#primary:hover { background: #203d8d; }
QPushButton:checked { background: #e2eaff; color: #203e88; }
QToolButton#sectionToggle { background: white; border: 0; border-bottom: 1px solid #dae2e9; padding: 10px 6px; font-weight: 600; text-align: left; }
QToolButton#sectionToggle:checked, QToolButton#sectionToggle:hover { background: #f4f7fa; }
QToolButton#sectionToggle:focus { border: 1px solid #3155b5; }
QTableWidget { background: white; border: 0; gridline-color: #edf1f5; selection-background-color: #e2eaff; selection-color: #203e88; }
QTableWidget::item { padding: 4px 9px; }
QHeaderView::section { background: #f4f7fa; color: #53687b; padding: 7px; border: 0; border-bottom: 1px solid #d7e0ea; font-weight: 600; }
QSplitter::handle { background: #e3e9f0; width: 8px; }
QScrollArea { border: 0; background: transparent; }
QScrollBar:vertical { width: 8px; background: #f1f4f7; }
QScrollBar::handle:vertical { background: #aab9c8; min-height: 24px; border-radius: 3px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QListWidget { background: white; border: 1px solid #dae2e9; selection-background-color: #e2eaff; selection-color: #203e88; }
QListWidget::item { padding: 6px 3px; }
QStatusBar { background: #e6ecf3; color: #475f75; font-size: 12px; }
QToolTip { background: #203346; color: white; padding: 6px; border: 0; }
QTabBar::tab { background: #e3eaf2; padding: 9px 15px; margin-right: 3px; border-bottom: 2px solid transparent; }
QTabBar::tab:selected { background: white; color: #2445a5; border-bottom: 2px solid #3155b5; }
QTabBar::tab:hover { background: #f4f7fa; }
QTabWidget::pane { border: 0; background: white; }
QProgressBar { border: 1px solid #bbc8d5; background: white; text-align: center; min-height: 20px; }
QProgressBar::chunk { background: #d4e2ff; }
"""


def text_label(text, name="", wrap=False):
    label = QLabel(text)
    if name: label.setObjectName(name)
    label.setWordWrap(wrap)
    return label


def button(text, callback, primary=False):
    widget = QPushButton(text)
    if primary: widget.setObjectName("primary")
    widget.clicked.connect(callback)
    return widget


def panel():
    widget = QFrame()
    widget.setObjectName("pane")
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(16, 14, 16, 14)
    layout.setSpacing(12)
    return widget, layout


def form():
    layout = QFormLayout()
    layout.setSpacing(9)
    layout.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
    return layout


def build_interface(w):
    root = QWidget()
    root.setObjectName("root")
    w.setCentralWidget(root)
    outer = QVBoxLayout(root)
    outer.setContentsMargins(20, 16, 20, 12)
    outer.setSpacing(14)
    heading = QHBoxLayout()
    heading.addWidget(text_label("Árboles de expresiones", "title"), 1)
    w.options_button = QPushButton("Opciones")
    w.options_button.setCheckable(True)
    w.options_button.toggled.connect(w.toggle_options)
    w.options_button.setAccessibleName("Mostrar u ocultar opciones")
    heading.addWidget(w.options_button)
    outer.addLayout(heading)
    w.navigation = QTabBar()
    w.navigation.setAccessibleName("Espacios de trabajo")
    for title in ("Explorar", "Datos y fórmulas", "Evolución"): w.navigation.addTab(title)
    outer.addWidget(w.navigation)

    input_panel, inputs = panel()
    input_panel.setObjectName("inputPanel")
    w.input_panel = input_panel
    entry = QHBoxLayout()
    entry.setSpacing(10)
    w.expression = QLineEdit()
    w.expression.setObjectName("expression")
    w.expression.setAccessibleName("Expresión matemática")
    w.expression.setPlaceholderText("Escribe una expresión matemática")
    w.expression.returnPressed.connect(w.build_expression)
    w.expression.textEdited.connect(w.mark_dirty)
    entry.addWidget(w.expression, 1)
    w.generate_button = button("Generar aleatoria", w.generate_random)
    entry.addWidget(w.generate_button)
    w.build_button = button("Resolver", w.build_expression, True)
    w.build_button.setToolTip("Enter o F5")
    entry.addWidget(w.build_button)
    inputs.addLayout(entry)
    summary = QHBoxLayout()
    summary.addWidget(text_label("Resultado", "muted"))
    w.result_label = text_label("—", "result")
    w.result_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    summary.addWidget(w.result_label)
    w.result_note = text_label("", "muted", True)
    summary.addSpacing(10)
    summary.addWidget(w.result_note, 1)
    w.result_summary = QWidget()
    w.result_summary.setLayout(summary)
    summary.setContentsMargins(0, 0, 0, 0)
    inputs.addWidget(w.result_summary)
    w.error = text_label("", "error", True)
    w.error.hide()
    inputs.addWidget(w.error)
    outer.addWidget(input_panel)

    explore = QWidget()
    body = QHBoxLayout(explore)
    body.setContentsMargins(0, 0, 0, 0)
    body.setSpacing(14)
    settings = QWidget()
    settings.setObjectName("settings")
    settings_layout = QVBoxLayout(settings)
    settings_layout.setContentsMargins(8, 8, 8, 8)
    settings_layout.setSpacing(3)
    settings_layout.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)
    w.variables_section = CollapsibleSection("Variables y dominio", True)
    w.variables_widget = QWidget()
    w.variable_form = form()
    w.variable_form.setContentsMargins(0, 0, 0, 0)
    w.variables_widget.setLayout(w.variable_form)
    w.variables_section.content_layout.addWidget(w.variables_widget)
    w.validation_mode = QComboBox()
    w.validation_mode.setAccessibleName("Modo de validación de raíces")
    w.validation_mode.addItems(["Usar valor absoluto", "Dominio real estricto"])
    w.validation_mode.currentIndexChanged.connect(w.recalculate)
    w.variables_section.content_layout.addWidget(text_label("Raíces cuadradas", "muted"))
    w.variables_section.content_layout.addWidget(w.validation_mode)
    w.validation_note = text_label("", "muted", True)
    w.variables_section.content_layout.addWidget(w.validation_note)

    w.library_section = CollapsibleSection("Generación y biblioteca")
    generator_form = form()
    w.max_height = QSpinBox()
    w.max_height.setRange(1, 15)
    w.max_height.setValue(6)
    w.max_height.setKeyboardTracking(False)
    w.max_height.setAccessibleName("Altura máxima del árbol binario, en niveles")
    w.max_height.setToolTip("Hoja = 1. El límite se aplica al árbol binario original.")
    w.max_height.valueChanged.connect(w.height_changed)
    generator_form.addRow("Altura máxima", w.max_height)
    w.library_section.content_layout.addLayout(generator_form)
    w.operation_library = OperationLibrary()
    w.operation_library.insert_requested.connect(w.insert_operation)
    w.library_section.content_layout.addWidget(w.operation_library)

    w.tree_options_section = CollapsibleSection("Árbol y recorridos")
    tree_form = form()
    w.tree_layout_kind = QComboBox()
    w.tree_layout_kind.setAccessibleName("Distribución visual del árbol")
    w.tree_layout_kind.addItems(["Jerárquica", "Radial"])
    w.tree_layout_kind.currentIndexChanged.connect(w.redraw_tree)
    tree_form.addRow("Distribución", w.tree_layout_kind)
    w.traversal_kind = QComboBox()
    w.traversal_kind.setAccessibleName("Orden del recorrido del árbol")
    for title, key in [("Postorden", "postorder"), ("Preorden", "preorder"), ("Inorden", "inorder"), ("Por niveles", "level")]:
        w.traversal_kind.addItem(title, key)
    w.traversal_kind.currentIndexChanged.connect(w.update_traversal)
    tree_form.addRow("Recorrido", w.traversal_kind)
    w.tree_options_section.content_layout.addLayout(tree_form)
    w.traversal_text = QLineEdit()
    w.traversal_text.setReadOnly(True)
    w.traversal_text.setAccessibleName("Secuencia del recorrido seleccionado")
    w.tree_options_section.content_layout.addWidget(w.traversal_text)
    w.trace_button = button("Animar recorrido", w.toggle_traversal)
    w.tree_options_section.content_layout.addWidget(w.trace_button)
    w.tree_stats = text_label("", "muted", True)
    w.tree_options_section.content_layout.addWidget(w.tree_stats)

    w.graph_options_section = CollapsibleSection("Gráfica")
    graph_form = form()
    w.plot_variable = QComboBox()
    w.plot_variable.setAccessibleName("Variable del eje horizontal")
    w.plot_variable.currentIndexChanged.connect(w.update_plot)
    graph_form.addRow("Eje horizontal", w.plot_variable)
    w.xmin, w.xmax = w.spin(-6), w.spin(6)
    w.xmin.setAccessibleName("Límite izquierdo del eje horizontal")
    w.xmax.setAccessibleName("Límite derecho del eje horizontal")
    graph_form.addRow("Desde", w.xmin)
    graph_form.addRow("Hasta", w.xmax)
    w.plot_step = QDoubleSpinBox()
    w.plot_step.setDecimals(6)
    w.plot_step.setRange(0.000001, 2_000_000)
    w.plot_step.setValue(0.05)
    w.plot_step.setSingleStep(0.05)
    w.plot_step.setKeyboardTracking(False)
    w.plot_step.setAccessibleName("Paso de muestreo de la gráfica")
    graph_form.addRow("Paso Δx", w.plot_step)
    w.graph_options_section.content_layout.addLayout(graph_form)
    w.graph_options_section.content_layout.addWidget(button("Aplicar gráfica", w.update_plot))

    w.node_section = CollapsibleSection("Detalle del nodo")
    w.node_info = text_label("Selecciona un nodo del árbol.", "nodeInfo", True)
    w.node_info.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    w.node_section.content_layout.addWidget(w.node_info)
    w.data_section = CollapsibleSection("Datos y fórmulas CSV")
    w.data_panel = DataPanel()
    w.data_panel.import_requested.connect(w.import_csv)
    w.data_panel.clear_requested.connect(w.clear_dataset)
    w.data_panel.add_requested.connect(w.add_current_formula)
    w.data_panel.remove_requested.connect(w.remove_formula)
    w.data_panel.load_requested.connect(w.load_formula)
    w.data_panel.export_requested.connect(w.export_formulas)
    w.data_panel.normalization_changed.connect(w.refresh_comparison)
    w.data_section.content_layout.addWidget(w.data_panel)
    w.option_sections = [w.variables_section, w.library_section, w.tree_options_section, w.graph_options_section, w.node_section]
    for section in w.option_sections:
        settings_layout.addWidget(section)
        section.expandedChanged.connect(lambda expanded, current=section: w.option_expanded(current, expanded))
    settings_layout.addStretch(1)
    w.settings_scroll = QScrollArea()
    w.settings_scroll.setWidgetResizable(True)
    w.settings_scroll.setFixedWidth(300)
    w.settings_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    w.settings_scroll.setAccessibleName("Opciones desplegables")
    w.settings_scroll.setWidget(settings)
    w.settings_scroll.hide()
    body.addWidget(w.settings_scroll)

    workspace = QWidget()
    workspace_layout = QVBoxLayout(workspace)
    workspace_layout.setContentsMargins(0, 0, 0, 0)
    workspace_layout.setSpacing(12)
    workspace_layout.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)
    top = QSplitter(Qt.Orientation.Horizontal)
    top.setChildrenCollapsible(False)
    tree_panel, tree_layout = panel()
    tree_heading = QHBoxLayout()
    tree_heading.addWidget(text_label("Árbol", "section"), 1)
    w.tree_kind = QComboBox()
    w.tree_kind.setAccessibleName("Tipo de árbol de expresión")
    w.tree_kind.addItems(["Binario", "N-ario"])
    w.tree_kind.currentIndexChanged.connect(w.refresh_tree)
    tree_heading.addWidget(w.tree_kind)
    tree_heading.addWidget(button("Ajustar", lambda: w.tree_view.fit_tree()))
    tree_layout.addLayout(tree_heading)
    w.tree_view = TreeView()
    w.tree_view.node_clicked.connect(w.inspect_node)
    tree_layout.addWidget(w.tree_view, 1)
    top.addWidget(tree_panel)
    graph_panel, graph_layout = panel()
    graph_layout.addWidget(text_label("Gráfica", "section"))
    w.plot_view = PlotView()
    graph_layout.addWidget(w.plot_view, 1)
    # Las herramientas y el detalle de muestreo pertenecen al menú de gráfica.
    w.graph_options_section.content_layout.addWidget(w.plot_view.toolbar)
    w.graph_options_section.content_layout.addWidget(w.plot_view.notice)
    top.addWidget(graph_panel)
    top.setSizes([700, 700])
    workspace_layout.addWidget(top, 1)

    w.steps_section = CollapsibleSection("Resolución paso a paso")
    controls = QHBoxLayout()
    w.step_caption = text_label("", "muted")
    controls.addWidget(w.step_caption, 1)
    w.next_button = button("Siguiente", w.next_step)
    w.play_button = button("Reproducir", w.toggle_steps)
    controls.addWidget(w.next_button)
    controls.addWidget(w.play_button)
    controls.addWidget(button("Reiniciar", w.reset_steps))
    w.steps_section.content_layout.addLayout(controls)
    w.step_table = QTableWidget(0, 4)
    w.step_table.setAccessibleName("Pasos de evaluación")
    w.step_table.setHorizontalHeaderLabels(["Paso", "Subexpresión", "Operación", "Resultado"])
    w.step_table.verticalHeader().hide()
    w.step_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    w.step_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    w.step_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    w.step_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
    for index in range(1, 4): w.step_table.horizontalHeader().setSectionResizeMode(index, QHeaderView.ResizeMode.Stretch)
    w.step_table.itemSelectionChanged.connect(w.select_step)
    w.step_table.setMinimumHeight(140)
    w.steps_section.content_layout.addWidget(w.step_table)
    w.steps_section.expandedChanged.connect(lambda expanded: None if expanded else w.stop_animation())
    workspace_layout.addWidget(w.steps_section)
    w.workspace_scroll = QScrollArea()
    w.workspace_scroll.setWidgetResizable(True)
    w.workspace_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    w.workspace_scroll.setAccessibleName("Árbol, gráfica y pasos desplegables")
    w.workspace_scroll.setWidget(workspace)
    body.addWidget(w.workspace_scroll, 1)
    w.workspaces = QStackedWidget()
    w.workspaces.addWidget(explore)
    data_page = QWidget()
    data_layout = QHBoxLayout(data_page)
    data_layout.setContentsMargins(0, 0, 0, 0)
    data_layout.setSpacing(14)
    data_controls = QWidget()
    data_controls.setObjectName("settings")
    data_controls_layout = QVBoxLayout(data_controls)
    w.data_section.setExpanded(True)
    w.data_section.toggle.hide()
    data_controls_layout.addWidget(w.data_section)
    data_controls_layout.addStretch()
    data_scroll = QScrollArea()
    data_scroll.setWidgetResizable(True)
    data_scroll.setFixedWidth(345)
    data_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    data_scroll.setWidget(data_controls)
    data_sidebar = QWidget()
    data_sidebar.setFixedWidth(345)
    data_side_layout = QVBoxLayout(data_sidebar)
    data_side_layout.setContentsMargins(0, 0, 0, 0)
    data_side_layout.addWidget(data_scroll, 1)
    data_side_layout.addWidget(button("Exportar datos y predicciones CSV", w.export_comparison))
    data_side_layout.addWidget(button("Buscar ecuación con evolución", lambda: w.navigation.setCurrentIndex(2)))
    data_layout.addWidget(data_sidebar)
    data_graph, data_graph_layout = panel()
    data_graph_layout.addWidget(text_label("Función y puntos objetivo", "section"))
    w.data_plot = PlotView()
    data_graph_layout.addWidget(w.data_plot, 1)
    data_layout.addWidget(data_graph, 1)
    w.workspaces.addWidget(data_page)
    w.evolution_panel = EvolutionPanel()
    w.evolution_panel.import_requested.connect(w.import_evolution_csv)
    w.evolution_panel.apply_requested.connect(w.apply_evolved_formula)
    w.evolution_panel.busy_changed.connect(w.evolution_busy)
    w.evolution_panel.idle.connect(w.evolution_idle)
    w.evolution_panel.dataset_loaded.connect(w.adopt_dataset)
    w.evolution_panel.copy_formula_requested.connect(lambda: w.evolution_panel.set_formula(w.expression.text()))
    w.workspaces.addWidget(w.evolution_panel)
    w.navigation.currentChanged.connect(w.change_workspace)
    outer.addWidget(w.workspaces, 1)
    w.statusBar().showMessage("Listo")
