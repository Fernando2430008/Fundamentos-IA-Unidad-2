from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QObject, QEasingCurve, QSettings, QSize, Qt, QThread, QTimer, QVariantAnimation, Signal, Slot
from PySide6.QtGui import QAction, QColor, QKeySequence
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QCheckBox, QComboBox, QDoubleSpinBox,
                              QFileDialog, QFormLayout, QFrame, QHBoxLayout, QHeaderView, QInputDialog,
                              QLabel, QLineEdit, QMainWindow, QMessageBox, QPushButton, QScrollArea,
                              QSlider, QSplitter, QStackedWidget, QTabWidget, QTableWidget,
                              QTableWidgetItem, QVBoxLayout, QWidget, QStyle)

from .algorithms import ALGORITHMS, Run, execute, number, weight_mode_for
from .canvas import GraphView
from .exporters import export_excel, export_pdf
from .model import Edge, Graph, Node, default_graph
from .widgets import AnimatedStack, AnimatedTabs, ElidedLabel, NumberSpinBox, icon, system_reduces_motion

STYLE = """
QMainWindow, QWidget { background: #ffffff; color: #34323a; }
QWidget { font-family: 'Segoe UI'; font-size: 13px; }
QFrame#sidebar { background: #f6f5f7; border-right: 1px solid #e8e5ea; }
QFrame#panel { background: #ffffff; border: none; }
QLabel { background: transparent; }
QLabel#title { font-size: 22px; font-weight: 600; color: #34323a; }
QLabel#brand { font-size: 16px; font-weight: 600; color: #604857; }
QLabel#section { font-size: 14px; font-weight: 700; }
QLabel#muted { color: #68616d; font-size: 12px; }
QLabel#status { background: #f4f1f5; color: #604857; border-radius: 6px; padding: 10px; }
QLabel#warning { background: #fff3dc; color: #744100; border-radius: 6px; padding: 9px; }
QPushButton { background: #ffffff; border: 1px solid #ded9e1; border-radius: 6px; padding: 8px 10px; }
QPushButton:hover { background: #f4f1f5; border-color: #a795a3; }
QPushButton:focus { border: 1px solid #78445f; }
QPushButton:disabled { color: #9ca7b3; background: #eff1f4; }
QPushButton#primary { background: #78445f; color: #ffffff; border: none; font-weight: 600; }
QPushButton#primary:hover { background: #60364b; }
QPushButton#primary:disabled { background: #baa5b2; }
QPushButton#nav { text-align: left; border: 1px solid transparent; background: transparent; padding: 10px; }
QPushButton#nav:hover { background: #ece8ee; }
QPushButton#nav:checked { background: #eae3ec; color: #604857; font-weight: 600; }
QPushButton#nav:focus { border: 1px solid #78445f; }
QPushButton#nav[compact="true"] { text-align: center; padding: 10px 0; }
QPushButton#sidebarToggle { background: transparent; border: 1px solid transparent; padding: 8px; }
QPushButton#sidebarToggle:hover { background: #ece8ee; }
QPushButton#sidebarToggle:focus { border-color: #78445f; }
QPushButton#danger { color: #a83f58; }
QComboBox, QLineEdit, QDoubleSpinBox { background: #ffffff; border: 1px solid #ded9e1; border-radius: 5px; padding: 7px; selection-background-color: #eae3ec; selection-color: #34323a; }
QComboBox:focus, QLineEdit:focus, QDoubleSpinBox:focus { border-color: #78445f; }
QDoubleSpinBox::up-button { border: none; width: 20px; }
QDoubleSpinBox::down-button { border: none; width: 20px; }
QDoubleSpinBox::up-arrow { image: url(SPIN_UP_PATH); width: 9px; height: 6px; }
QDoubleSpinBox::down-arrow { image: url(CHEVRON_PATH); width: 9px; height: 6px; }
QComboBox::drop-down { border: none; width: 22px; }
QComboBox::down-arrow { image: url(CHEVRON_PATH); width: 12px; height: 8px; }
QComboBox QAbstractItemView { background: #ffffff; selection-background-color: #ebe2e8; selection-color: #344252; }
QTabWidget::pane { border: none; border-top: 1px solid #e8e5ea; background: white; }
QTabBar::tab { background: #ffffff; color: #68616d; padding: 10px 17px; border: none; border-bottom: 2px solid transparent; }
QTabBar::tab:hover { background: #f6f4f7; }
QTabBar::tab:selected { color: #78445f; border-bottom: 2px solid #78445f; }
QTableWidget { background: #ffffff; alternate-background-color: #faf9fb; border: none; gridline-color: #f0edf2; selection-background-color: #eae3ec; selection-color: #34323a; }
QHeaderView::section { background: #f6f5f7; border: none; border-bottom: 1px solid #e8e5ea; padding: 7px; font-weight: 600; }
QSlider::groove:horizontal { height: 5px; background: #dde2e9; border-radius: 2px; }
QSlider::sub-page:horizontal { background: #a37791; border-radius: 2px; }
QSlider::handle:horizontal { background: #78445f; width: 14px; margin: -5px 0; border-radius: 7px; }
QScrollArea { border: none; }
QSplitter::handle { background: #e4e8ef; }
QCheckBox { padding: 5px 0; background: transparent; }
QScrollBar:vertical { background: #faf9fb; width: 10px; margin: 0; }
QScrollBar::handle:vertical { background: #c7bfcc; min-height: 28px; border-radius: 4px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
QToolTip { background: #273543; color: #fff; padding: 6px; border: none; }
"""


def label(text, kind=None, wrap=False):
    widget = QLabel(text)
    if kind:
        widget.setObjectName(kind)
    widget.setWordWrap(wrap)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    return widget


def button(text, callback, kind=None):
    widget = QPushButton(text)
    if kind:
        widget.setObjectName(kind)
    widget.clicked.connect(callback)
    return widget


def panel():
    frame = QFrame()
    frame.setObjectName("panel")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(16, 16, 16, 16)
    layout.setSpacing(11)
    return frame, layout


def table(headers):
    widget = QTableWidget(0, len(headers))
    widget.setHorizontalHeaderLabels(headers)
    widget.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    widget.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    widget.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    widget.verticalHeader().setVisible(False)
    widget.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
    widget.horizontalHeader().setStretchLastSection(True)
    widget.setAlternatingRowColors(True)
    return widget


def fill_table(widget, rows):
    widget.setUpdatesEnabled(False)
    widget.setRowCount(len(rows))
    for row_index, row in enumerate(rows):
        for col, value in enumerate(row):
            item = QTableWidgetItem(str(value))
            item.setToolTip(str(value))
            widget.setItem(row_index, col, item)
    widget.setUpdatesEnabled(True)


class Job(QObject):
    done = Signal(object)
    failed = Signal(str)
    finished = Signal()

    def __init__(self, fn):
        super().__init__()
        self.fn = fn

    @Slot()
    def work(self):
        try:
            self.done.emit(self.fn())
        except Exception as exc:
            self.failed.emit(str(exc))
        finally:
            self.finished.emit()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.graph = default_graph()
        self.run: Run | None = None
        self.step_index = 0
        self.dirty = False
        self.path: Path | None = None
        self.jobs = []
        self.selected_kind = self.selected_id = None
        self.use_absolute_weights = False
        self.settings = QSettings()
        self.reduce_motion = self.settings.value("reduce_motion", system_reduces_motion(), type=bool)
        self.sidebar_collapsed = self.settings.value("sidebar_collapsed", False, type=bool)
        self.sidebar_animation = QVariantAnimation(self)
        self.sidebar_animation.setDuration(220)
        self.sidebar_animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.next_step)
        self.setWindowTitle("Graph Explorer · caminos mínimos")
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.resize(1540, 980)
        self.setMinimumSize(1000, 720)
        asset_dir = Path(__file__).parent / "assets"
        self.setStyleSheet(STYLE.replace("CHEVRON_PATH", (asset_dir / "chevron.svg").as_posix())
                          .replace("SPIN_UP_PATH", (asset_dir / "chevron-up.svg").as_posix()))
        self._build()
        self.sidebar_animation.valueChanged.connect(lambda width: self.sidebar.setFixedWidth(round(width)))
        self._sidebar_labels()
        self.sidebar.setFixedWidth(68 if self.sidebar_collapsed else 184)
        self._apply_motion()
        self._menus()
        self.refresh_graph()
        self.switch_page(0)

    def _build(self):
        root = QWidget()
        self.setCentralWidget(root)
        horizontal = QHBoxLayout(root)
        horizontal.setContentsMargins(0, 0, 0, 0)
        horizontal.setSpacing(0)
        self.sidebar = QFrame()
        self.sidebar.setObjectName("sidebar")
        self.sidebar.setFixedWidth(184)
        sl = QVBoxLayout(self.sidebar)
        sl.setContentsMargins(12, 18, 12, 16)
        sl.setSpacing(6)
        self.sidebar_toggle = button("", self.toggle_sidebar, "sidebarToggle")
        self.sidebar_toggle.setFixedSize(44, 40)
        self.sidebar_toggle.setIconSize(QSize(21, 21))
        sl.addWidget(self.sidebar_toggle, 0, Qt.AlignmentFlag.AlignRight)
        self.brand = label("Graph Explorer", "brand")
        sl.addWidget(self.brand)
        sl.addSpacing(24)
        self.nav = []
        self.nav_labels = ["Visualizar", "Editar grafo", "Exportar"]
        for index, (text, symbol) in enumerate(zip(self.nav_labels, ["graph", "edit", "export"])):
            btn = button(text, lambda checked=False, i=index: self.switch_page(i), "nav")
            btn.setIcon(icon(symbol))
            btn.setIconSize(QSize(20, 20))
            btn.setMinimumHeight(44)
            btn.setAccessibleName(text)
            btn.setToolTip(text)
            btn.setCheckable(True)
            sl.addWidget(btn)
            self.nav.append(btn)
        sl.addStretch()
        self.file_buttons = []
        for text, symbol, callback in [("Abrir grafo…", "folder", self.open_graph), ("Guardar grafo…", "save", self.save_graph)]:
            btn = button(text, callback, "nav")
            btn.setIcon(icon(symbol))
            btn.setIconSize(QSize(20, 20))
            btn.setMinimumHeight(44)
            btn.setToolTip(text)
            btn.setAccessibleName(text)
            sl.addWidget(btn)
            self.file_buttons.append((btn, text))
        horizontal.addWidget(self.sidebar)
        content = QWidget()
        cl = QVBoxLayout(content)
        cl.setContentsMargins(22, 18, 22, 12)
        cl.setSpacing(14)
        self.page_title = label("", "title")
        header = QHBoxLayout()
        header.addWidget(self.page_title)
        header.addStretch()
        self.graph_count = ElidedLabel()
        self.graph_count.setObjectName("muted")
        self.graph_count.setMaximumWidth(420)
        header.addWidget(self.graph_count, 1, Qt.AlignmentFlag.AlignRight)
        cl.addLayout(header)
        self.pages = AnimatedStack()
        cl.addWidget(self.pages, 1)
        self._visual_page()
        self._editor_page()
        self._export_page()
        self.message = ElidedLabel("Listo para explorar.")
        self.message.setObjectName("muted")
        cl.addWidget(self.message)
        horizontal.addWidget(content, 1)

    def _visual_page(self):
        page = QWidget()
        layout = QHBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)
        frame, config = panel()
        frame.setFixedWidth(238)
        config.setContentsMargins(0, 10, 14, 10)
        form = QFormLayout()
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapAllRows)
        self.algorithm = QComboBox()
        self.algorithm.addItems(ALGORITHMS)
        self.start, self.end = QComboBox(), QComboBox()
        self.start.setObjectName("startNode")
        self.end.setObjectName("endNode")
        form.addRow("Algoritmo", self.algorithm)
        form.addRow("Nodo de inicio", self.start)
        form.addRow("Nodo de fin", self.end)
        config.addLayout(form)
        self.swap_btn = button("Intercambiar nodos", self.swap_nodes)
        config.addWidget(self.swap_btn)
        self.weight_toggle_btn = button("Usar valores absolutos", self.toggle_weights)
        self.weight_toggle_btn.setAccessibleName("Alternar pesos originales y valores absolutos")
        config.addWidget(self.weight_toggle_btn)
        self.weight_note = label("", "muted", True)
        config.addWidget(self.weight_note)
        self.weight_warning = label("", "warning", True)
        self.weight_warning.hide()
        config.addWidget(self.weight_warning)
        self.compute_btn = button("Calcular recorrido", self.calculate, "primary")
        config.addWidget(self.compute_btn)
        config.addSpacing(8)
        self.step_title = label("Comienza un recorrido", "section", True)
        self.step_description = label("Selecciona un algoritmo y los dos nodos. Después puedes observar cada decisión.", wrap=True)
        self.comparison = label("", "status", True)
        self.comparison.hide()
        config.addWidget(self.step_title)
        config.addWidget(self.step_description)
        config.addWidget(self.comparison)
        self.run_result = label("", "status", True)
        self.run_result.hide()
        config.addWidget(self.run_result)
        config.addStretch()
        config.addWidget(label("Verde  inicio / recorrido\nLila  destino\nNaranja  evaluación actual\nAmarillo  costo actualizado\nAzul  frontera", "muted", True))
        self.result_btn = button("Ver resultado", self.last_step)
        config.addWidget(self.result_btn)
        scroll_config = QScrollArea()
        scroll_config.setWidgetResizable(True)
        scroll_config.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll_config.setFixedWidth(244)
        scroll_config.setWidget(frame)
        layout.addWidget(scroll_config)
        body = QWidget()
        bl = QVBoxLayout(body)
        bl.setContentsMargins(0, 0, 0, 0)
        bl.setSpacing(9)
        self.visual_tabs = AnimatedTabs()
        graph_widget = QWidget()
        gl = QVBoxLayout(graph_widget)
        gl.setContentsMargins(0, 0, 0, 0)
        self.graph_view = GraphView()
        gl.addWidget(self.graph_view, 1)
        toolbar = QHBoxLayout()
        toolbar.addWidget(label("Rueda: zoom · arrastra el fondo para desplazar", "muted"))
        toolbar.addStretch()
        toolbar.addWidget(button("Ajustar vista", self.graph_view.fit_graph))
        gl.addLayout(toolbar)
        self.visual_tabs.addTab(graph_widget, "Grafo")
        matrix_widget = QWidget()
        ml = QVBoxLayout(matrix_widget)
        self.matrix_title = label("Las matrices se muestran al ejecutar Floyd-Warshall.", "muted", True)
        ml.addWidget(self.matrix_title)
        self.matrix_distance, self.matrix_routes = table([]), table([])
        ml.addWidget(label("Matriz de distancias D", "section"))
        ml.addWidget(self.matrix_distance, 1)
        ml.addWidget(label("Matriz de recorridos R · primer salto", "section"))
        ml.addWidget(self.matrix_routes, 1)
        self.matrix_changes = table(["Origen", "Destino", "Antes", "Después", "Primer salto"])
        self.matrix_changes.setMaximumHeight(155)
        ml.addWidget(label("Celdas que mejoraron en la iteración", "section"))
        ml.addWidget(self.matrix_changes)
        self.visual_tabs.addTab(matrix_widget, "Matrices")
        self.history_table = table(["Paso", "Operación", "Comparación", "Explicación"])
        self.history_table.cellClicked.connect(lambda row, col: self.show_step(row))
        self.visual_tabs.addTab(self.history_table, "Historial")
        bl.addWidget(self.visual_tabs, 1)
        controls = QHBoxLayout()
        self.first_btn = button("|◀", lambda: self.show_step(0))
        self.prev_btn = button("◀", self.previous_step)
        self.play_btn = button("Reproducir", self.toggle_play)
        self.next_btn = button("▶", self.next_step)
        self.last_btn = button("▶|", self.last_step)
        for btn, tooltip, icon in [
            (self.first_btn, "Ir al primer paso", QStyle.StandardPixmap.SP_MediaSkipBackward),
            (self.prev_btn, "Paso anterior", QStyle.StandardPixmap.SP_MediaSeekBackward),
            (self.next_btn, "Paso siguiente", QStyle.StandardPixmap.SP_MediaSeekForward),
            (self.last_btn, "Ir al último paso", QStyle.StandardPixmap.SP_MediaSkipForward),
        ]:
            btn.setText("")
            btn.setIcon(self.style().standardIcon(icon))
            btn.setToolTip(tooltip)
            btn.setAccessibleName(tooltip)
            btn.setMinimumWidth(36)
        self.speed = QComboBox()
        for text, ms in [("0.5×", 1600), ("1×", 800), ("2×", 400), ("4×", 200), ("8×", 100)]:
            self.speed.addItem(text, ms)
        self.speed.setCurrentIndex(1)
        self.speed.currentIndexChanged.connect(self._speed)
        for widget in [self.first_btn, self.prev_btn, self.play_btn, self.next_btn, self.last_btn]:
            controls.addWidget(widget)
        controls.addStretch()
        self.step_counter = label("Sin ejecución", "muted")
        controls.addWidget(self.step_counter)
        controls.addWidget(self.speed)
        bl.addLayout(controls)
        self.progress = QSlider(Qt.Orientation.Horizontal)
        self.progress.setRange(0, 0)
        self.progress.valueChanged.connect(self.show_step)
        bl.addWidget(self.progress)
        self.state_table = table(["Nodo", "d / g", "Predecesor", "h", "f = g + h", "Estado"])
        self.visual_tabs.addTab(self.state_table, "Distancias")
        layout.addWidget(body, 1)
        self.pages.addWidget(page)
        self.algorithm.currentIndexChanged.connect(self.algorithm_changed)
        self.start.currentIndexChanged.connect(self.configuration_changed)
        self.end.currentIndexChanged.connect(self.configuration_changed)
        self.graph_view.selection.connect(self.visual_selection)

    def _editor_page(self):
        page = QWidget()
        layout = QHBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)
        self.edit_view = GraphView()
        self.edit_view.selection.connect(self.editor_selection)
        self.edit_view.node_moved.connect(self.node_moved)
        self.edit_view.add_requested.connect(self.add_node_at)
        left = QWidget()
        ll = QVBoxLayout(left)
        ll.setContentsMargins(0, 0, 0, 0)
        ll.addWidget(self.edit_view, 1)
        tl = QHBoxLayout()
        tl.addWidget(button("+ Nodo", self.add_node))
        tl.addWidget(button("+ Arista", self.add_edge))
        tl.addWidget(button("Ajustar vista", self.edit_view.fit_graph))
        tl.addStretch()
        tl.addWidget(button("Restaurar referencia", self.restore_default))
        ll.addLayout(tl)
        layout.addWidget(left, 1)
        frame, side = panel()
        frame.setFixedWidth(304)
        side.setContentsMargins(14, 10, 0, 0)
        side.addWidget(label("Propiedades del grafo", "section"))
        self.graph_name = QLineEdit()
        self.graph_name.setPlaceholderText("Nombre del grafo")
        self.graph_name.editingFinished.connect(self.rename_graph)
        side.addWidget(self.graph_name)
        side.addWidget(label("Arrastra nodos para cambiar su ubicación. Haz doble clic en un espacio vacío para crear uno.", "muted", True))
        self.editor_tabs = AnimatedTabs()
        nodes_page = QWidget()
        nl = QVBoxLayout(nodes_page)
        self.node_table = table(["Nodo", "X", "Y"])
        self.node_table.cellClicked.connect(self.pick_node_row)
        nl.addWidget(self.node_table, 1)
        self.node_name = QLineEdit()
        self.node_x, self.node_y = self.spin(), self.spin()
        nf = QFormLayout()
        nf.addRow("Nombre", self.node_name)
        nf.addRow("Posición X", self.node_x)
        nf.addRow("Posición Y", self.node_y)
        nl.addLayout(nf)
        nl.addWidget(button("Aplicar al nodo", self.apply_node, "primary"))
        nl.addWidget(button("Eliminar nodo", self.delete_node, "danger"))
        self.editor_tabs.addTab(nodes_page, "Nodos")
        edges_page = QWidget()
        el = QVBoxLayout(edges_page)
        self.edge_table = table(["Desde", "Hasta", "Peso"])
        self.edge_table.cellClicked.connect(self.pick_edge_row)
        el.addWidget(self.edge_table, 1)
        self.edge_from, self.edge_to = QComboBox(), QComboBox()
        self.edge_weight = self.spin()
        self.edge_curve = self.spin()
        ef = QFormLayout()
        ef.addRow("Desde", self.edge_from)
        ef.addRow("Hasta", self.edge_to)
        ef.addRow("Peso", self.edge_weight)
        ef.addRow("Curvatura", self.edge_curve)
        el.addLayout(ef)
        el.addWidget(button("Aplicar a la arista", self.apply_edge, "primary"))
        el.addWidget(button("Eliminar arista", self.delete_edge, "danger"))
        self.editor_tabs.addTab(edges_page, "Aristas")
        side.addWidget(self.editor_tabs, 1)
        side.addWidget(label("Cada arista tiene dirección. Para un grafo no dirigido, agrega también la arista inversa.", "muted", True))
        layout.addWidget(frame)
        self.pages.addWidget(page)

    def _export_page(self):
        page = QWidget()
        layout = QHBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(20)
        frame, config = panel()
        frame.setFixedWidth(340)
        config.addWidget(label("Preparar reportes", "section"))
        config.addWidget(label("Se utilizan el grafo actual y los nodos de inicio y fin de Visualizar. Cada archivo incluye el proceso completo.", "muted", True))
        self.export_context = label("", "status", True)
        config.addWidget(self.export_context)
        config.addWidget(label("Pesos de los reportes", "section"))
        self.export_weight_mode = QComboBox()
        for text, mode in [("Automáticos por algoritmo", "auto"), ("Pesos originales", "original"), ("Valores absolutos", "absolute")]:
            self.export_weight_mode.addItem(text, mode)
        config.addWidget(self.export_weight_mode)
        config.addWidget(label("Automáticos: originales en Bellman-Ford; valores absolutos en los demás.", "muted", True))
        config.addWidget(label("Algoritmos", "section"))
        self.export_algorithms = {}
        for algorithm in ALGORITHMS:
            check = QCheckBox(algorithm)
            check.setChecked(True)
            self.export_algorithms[algorithm] = check
            config.addWidget(check)
        config.addWidget(label("Formatos", "section"))
        self.xlsx_check, self.pdf_check = QCheckBox("Excel (.xlsx)"), QCheckBox("PDF (.pdf)")
        self.xlsx_check.setChecked(True)
        self.pdf_check.setChecked(True)
        config.addWidget(self.xlsx_check)
        config.addWidget(self.pdf_check)
        self.export_button = button("Exportar procesos…", self.export_reports, "primary")
        config.addWidget(self.export_button)
        config.addStretch()
        export_scroll = QScrollArea()
        export_scroll.setWidgetResizable(True)
        export_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        export_scroll.setFixedWidth(348)
        export_scroll.setWidget(frame)
        layout.addWidget(export_scroll)
        right, info = panel()
        info.addWidget(label("Qué contiene cada reporte", "section"))
        for title, text in [
            ("Bellman-Ford", "Pasadas y revisión de cada arista, con distancias, predecesores y verificación de ciclos negativos."),
            ("Dijkstra", "Selección por menor distancia, revisión de vecinos y evolución de los costos tentativos."),
            ("Floyd-Warshall", "Matrices de distancias y recorridos por nodo intermedio, con las celdas actualizadas resaltadas."),
            ("A*", "Selección por f = g + h, frontera y predecesores. Incluye la heurística y su escala."),
        ]:
            info.addWidget(label(title, "section"))
            info.addWidget(label(text, wrap=True))
            info.addSpacing(8)
        info.addWidget(label("Los PDF de procesos extensos pueden tener muchas páginas. Las matrices grandes se dividen en bloques para conservar la legibilidad.", "muted", True))
        self.export_status = label("", "status", True)
        self.export_status.hide()
        self.export_status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        info.addWidget(self.export_status)
        info.addStretch()
        layout.addWidget(right, 1)
        self.pages.addWidget(page)

    @staticmethod
    def spin():
        spin = NumberSpinBox()
        spin.setRange(-1_000_000_000, 1_000_000_000)
        spin.setDecimals(323)
        return spin

    def _menus(self):
        menu = self.menuBar().addMenu("Archivo")
        for title, shortcut, callback in [("Abrir grafo…", QKeySequence.StandardKey.Open, self.open_graph),
                                           ("Guardar grafo…", QKeySequence.StandardKey.Save, self.save_graph)]:
            action = QAction(title, self)
            action.setShortcut(QKeySequence(shortcut))
            action.triggered.connect(callback)
            menu.addAction(action)
        menu.addSeparator()
        menu.addAction("Restaurar grafo de referencia", self.restore_default)
        menu.addAction("Salir", self.close)
        help_menu = self.menuBar().addMenu("Ayuda")
        help_menu.addAction("Cómo usar Graph Explorer", self.help)
        view = self.menuBar().addMenu("Ver")
        self.collapse_action = QAction("Colapsar menú lateral", self)
        self.collapse_action.setCheckable(True)
        self.collapse_action.setChecked(self.sidebar_collapsed)
        self.collapse_action.setShortcut("Ctrl+B")
        self.collapse_action.triggered.connect(self.toggle_sidebar)
        view.addAction(self.collapse_action)
        self.motion_action = QAction("Reducir animaciones", self)
        self.motion_action.setCheckable(True)
        self.motion_action.setChecked(self.reduce_motion)
        self.motion_action.toggled.connect(self.set_reduce_motion)
        view.addAction(self.motion_action)

    def _sidebar_labels(self):
        compact = self.sidebar_collapsed
        self.brand.setVisible(not compact)
        for btn, text in list(zip(self.nav, self.nav_labels)) + self.file_buttons:
            btn.setText("" if compact else text)
            btn.setProperty("compact", compact)
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        self.sidebar_toggle.setIcon(icon("expand" if compact else "collapse"))
        action = "Expandir menú lateral" if compact else "Colapsar menú lateral"
        self.sidebar_toggle.setToolTip(action)
        self.sidebar_toggle.setAccessibleName(action)
        if hasattr(self, "collapse_action"):
            self.collapse_action.setChecked(compact)

    def toggle_sidebar(self, checked=False):
        self.sidebar_collapsed = not self.sidebar_collapsed
        self.settings.setValue("sidebar_collapsed", self.sidebar_collapsed)
        self.sidebar_animation.stop()
        self._sidebar_labels()
        target = 68 if self.sidebar_collapsed else 184
        if self.reduce_motion:
            self.sidebar.setFixedWidth(target)
        else:
            self.sidebar_animation.setStartValue(self.sidebar.width())
            self.sidebar_animation.setEndValue(target)
            self.sidebar_animation.start()

    def _apply_motion(self):
        for widget in (self.pages, self.visual_tabs, self.editor_tabs):
            widget.motion_enabled = not self.reduce_motion
            if self.reduce_motion:
                widget.stop_transition()

    def set_reduce_motion(self, reduced):
        self.reduce_motion = bool(reduced)
        self.settings.setValue("reduce_motion", self.reduce_motion)
        self._apply_motion()
        if self.reduce_motion:
            self.sidebar_animation.stop()
            self.sidebar.setFixedWidth(68 if self.sidebar_collapsed else 184)

    def switch_page(self, index):
        if index == 1 and self.jobs:
            return
        self.pause()
        self.pages.setCurrentIndex(index)
        for i, btn in enumerate(self.nav):
            btn.setChecked(i == index)
        titles = ["Visualizar", "Editar grafo", "Exportar"]
        self.page_title.setText(titles[index])
        self.update_export_context()

    def fit_views(self):
        if self.pages.currentIndex() == 0:
            self.graph_view.fit_graph()
        elif self.pages.currentIndex() == 1:
            self.edit_view.fit_graph()

    def refresh_graph(self):
        self.invalidate()
        ids = self.graph.ids
        source, target = self.start.currentText(), self.end.currentText()
        for combo in (self.start, self.end, self.edge_from, self.edge_to):
            combo.blockSignals(True)
            previous = combo.currentText()
            combo.clear()
            combo.addItems(ids)
            if previous in ids:
                combo.setCurrentText(previous)
            combo.blockSignals(False)
        self.start.setCurrentText(source if source in ids else ids[0] if ids else "")
        self.end.setCurrentText(target if target in ids else "70" if "70" in ids else ids[-1] if ids else "")
        self.graph_name.setText(self.graph.name)
        self.graph_count.setText(f"{self.graph.name} · {len(self.graph.nodes)} nodos · {len(self.graph.edges)} aristas")
        self.graph_view.set_graph(self.graph.copy(positive=self.use_absolute_weights))
        self.edit_view.set_graph(self.graph, editable=True)
        fill_table(self.node_table, [[n.id, number(n.x), number(n.y)] for n in self.graph.nodes])
        fill_table(self.edge_table, [[e.source, e.target, number(e.weight)] for e in self.graph.edges])
        self.configuration_changed()
        self.update_title()

    def invalidate(self):
        self.pause()
        self.run = None
        self.step_index = 0
        self.progress.setRange(0, 0)
        self.step_counter.setText("Sin ejecución")
        self.run_result.hide()
        self.comparison.hide()
        self.step_title.setText("Comienza un recorrido")
        self.step_description.setText("Selecciona un algoritmo y los dos nodos. Calcula para ver sus decisiones.")
        self.history_table.setRowCount(0)
        self.state_table.setRowCount(0)
        self.matrix_distance.setRowCount(0)
        self.matrix_distance.setColumnCount(0)
        self.matrix_routes.setRowCount(0)
        self.matrix_routes.setColumnCount(0)
        self.matrix_changes.setRowCount(0)
        self.matrix_title.setText("Las matrices se muestran al ejecutar Floyd-Warshall.")
        self.playback_enabled(False)

    def playback_enabled(self, enabled):
        for widget in (self.first_btn, self.prev_btn, self.play_btn, self.next_btn, self.last_btn, self.progress, self.result_btn):
            widget.setEnabled(enabled)

    def algorithm_changed(self, *args):
        self.use_absolute_weights = self.algorithm.currentText() != "Bellman-Ford"
        self.configuration_changed()

    def weights_compatible(self):
        return (self.use_absolute_weights or self.algorithm.currentText() not in ("Dijkstra", "A*")
                or not any(edge.weight < 0 for edge in self.graph.edges))

    def toggle_weights(self):
        if self.jobs:
            return
        self.use_absolute_weights = not self.use_absolute_weights
        self.configuration_changed()
        if not self.weights_compatible():
            QMessageBox.warning(self, "Pesos negativos incompatibles", self.weight_warning.text())

    def configuration_changed(self, *args):
        self.invalidate()
        self.graph_view.set_graph(self.graph.copy(positive=self.use_absolute_weights), preserve_view=True)
        negative = sum(e.weight < 0 for e in self.graph.edges)
        self.weight_note.setText(f"Valores absolutos: {negative} negativos se muestran como positivos." if self.use_absolute_weights else
                                 f"Pesos originales: {negative} aristas con peso negativo.")
        self.weight_toggle_btn.setText("Volver a pesos originales" if self.use_absolute_weights else "Usar valores absolutos")
        incompatible_algorithm = negative and self.algorithm.currentText() in ("Dijkstra", "A*")
        self.weight_warning.setVisible(bool(incompatible_algorithm))
        if incompatible_algorithm:
            self.weight_warning.setText(f"{self.algorithm.currentText()} no admite pesos negativos. " +
                                       ("Se usan valores absolutos." if self.use_absolute_weights else
                                        "Usa valores absolutos o selecciona Bellman-Ford / Floyd-Warshall."))
        self.compute_btn.setEnabled(not self.jobs and self.weights_compatible())
        self.graph_view.highlight(None, source=self.start.currentText(), target=self.end.currentText())
        self.update_export_context()

    def swap_nodes(self):
        if self.jobs:
            return
        source, target = self.start.currentText(), self.end.currentText()
        self.start.setCurrentText(target)
        self.end.setCurrentText(source)

    def visual_selection(self, kind, identifier):
        if kind == "node":
            self.message.setText(f"Nodo {identifier} seleccionado. Usa los selectores de inicio y fin para cambiar el recorrido.")

    def _job(self, fn, done):
        if self.jobs:
            return
        self._job_callback = done
        thread = QThread(self)
        job = Job(fn)
        job.moveToThread(thread)
        thread.started.connect(job.work)
        job.done.connect(self._job_done, Qt.ConnectionType.QueuedConnection)
        job.failed.connect(self.error, Qt.ConnectionType.QueuedConnection)
        job.finished.connect(thread.quit)
        job.finished.connect(job.deleteLater)
        thread.finished.connect(self._job_finished, Qt.ConnectionType.QueuedConnection)
        self.jobs.append((thread, job))
        self.compute_btn.setEnabled(False)
        self.export_button.setEnabled(False)
        self.algorithm.setEnabled(False)
        self.start.setEnabled(False)
        self.end.setEnabled(False)
        self.swap_btn.setEnabled(False)
        self.weight_toggle_btn.setEnabled(False)
        self.export_weight_mode.setEnabled(False)
        for btn, _ in self.file_buttons:
            btn.setEnabled(False)
        # Las operaciones trabajan sobre una copia; el editor espera para no presentar una traza obsoleta.
        self.nav[1].setEnabled(False)
        thread.start()

    @Slot(object)
    def _job_done(self, result):
        self._job_callback(result)

    @Slot()
    def _job_finished(self):
        thread = self.sender()
        thread.wait()
        self.jobs = [(t, j) for t, j in self.jobs if t is not thread]
        self._job_callback = None
        thread.deleteLater()
        for widget in (self.compute_btn, self.export_button, self.algorithm, self.start, self.end, self.swap_btn, self.nav[1]):
            widget.setEnabled(True)
        for btn, _ in self.file_buttons:
            btn.setEnabled(True)
        self.weight_toggle_btn.setEnabled(True)
        self.export_weight_mode.setEnabled(True)
        self.compute_btn.setEnabled(self.weights_compatible())

    def calculate(self):
        if self.jobs:
            return
        if not self.weights_compatible():
            self.error(self.weight_warning.text())
            return
        self.invalidate()
        graph = self.graph.copy()
        algorithm, source, target = self.algorithm.currentText(), self.start.currentText(), self.end.currentText()
        self.message.setText("Calculando el historial de decisiones…")
        weight_mode = "absolute" if self.use_absolute_weights else "original"
        self._job(lambda: execute(graph, algorithm, source, target, weight_mode=weight_mode), self.calculated)

    def calculated(self, run):
        self.run = run
        self.graph_view.set_graph(run.graph.copy(), preserve_view=True)
        self.progress.setRange(0, len(run.steps) - 1)
        fill_table(self.history_table, [[i, s.title, s.comparison, s.description] for i, s in enumerate(run.steps)])
        self.history_table.setColumnWidth(2, 270)
        self.history_table.setColumnWidth(3, 500)
        self.playback_enabled(True)
        self.run_result.setText(run.summary)
        self.run_result.show()
        self.message.setText(f"{len(run.steps)} pasos disponibles. {run.note}")
        self.visual_tabs.setCurrentIndex(0)
        self.show_step(0)

    def show_step(self, index):
        if not self.run:
            return
        index = max(0, min(int(index), len(self.run.steps) - 1))
        self.step_index = index
        step = self.run.steps[index]
        self.progress.blockSignals(True)
        self.progress.setValue(index)
        self.progress.blockSignals(False)
        self.step_counter.setText(f"Paso {index} / {len(self.run.steps) - 1}")
        self.step_title.setText(step.title)
        self.step_description.setText(step.description)
        response = "\nRespuesta: SÍ" if step.accepted else "\nRespuesta: NO" if step.accepted is False else ""
        self.comparison.setText(step.comparison + response)
        self.comparison.setVisible(bool(step.comparison))
        self.graph_view.highlight(step, self.run, self.run.source, self.run.target)
        rows = []
        for node in self.run.graph.ids:
            h = self.run.heuristic.get(node)
            state = "Cerrado" if node in step.visited else "Frontera" if node in step.frontier else "—"
            rows.append([node, number(step.distances[node]), step.predecessors[node] or "—", number(h),
                         number(step.distances[node] + h) if h is not None else "—", state])
        fill_table(self.state_table, rows)
        for row, node in enumerate(self.run.graph.ids):
            if node in step.updated:
                for col in range(6):
                    self.state_table.item(row, col).setBackground(QColor("#fff1a6"))
        if step.matrix is not None:
            self.matrix_title.setText(step.title + " · verde: intermedio · amarillo: mejora")
            changed = {(a, b) for a, b, *_ in step.changes}
            for widget, matrix, numeric in [(self.matrix_distance, step.matrix, True), (self.matrix_routes, step.routes, False)]:
                ids = self.run.graph.ids
                widget.setColumnCount(len(ids))
                widget.setHorizontalHeaderLabels(ids)
                widget.verticalHeader().setVisible(True)
                fill_table(widget, [[number(value) if numeric else value or "—" for value in row] for row in matrix])
                widget.setVerticalHeaderLabels(ids)
                widget.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
                widget.horizontalHeader().setDefaultSectionSize(56)
                for i, a in enumerate(ids):
                    for j, b in enumerate(ids):
                        item = widget.item(i, j)
                        item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                        if (a, b) in changed:
                            item.setBackground(QColor("#fff1a6"))
                        elif step.current in (a, b):
                            item.setBackground(QColor("#bbd8ae"))
            fill_table(self.matrix_changes, [[a, b, number(old), number(new), hop or "—"] for a, b, old, new, hop in step.changes])
        self.history_table.selectRow(index)
        if index == len(self.run.steps) - 1:
            self.pause()

    def previous_step(self):
        self.pause()
        self.show_step(self.step_index - 1)

    def next_step(self):
        self.show_step(self.step_index + 1)

    def last_step(self):
        self.pause()
        if self.run:
            self.show_step(len(self.run.steps) - 1)

    def toggle_play(self):
        if self.timer.isActive():
            self.pause()
        elif self.run:
            if self.step_index == len(self.run.steps) - 1:
                self.show_step(0)
            self.timer.start(self.speed.currentData())
            self.play_btn.setText("Pausar")

    def pause(self):
        self.timer.stop()
        if hasattr(self, "play_btn"):
            self.play_btn.setText("Reproducir")

    def _speed(self):
        if self.timer.isActive():
            self.timer.setInterval(self.speed.currentData())

    def editor_selection(self, kind, identifier):
        self.selected_kind, self.selected_id = kind, identifier
        if not kind:
            self.node_name.clear()
            self.node_table.clearSelection()
            self.edge_table.clearSelection()
            return
        if kind == "node":
            node = next((n for n in self.graph.nodes if n.id == identifier), None)
            if node is None:
                return
            self.node_name.setText(node.id)
            self.node_x.setValue(node.x)
            self.node_y.setValue(node.y)
            self.editor_tabs.setCurrentIndex(0)
            self.node_table.selectRow(self.graph.ids.index(identifier))
        else:
            edge = next((e for e in self.graph.edges if e.id == identifier), None)
            if edge is None:
                return
            self.edge_from.setCurrentText(edge.source)
            self.edge_to.setCurrentText(edge.target)
            self.edge_weight.setValue(edge.weight)
            self.edge_curve.setValue(edge.curve)
            self.editor_tabs.setCurrentIndex(1)
            self.edge_table.selectRow(self.graph.edges.index(edge))

    def pick_node_row(self, row, col):
        if row < len(self.graph.nodes):
            self.select_editor("node", self.graph.nodes[row].id)

    def pick_edge_row(self, row, col):
        if row < len(self.graph.edges):
            self.select_editor("edge", self.graph.edges[row].id)

    def select_editor(self, kind, identifier):
        self.edit_view.scene().clearSelection()
        items = self.edit_view.nodes if kind == "node" else self.edit_view.edges
        if identifier in items:
            items[identifier].setSelected(True)
            self.edit_view.ensureVisible(items[identifier])
            self.editor_selection(kind, identifier)

    def changed(self, kind=None, identifier=None):
        self.dirty = True
        self.refresh_graph()
        if kind and identifier:
            self.select_editor(kind, identifier)
        else:
            self.selected_kind = self.selected_id = None

    def node_moved(self, identifier):
        self.dirty = True
        self.invalidate()
        self.editor_selection("node", identifier)
        fill_table(self.node_table, [[n.id, number(n.x), number(n.y)] for n in self.graph.nodes])
        self.graph_view.set_graph(self.graph.copy(positive=self.use_absolute_weights), preserve_view=True)
        self.graph_view.highlight(None, source=self.start.currentText(), target=self.end.currentText())
        self.update_title()

    def add_node(self):
        self.add_node_at(780, 480)

    def add_node_at(self, x, y):
        name, ok = QInputDialog.getText(self, "Agregar nodo", "Nombre único del nodo:")
        if not ok:
            return
        name = name.strip()
        if not name or name in self.graph.ids or len(name) > 24:
            self.error("Escribe un nombre único de entre 1 y 24 caracteres.")
            return
        if len(self.graph.nodes) >= 100:
            self.error("El modo didáctico admite hasta 100 nodos.")
            return
        self.graph.nodes.append(Node(name, x, y))
        self.changed("node", name)

    def add_edge(self):
        if not self.graph.nodes:
            self.error("Agrega primero los nodos.")
            return
        dialog = EdgeDialog(self.graph.ids, self)
        if dialog.exec():
            if len(self.graph.edges) >= 2000:
                self.error("El modo didáctico admite hasta 2000 aristas.")
                return
            edge = Edge(dialog.source.currentText(), dialog.target.currentText(), dialog.weight.value())
            self.graph.edges.append(edge)
            self.changed("edge", edge.id)

    def apply_node(self):
        if self.selected_kind != "node" or self.selected_id not in self.graph.ids:
            self.error("Selecciona un nodo en el lienzo o en la tabla.")
            return
        try:
            old, name = self.selected_id, self.node_name.text().strip()
            source, target = self.start.currentText(), self.end.currentText()
            self.graph.rename(old, name)
            node = next(n for n in self.graph.nodes if n.id == name)
            node.x, node.y = self.node_x.value(), self.node_y.value()
            self.changed("node", name)
            if source == old:
                self.start.setCurrentText(name)
            if target == old:
                self.end.setCurrentText(name)
        except ValueError as exc:
            self.error(str(exc))

    def delete_node(self):
        if self.selected_kind != "node" or self.selected_id not in self.graph.ids:
            self.error("Selecciona un nodo para eliminarlo.")
            return
        if len(self.graph.nodes) == 1:
            self.error("El grafo necesita al menos un nodo. Agrega otro antes de eliminar este.")
            return
        if QMessageBox.question(self, "Eliminar nodo", f"¿Eliminar {self.selected_id} y todas sus aristas?",
                                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            self.graph.remove_node(self.selected_id)
            self.changed()

    def apply_edge(self):
        if self.selected_kind != "edge":
            self.error("Selecciona una arista en el lienzo o en la tabla.")
            return
        edge = next((e for e in self.graph.edges if e.id == self.selected_id), None)
        if edge:
            edge.source, edge.target = self.edge_from.currentText(), self.edge_to.currentText()
            edge.weight, edge.curve = self.edge_weight.value(), self.edge_curve.value()
            self.changed("edge", edge.id)

    def delete_edge(self):
        if self.selected_kind != "edge":
            self.error("Selecciona una arista para eliminarla.")
            return
        self.graph.edges = [e for e in self.graph.edges if e.id != self.selected_id]
        self.changed()

    def rename_graph(self):
        name = self.graph_name.text().strip() or "Mi grafo"
        if name != self.graph.name:
            self.graph.name = name
            self.dirty = True
            self.graph_count.setText(f"{name} · {len(self.graph.nodes)} nodos · {len(self.graph.edges)} aristas")
            self.update_title()

    def update_title(self):
        self.setWindowTitle(f"{'* ' if self.dirty else ''}Graph Explorer · {self.graph.name}")

    def maybe_save(self):
        if not self.dirty:
            return True
        choice = QMessageBox.question(self, "Cambios del grafo", "El grafo tiene cambios sin guardar. ¿Quieres guardarlos?",
                                      QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
                                      QMessageBox.StandardButton.Save)
        if choice == QMessageBox.StandardButton.Cancel:
            return False
        return self.save_graph() if choice == QMessageBox.StandardButton.Save else True

    def save_graph(self):
        if self.jobs:
            return False
        path, _ = QFileDialog.getSaveFileName(self, "Guardar grafo", str(self.path or Path.cwd() / "mi_grafo.json"), "Grafo JSON (*.json)")
        if not path:
            return False
        try:
            destination = Path(path).with_suffix(".json")
            self.graph.save(destination)
            self.path = destination
            self.dirty = False
            self.update_title()
            self.message.setText(f"Grafo guardado: {self.path.name}")
            return True
        except (OSError, ValueError) as exc:
            self.error(str(exc))
            return False

    def open_graph(self):
        if self.jobs or not self.maybe_save():
            return
        path, _ = QFileDialog.getOpenFileName(self, "Abrir grafo", str(Path.cwd()), "Grafo JSON (*.json)")
        if not path:
            return
        try:
            graph = Graph.load(path)
            self.graph, self.path, self.dirty = graph, Path(path), False
            self.refresh_graph()
            self.selected_kind = self.selected_id = None
            self.message.setText(f"Grafo abierto: {self.path.name}")
        except (OSError, ValueError) as exc:
            self.error(str(exc))

    def restore_default(self):
        if self.jobs or not self.maybe_save():
            return
        self.graph, self.path, self.dirty = default_graph(), None, False
        self.selected_kind = self.selected_id = None
        self.refresh_graph()

    def update_export_context(self):
        if hasattr(self, "export_context"):
            self.export_context.setText(f"{self.graph.name}\nInicio: {self.start.currentText()}   Fin: {self.end.currentText()}\n"
                                        f"{len(self.graph.nodes)} nodos · {len(self.graph.edges)} aristas")

    def export_reports(self):
        if self.jobs:
            return
        algorithms = [name for name, checkbox in self.export_algorithms.items() if checkbox.isChecked()]
        formats = [("xlsx", export_excel)] if self.xlsx_check.isChecked() else []
        if self.pdf_check.isChecked():
            formats.append(("pdf", export_pdf))
        if not algorithms or not formats:
            self.error("Selecciona al menos un algoritmo y un formato.")
            return
        weight_mode = self.export_weight_mode.currentData()
        has_negatives = any(edge.weight < 0 for edge in self.graph.edges)
        unsupported = [name for name in algorithms if name in ("Dijkstra", "A*")
                       and has_negatives and weight_mode_for(name, weight_mode) == "original"]
        if unsupported:
            self.error(f"{', '.join(unsupported)} no admite pesos negativos. "
                       "Selecciona pesos automáticos o valores absolutos para exportar esos algoritmos.")
            return
        try:
            self.graph.validate()
        except ValueError as exc:
            self.error(str(exc))
            return
        directory = QFileDialog.getExistingDirectory(self, "Carpeta de reportes", self.settings.value("export_dir", str(Path.cwd())))
        if not directory:
            return
        self.settings.setValue("export_dir", directory)
        graph, source, target = self.graph.copy(), self.start.currentText(), self.end.currentText()
        # Carpeta nueva por exportación para preservar reportes anteriores sin sobrescribirlos.
        from datetime import datetime
        base = Path(directory) / f"procesos_{datetime.now():%Y%m%d_%H%M%S}"
        count = 2
        while base.exists():
            base = Path(directory) / f"procesos_{datetime.now():%Y%m%d_%H%M%S}_{count}"
            count += 1
        try:
            base.mkdir()
        except OSError as exc:
            self.error(f"No se pudo crear la carpeta de reportes. Elige una carpeta disponible.\n{exc}")
            return
        self.export_status.setText("Generando reportes. Puedes consultar la visualización mientras termina…")
        self.export_status.show()
        self.message.setText("Exportación en curso…")
        def produce():
            outputs = []
            for name in algorithms:
                run = execute(graph, name, source, target, weight_mode=weight_mode)
                filename = name.lower().replace("*", "_estrella").replace("-", "_")
                for suffix, exporter in formats:
                    destination = base / f"{filename}.{suffix}"
                    exporter(run, destination)
                    outputs.append(destination)
            return outputs
        self._job(produce, self.exported)

    def exported(self, paths):
        self.export_status.show()
        self.export_status.setText(f"Se exportaron {len(paths)} archivos en:\n{paths[0].parent}\n\n" + "\n".join(p.name for p in paths))
        self.message.setText(f"Exportación terminada: {len(paths)} archivos.")

    @Slot(str)
    def error(self, message):
        self.message.setText(message)
        if hasattr(self, "export_status") and self.jobs:
            self.export_status.setText("La operación no se completó: " + message)
            self.export_status.show()
        QMessageBox.warning(self, "Graph Explorer", message)

    def help(self):
        QMessageBox.information(self, "Cómo usar Graph Explorer",
            "1. En Visualizar, elige algoritmo, inicio y fin; pulsa Calcular recorrido.\n"
            "2. Usa Reproducir, las flechas o la barra para recorrer las decisiones.\n"
            "3. Consulta Matrices para Floyd-Warshall; Historial permite saltar a cualquier paso.\n"
            "4. En Editar grafo, selecciona un nodo o arista y aplica sus propiedades. Arrastra nodos; "
            "haz doble clic en el fondo para crear uno.\n"
            "5. Guarda/abre grafos JSON. En Exportar, selecciona algoritmos y formatos.\n\n"
            "Al cambiar de algoritmo, Bellman-Ford recupera los pesos originales y los demás muestran valores absolutos. "
            "El botón de pesos permite alternar sin modificar el grafo guardado. Dijkstra y A* no admiten negativos; "
            "Bellman-Ford y Floyd-Warshall sí, con detección de ciclos negativos. En Exportar puedes elegir el modo de los reportes. "
            "A* escala la distancia geométrica para conservar una heurística consistente.\n"
            "Límite didáctico: 100 nodos y 2000 aristas.")

    def closeEvent(self, event):
        self.pause()
        if self.jobs:
            self.message.setText("Espera a que termine la operación antes de cerrar.")
            event.ignore()
        elif self.maybe_save():
            event.accept()
        else:
            event.ignore()


from PySide6.QtWidgets import QDialog, QDialogButtonBox


class EdgeDialog(QDialog):
    def __init__(self, ids, parent):
        super().__init__(parent)
        self.setWindowTitle("Agregar arista dirigida")
        self.setMinimumWidth(330)
        layout = QVBoxLayout(self)
        self.source, self.target = QComboBox(), QComboBox()
        self.source.addItems(ids)
        self.target.addItems(ids)
        if len(ids) > 1:
            self.target.setCurrentIndex(1)
        self.weight = MainWindow.spin()
        self.weight.setValue(1)
        form = QFormLayout()
        form.addRow("Desde", self.source)
        form.addRow("Hasta", self.target)
        form.addRow("Peso", self.weight)
        layout.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
