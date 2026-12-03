"""Espacio de búsqueda: configuración, población, historial y élite en vivo."""
from __future__ import annotations

from dataclasses import replace
import math

import numpy as np
from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QPushButton,
    QSpinBox, QDoubleSpinBox, QComboBox, QScrollArea, QTabWidget,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView,
    QListWidget, QListWidgetItem, QProgressBar, QFileDialog, QLayout, QLineEdit,
)

from .csv_data import BOARD_EXPRESSION, board_dataset, predict_dataset, formula_dataset
from .engine import DomainPolicy, format_number
from .evolution import EvolutionConfig, Generation, write_evolution_csv
from .evolution_worker import EvolutionWorker
from .operations import OPERATIONS
from .plot_view import PlotView
from .tree_view import TreeView
from .collapsible import CollapsibleSection


def label(text, muted=False):
    widget = QLabel(text)
    widget.setWordWrap(True)
    if muted: widget.setObjectName("muted")
    return widget


def table(headers):
    widget = QTableWidget(0, len(headers))
    widget.setHorizontalHeaderLabels(headers)
    widget.verticalHeader().hide()
    widget.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    widget.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    widget.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    widget.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
    return widget


def fill_row(widget, row, values):
    for column, value in enumerate(values):
        item = QTableWidgetItem(str(value))
        item.setToolTip(str(value))
        widget.setItem(row, column, item)


class EvolutionPanel(QWidget):
    import_requested = Signal()
    apply_requested = Signal(object, object)
    busy_changed = Signal(bool)
    idle = Signal()
    dataset_loaded = Signal(object)
    copy_formula_requested = Signal()

    def __init__(self):
        super().__init__()
        self.dataset = None
        self.worker = None
        self.config = None
        self.history = []
        self.latest = None
        self.previewed = None
        self.active_formula_signature = None
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(12)
        self.formula_box = QWidget()
        self.formula_box.setObjectName("paper")
        formula_layout = QVBoxLayout(self.formula_box)
        formula_layout.setContentsMargins(12, 10, 12, 10)
        formula_layout.setSpacing(6)
        formula_row = QHBoxLayout()
        self.formula_input = QLineEdit()
        self.formula_input.setObjectName("evolutionExpression")
        self.formula_input.setAccessibleName("Función para generar los puntos objetivo")
        self.formula_input.setPlaceholderText("Ej.: 6.87 + 11*cos(7.23*x^3)")
        self.formula_input.setMaxLength(2000)
        self.formula_input.textEdited.connect(self.formula_edited)
        self.formula_input.returnPressed.connect(self.generate_points)
        formula_label = label("Función objetivo")
        formula_label.setBuddy(self.formula_input)
        formula_row.addWidget(formula_label)
        formula_row.addWidget(self.formula_input, 1)
        self.generate_points_button = QPushButton("Generar puntos")
        self.generate_points_button.setObjectName("primary")
        self.generate_points_button.clicked.connect(self.generate_points)
        formula_row.addWidget(self.generate_points_button)
        self.copy_button = QPushButton("Copiar de Explorar")
        self.copy_button.clicked.connect(self.copy_formula_requested.emit)
        formula_row.addWidget(self.copy_button)
        formula_layout.addLayout(formula_row)
        sampling = QHBoxLayout()
        self.target_xmin = self.coordinate(-10, "Inicio de los puntos objetivo")
        self.target_xmax = self.coordinate(10, "Final de los puntos objetivo")
        self.target_step = QDoubleSpinBox()
        self.target_step.setDecimals(6)
        self.target_step.setRange(.000001, 2_000_000)
        self.target_step.setValue(.001)
        self.target_step.setSingleStep(.001)
        self.target_step.setKeyboardTracking(False)
        self.target_step.setAccessibleName("Paso de los puntos objetivo")
        for title, field in (("Desde", self.target_xmin), ("Hasta", self.target_xmax), ("Paso Δx", self.target_step)):
            text = label(title)
            text.setBuddy(field)
            sampling.addWidget(text)
            sampling.addWidget(field)
            field.valueChanged.connect(self.formula_edited)
        sampling.addStretch()
        formula_layout.addLayout(sampling)
        self.formula_note = label("Genera puntos de esta función o importa un CSV en Configuración.", True)
        formula_layout.addWidget(self.formula_note)
        self.formula_error = label("")
        self.formula_error.setObjectName("error")
        self.formula_error.hide()
        formula_layout.addWidget(self.formula_error)
        outer.addWidget(self.formula_box)
        layout = QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        outer.addLayout(layout, 1)
        sidebar = QWidget()
        sidebar.setObjectName("settings")
        sidebar.setMinimumWidth(320)
        sidebar.setMaximumWidth(410)
        side = QVBoxLayout(sidebar)
        self.tabs = QTabWidget()
        side.addWidget(self.tabs, 1)
        config_widget = QWidget()
        config_widget.setObjectName("paper")
        controls = QVBoxLayout(config_widget)
        self.data_info = label("Genera puntos de una función o importa un CSV.", True)
        controls.addWidget(self.data_info)
        data_actions = QHBoxLayout()
        self.import_button = QPushButton("Importar CSV")
        self.import_button.clicked.connect(self.import_requested.emit)
        data_actions.addWidget(self.import_button)
        self.board_button = QPushButton("Prueba del pizarrón")
        self.board_button.clicked.connect(self.load_board)
        data_actions.addWidget(self.board_button)
        controls.addLayout(data_actions)
        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self.population = self.integer(4, 300, 70, "Tamaño de la población")
        self.generations = self.integer(1, 1000, 80, "Número de generaciones")
        self.height_limit = self.integer(1, 15, 6, "Altura máxima de los individuos")
        self.tournament = self.integer(2, 300, 3, "Participantes por torneo")
        self.elites = self.integer(1, 299, 2, "Élites conservados en cada generación")
        self.cross = self.probability(.8, "Probabilidad de cruce")
        self.mutation = self.probability(.3, "Probabilidad de mutación")
        self.seed = self.integer(0, 2147483647, 42, "Semilla aleatoria reproducible")
        self.metric_selector = QComboBox()
        self.metric_selector.addItems(["MSE", "NMSE", "RMSE"])
        self.metric_selector.setAccessibleName("Métrica a minimizar")
        self.normalization = QComboBox()
        self.normalization.addItem("Energía (pizarrón)", "energy")
        self.normalization.addItem("Varianza", "variance")
        self.normalization.setAccessibleName("Normalización de NMSE en evolución")
        self.domain = QComboBox()
        self.domain.addItems(["Raíz con absoluto", "Dominio real estricto"])
        self.domain.setAccessibleName("Dominio de las ecuaciones evolutivas")
        for title, widget in [("Población", self.population), ("Generaciones", self.generations), ("Altura máxima", self.height_limit),
                              ("Torneo", self.tournament), ("Élites", self.elites), ("Cruce", self.cross),
                              ("Mutación", self.mutation), ("Semilla", self.seed), ("Minimizar", self.metric_selector),
                              ("NMSE", self.normalization), ("Validación", self.domain)]:
            form.addRow(title, widget)
        controls.addLayout(form)
        controls.addWidget(label("Operaciones permitidas", True))
        self.operations = QListWidget()
        self.operations.setAccessibleName("Operaciones de la evolución; Espacio marca o desmarca")
        self.operations.setMinimumHeight(145)
        self.operations.setMaximumHeight(180)
        for op in OPERATIONS:
            item = QListWidgetItem(op.name)
            item.setData(Qt.ItemDataRole.UserRole, op.key)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if op.key in EvolutionConfig().operations else Qt.CheckState.Unchecked)
            item.setToolTip(op.syntax + "\n" + op.description)
            self.operations.addItem(item)
        controls.addWidget(self.operations)
        controls.addWidget(label("Población → evaluación → torneo → cruce y mutación → nueva evaluación. Los élites se conservan. Hoja = altura 1.", True))
        controls.addStretch()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(config_widget)
        self.config_scroll = scroll
        self.tabs.addTab(scroll, "Configuración")
        self.population_table = table(["ID", "Error", "Fórmula", "Origen", "Padres"])
        self.population_table.setAccessibleName("Población de la última generación completa")
        self.population_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Interactive)
        self.population_table.setColumnWidth(2, 210)
        self.population_table.itemSelectionChanged.connect(self.select_individual)
        population_page = QWidget()
        pop_layout = QVBoxLayout(population_page)
        pop_layout.setContentsMargins(0, 6, 0, 0)
        pop_layout.addWidget(label("Selecciona una fila para inspeccionarla al pausar o terminar.", True))
        pop_layout.addWidget(self.population_table, 1)
        self.tabs.addTab(population_page, "Población")
        self.history_table = table(["Gen.", "Mejor error", "Válidos", "Cruces", "Mutaciones"])
        self.history_table.setAccessibleName("Historial; selecciona una generación para revisar su élite")
        self.history_table.itemSelectionChanged.connect(self.select_generation)
        history_page = QWidget()
        hist_layout = QVBoxLayout(history_page)
        hist_layout.setContentsMargins(0, 6, 0, 0)
        hist_layout.addWidget(label("Generación 0: población inicial. Cada fila conserva el élite de esa generación.", True))
        hist_layout.addWidget(self.history_table, 1)
        self.export_button = QPushButton("Exportar historial CSV")
        self.export_button.clicked.connect(self.export_history)
        self.export_button.setEnabled(False)
        hist_layout.addWidget(self.export_button)
        self.tabs.addTab(history_page, "Historial")
        self.progress = QProgressBar()
        self.progress.setRange(0, 80)
        self.progress.setValue(0)
        side.addWidget(self.progress)
        self.state = label("Lista para buscar", True)
        self.state.setMinimumHeight(36)
        side.addWidget(self.state)
        actions = QHBoxLayout()
        self.start_button = QPushButton("Iniciar búsqueda")
        self.start_button.setObjectName("primary")
        self.start_button.clicked.connect(self.start)
        self.pause_button = QPushButton("Pausar")
        self.pause_button.setCheckable(True)
        self.pause_button.toggled.connect(self.pause)
        self.stop_button = QPushButton("Detener")
        self.stop_button.clicked.connect(self.stop)
        for widget in (self.start_button, self.pause_button, self.stop_button): actions.addWidget(widget)
        side.addLayout(actions)
        self.apply_button = QPushButton("Usar élite y guardar fórmula")
        self.apply_button.setToolTip("Aplica el mejor individuo de la última generación completa.")
        self.apply_button.clicked.connect(self.apply_best)
        side.addWidget(self.apply_button)
        layout.addWidget(sidebar)
        workspace = QWidget()
        right = QVBoxLayout(workspace)
        right.setContentsMargins(0, 0, 0, 0)
        right.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)
        self.best_label = label("El élite aparecerá aquí al completar la primera evaluación.")
        self.best_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.best_label.setMinimumHeight(55)
        self.best_label.setMaximumHeight(95)
        right.addWidget(self.best_label)
        self.plot = PlotView()
        self.plot.setMinimumHeight(230)
        self.plot.notice.setMaximumHeight(45)
        right.addWidget(self.plot, 1)
        self.tree_section = CollapsibleSection("Árbol del élite")
        tree_layout = self.tree_section.content_layout
        tree_header = QHBoxLayout()
        self.tree_caption = label("Árbol del élite", True)
        tree_header.addWidget(self.tree_caption, 1)
        fit = QPushButton("Ajustar árbol")
        self.tree = TreeView()
        fit.clicked.connect(self.tree.fit_tree)
        tree_header.addWidget(fit)
        tree_layout.addLayout(tree_header)
        tree_layout.addWidget(self.tree)
        self.tree.setFixedHeight(200)
        self.tree_section.expandedChanged.connect(lambda expanded: QTimer.singleShot(0, self.tree.fit_tree) if expanded else None)
        right.addWidget(self.tree_section)
        self.scores = label("La línea naranja y sus puntos mostrarán las predicciones; verde: puntos objetivo.", True)
        right.addWidget(self.scores)
        self.workspace_scroll = QScrollArea()
        self.workspace_scroll.setAccessibleName("Gráfica, árbol del élite y métricas; área desplazable")
        self.workspace_scroll.setWidgetResizable(True)
        self.workspace_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.workspace_scroll.setWidget(workspace)
        layout.addWidget(self.workspace_scroll, 1)
        self.set_running(False)

    @property
    def formula_source(self):
        return self.formula_input.text()

    def set_formula(self, source):
        self.formula_input.setText(source)
        self.formula_edited()

    def target_signature(self):
        return (self.formula_source.strip(), self.target_xmin.value(), self.target_xmax.value(), self.target_step.value())

    @staticmethod
    def coordinate(value, name):
        field = QDoubleSpinBox()
        field.setRange(-1_000_000, 1_000_000)
        field.setDecimals(6)
        field.setValue(value)
        field.setKeyboardTracking(False)
        field.setAccessibleName(name)
        return field

    def formula_edited(self, *_):
        self.clear_formula_error()
        if self.active_formula_signature is not None and self.active_formula_signature == self.target_signature():
            self.formula_note.setText(f"{self.dataset.x.size:,} puntos de esta función activos como objetivo.")
        elif self.formula_source.strip():
            self.formula_note.setText("Cambios sin aplicar: pulsa Generar puntos para usar esta función como objetivo.")
        else:
            self.formula_note.setText("Escribe una función para generar puntos o importa un CSV.")

    def clear_formula_error(self):
        self.formula_error.hide()
        self.formula_input.setProperty("invalid", False)
        self.formula_input.style().unpolish(self.formula_input)
        self.formula_input.style().polish(self.formula_input)

    def show_formula_error(self, message):
        self.formula_error.setText(message)
        self.formula_error.show()
        self.formula_input.setProperty("invalid", True)
        self.formula_input.style().unpolish(self.formula_input)
        self.formula_input.style().polish(self.formula_input)
        self.state.setText(message)

    def generate_points(self):
        if self.worker is not None: return False
        try:
            policy = DomainPolicy(self.domain.currentIndex() == 0)
            data = formula_dataset(self.formula_source, self.target_xmin.value(), self.target_xmax.value(), self.target_step.value(), policy)
            self.set_dataset(data)
            self.active_formula_signature = self.target_signature()
            self.dataset_loaded.emit(data)
            self.clear_formula_error()
            self.formula_note.setText(f"{data.x.size:,} puntos objetivo generados · la evolución ajustará estos datos.")
            self.state.setText("Puntos generados. Pulsa Iniciar búsqueda para encontrar una ecuación que los ajuste.")
            return True
        except (ValueError, OverflowError) as exc:
            self.show_formula_error(str(exc))
            return False

    @staticmethod
    def integer(low, high, value, name):
        field = QSpinBox()
        field.setRange(low, high)
        field.setValue(value)
        field.setKeyboardTracking(False)
        field.setAccessibleName(name)
        return field

    @staticmethod
    def probability(value, name):
        field = QDoubleSpinBox()
        field.setRange(0, 1)
        field.setDecimals(2)
        field.setSingleStep(.05)
        field.setValue(value)
        field.setKeyboardTracking(False)
        field.setAccessibleName(name)
        return field

    def is_running(self): return self.worker is not None and self.worker.isRunning()

    def set_dataset(self, dataset):
        if self.is_running(): return
        self.dataset = dataset
        self.active_formula_signature = None
        self.history.clear()
        self.latest = self.previewed = None
        self.population_table.setRowCount(0)
        self.history_table.setRowCount(0)
        self.progress.setValue(0)
        self.data_info.setText(f"{dataset.name}\n{dataset.x.size:,} puntos · todos se evalúan" if dataset else "Genera puntos de una función o importa un CSV.")
        self.formula_note.setText("Datos objetivo activos: " + (dataset.name if dataset else "ninguno. Genera puntos o importa un CSV."))
        self.best_label.setText("El élite aparecerá aquí al completar la primera evaluación.")
        self.state.setText("Lista para buscar" if dataset else "Genera puntos, importa CSV o usa la prueba del pizarrón")
        self.scores.setText("Verde: puntos objetivo. Al terminar cada generación aparecerá su élite en naranja.")
        self.set_running(False)
        self.plot.axes.clear()
        self.plot.style_axes("x")
        self.plot.root = None
        if dataset is not None:
            self.plot.show_observations(dataset, *self.limits())
            self.plot.notice.setText("Puntos objetivo · sin candidato evaluado todavía")
        else:
            self.plot.update_legend(False)
            self.plot.notice.setText("Importa puntos para iniciar la búsqueda.")
        self.plot.canvas.draw_idle()
        self.tree.scene().clear()
        self.tree.items_by_id.clear()
        self.tree.root = None

    def limits(self):
        low, high = float(self.dataset.x.min()), float(self.dataset.x.max())
        margin = max((high - low) * .03, .001)
        return low - margin, high + margin

    def step(self):
        low, high = self.limits()
        return max((high - low) / 1500, .000001)

    def load_board(self):
        self.set_dataset(board_dataset())
        self.height_limit.setValue(max(6, self.height_limit.value()))
        self.dataset_loaded.emit(self.dataset)
        self.state.setText("Prueba sintética: " + BOARD_EXPRESSION + " · [-10, 10], Δx=0.001")

    def configuration(self):
        keys = tuple(self.operations.item(index).data(Qt.ItemDataRole.UserRole) for index in range(self.operations.count())
                     if self.operations.item(index).checkState() == Qt.CheckState.Checked)
        return EvolutionConfig(self.population.value(), self.generations.value(), self.height_limit.value(), self.tournament.value(),
                               self.elites.value(), self.cross.value(), self.mutation.value(), self.seed.value(), keys,
                               self.metric_selector.currentText().lower(), self.normalization.currentData(), self.domain.currentIndex() == 0)

    def start(self):
        if self.worker is not None: return
        if self.dataset is None:
            self.tabs.setCurrentIndex(0)
            self.state.setText("Genera puntos de la función, importa un CSV o carga la prueba del pizarrón primero.")
            return
        if self.active_formula_signature is not None and self.active_formula_signature != self.target_signature():
            self.show_formula_error("La función o el intervalo cambiaron. Pulsa Generar puntos otra vez antes de iniciar.")
            return
        try:
            config = self.configuration()
            config.validate()
            # Validación antes de bloquear controles, incluidos los datos NMSE.
            from .evolution import SymbolicRegressor
            SymbolicRegressor(self.dataset, config)
        except (ValueError, OverflowError) as exc:
            self.tabs.setCurrentIndex(0)
            self.state.setText(str(exc))
            return
        self.clear_formula_error()
        self.config = config
        self.history.clear()
        self.latest = self.previewed = None
        self.history_table.setRowCount(0)
        self.population_table.setRowCount(0)
        self.progress.setRange(0, config.generations)
        self.progress.setValue(0)
        self.worker = EvolutionWorker(self.dataset, config, parent=self)
        self.worker.await_frame = True
        self.worker.generation_ready.connect(self.on_generation)
        self.worker.phase_changed.connect(self.state.setText)
        self.worker.result_ready.connect(lambda cancelled: self.state.setText("Búsqueda detenida; se conserva la última generación completa." if cancelled else "Búsqueda terminada. Puedes usar el élite o revisar el historial."))
        self.worker.failed.connect(lambda message: self.state.setText("No se pudo completar: " + message))
        self.worker.finished.connect(self.finished)
        self.set_running(True)
        self.busy_changed.emit(True)
        self.worker.start()

    def set_running(self, running):
        self.formula_box.setEnabled(not running)
        self.config_scroll.setEnabled(not running)
        self.start_button.setEnabled(not running)
        self.pause_button.setEnabled(running)
        self.stop_button.setEnabled(running)
        self.apply_button.setEnabled(not running and self.latest is not None and math.isfinite(self.latest.best.fitness))
        self.export_button.setEnabled(not running and bool(self.history))

    def on_generation(self, generation: Generation):
        self.latest = generation
        # El historial retiene solo el élite y los contadores, no todos los árboles.
        self.history.append(replace(generation, population=(generation.best,), population_count=len(generation.population), valid_count=generation.valid))
        self.progress.setValue(generation.index)
        self.population_table.blockSignals(True)
        self.population_table.setRowCount(len(generation.population))
        for row, item in enumerate(generation.population):
            fill_row(self.population_table, row, [item.id, self.number(item.fitness), item.expression, item.origin, ", ".join(map(str, item.parents)) or "—"])
        self.population_table.blockSignals(False)
        self.history_table.blockSignals(True)
        row = self.history_table.rowCount()
        self.history_table.insertRow(row)
        fill_row(self.history_table, row, [generation.index, self.number(generation.best.fitness), f"{generation.valid}/{len(generation.population)}", generation.crossed, generation.mutated])
        self.history_table.scrollToBottom()
        self.history_table.blockSignals(False)
        try:
            self.preview(generation.best, generation.index)
        except (ValueError, OverflowError) as exc:
            self.state.setText("No se puede dibujar este candidato: " + str(exc))
            if self.worker is not None: self.worker.stop()
            return
        self.state.setText(f"Generación {generation.index}: {generation.evaluated} evaluados · {generation.selected} selecciones · {generation.crossed} cruces · {generation.mutated} mutaciones · {generation.elites} élites")
        if self.worker is not None:
            # Deja pintar esta generación antes de continuar con la siguiente.
            worker = self.worker
            QTimer.singleShot(45, worker.frame_shown)

    @staticmethod
    def number(value):
        return "No definido" if value is None else ("Inválido" if not math.isfinite(value) else format_number(value))

    def preview(self, item, generation, role="Élite"):
        self.previewed = item
        text = f"{role} · generación {generation} · individuo #{item.id}\ny = {item.expression}"
        policy = DomainPolicy(self.config.protected)
        self.draw_formula(item.root, policy, text, f"Árbol · generación {generation}, individuo #{item.id}",
                          "Élite" if role == "Élite" else "Individuo")
        self.scores.setText(self.metric_text(item))
        self.plot.notice.setText(f"Generación {generation} · verde: objetivo · naranja: predicción en cada x")

    def metric_text(self, score):
        return " · ".join([f"MSE: {self.number(score.mse)}", f"NMSE: {self.number(score.nmse)}",
                            f"RMSE: {self.number(score.rmse)}", f"R²: {self.number(score.r2)}"])

    def draw_formula(self, root, policy, text, tree_caption, curve_label):
        self.best_label.setText(text if len(text) < 210 else text[:207] + "…")
        self.best_label.setToolTip(text)
        self.tree_caption.setText(tree_caption)
        self.tree.draw_tree(root)
        self.plot.plot(root, "x", {}, *self.limits(), policy, self.step(), self.dataset,
                       curve_label=curve_label, curve_color="#b45b18", show_current=False)
        # El usuario ve también las predicciones del élite en todas las x objetivo.
        if self.dataset is not None:
            predicted = predict_dataset(root, self.dataset, {}, "x", policy)
            valid = np.isfinite(predicted)
            self.plot.draw_points(self.dataset.x[valid], predicted[valid], prediction=True)
        self.plot.canvas.draw_idle()

    def select_individual(self):
        if self.latest is None or (self.is_running() and not self.pause_button.isChecked()): return
        row = self.population_table.currentRow()
        if 0 <= row < len(self.latest.population): self.preview(self.latest.population[row], self.latest.index, "Inspección")

    def select_generation(self):
        if self.is_running() and not self.pause_button.isChecked(): return
        row = self.history_table.currentRow()
        if 0 <= row < len(self.history): self.preview(self.history[row].best, self.history[row].index)

    def pause(self, paused):
        if self.worker is None: return
        self.worker.pause(paused)
        self.pause_button.setText("Continuar" if paused else "Pausar")
        if paused: self.state.setText("Pausa solicitada. Puedes inspeccionar la última generación completa.")

    def stop(self):
        if self.worker is not None:
            self.worker.stop()
            self.state.setText("Deteniendo la búsqueda…")
            self.stop_button.setEnabled(False)
            self.pause_button.setEnabled(False)

    def finished(self):
        worker, self.worker = self.worker, None
        worker.deleteLater()
        self.pause_button.blockSignals(True)
        self.pause_button.setChecked(False)
        self.pause_button.setText("Pausar")
        self.pause_button.blockSignals(False)
        self.set_running(False)
        self.busy_changed.emit(False)
        self.idle.emit()

    def apply_best(self):
        if self.worker is None and self.latest is not None and math.isfinite(self.latest.best.fitness):
            self.apply_requested.emit(self.latest.best, self.config)

    def export_history(self):
        if not self.history: return
        path, _ = QFileDialog.getSaveFileName(self, "Exportar evolución", "evolucion.csv", "CSV (*.csv)")
        if path:
            try:
                write_evolution_csv(path, self.history, self.config)
                self.state.setText("Historial exportado: " + path)
            except (OSError, ValueError) as exc: self.state.setText(str(exc))
