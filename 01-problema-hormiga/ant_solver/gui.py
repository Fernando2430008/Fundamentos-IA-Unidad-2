"""Interfaz gráfica en PySide6 para visualizar y comparar BFS, Dijkstra y A* en el problema de la hormiga."""

from __future__ import annotations

from typing import Callable

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QKeySequence, QPainter, QPalette, QPen, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QSlider,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ant_solver.algorithms import SearchResult, SearchStep, compare_algorithms
from ant_solver.grid import (
    Coord,
    GridMap,
    Terrain,
    create_preset_maps,
    generate_random_map,
)

TERRAIN_COLORS: dict[Terrain, QColor] = {
    Terrain.WALL: QColor("#334155"),
    Terrain.PLAIN: QColor("#f8fafc"),
    Terrain.GRASS: QColor("#dcfce7"),
    Terrain.SAND: QColor("#fef3c7"),
    Terrain.MUD: QColor("#d6c4b0"),
}


class GridCanvas(QWidget):
    """Lienzo interactivo 2D para dibujar y editar la cuadrícula de la hormiga."""

    cellActivated = Signal(int, int)

    def __init__(self, grid: GridMap, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.grid = grid
        self.result: SearchResult | None = None
        self.current_step_index: int = -1
        self.show_final_path: bool = True
        self._dragging = False
        self._last_painted: Coord | None = None
        self.setMinimumSize(420, 360)
        self.setMouseTracking(False)

    def set_grid(self, grid: GridMap) -> None:
        self.grid = grid
        self.result = None
        self.current_step_index = -1
        self.update()

    def set_result(self, result: SearchResult | None, step_index: int = -1) -> None:
        self.result = result
        if result and result.trace:
            if step_index < 0:
                self.current_step_index = len(result.trace) - 1
            else:
                self.current_step_index = min(step_index, len(result.trace) - 1)
        else:
            self.current_step_index = -1
        self.update()

    def set_step(self, step_index: int) -> None:
        if self.result and self.result.trace:
            self.current_step_index = max(0, min(step_index, len(self.result.trace) - 1))
        else:
            self.current_step_index = -1
        self.update()

    def set_show_final_path(self, show: bool) -> None:
        self.show_final_path = show
        self.update()

    def _geometry_metrics(self) -> tuple[float, float, float]:
        margin = 16.0
        avail_w = max(40.0, self.width() - 2 * margin)
        avail_h = max(40.0, self.height() - 2 * margin)
        cell_size = min(avail_w / self.grid.cols, avail_h / self.grid.rows)
        total_w = cell_size * self.grid.cols
        total_h = cell_size * self.grid.rows
        offset_x = (self.width() - total_w) / 2.0
        offset_y = (self.height() - total_h) / 2.0
        return offset_x, offset_y, cell_size

    def _cell_from_pos(self, pos: QPointF) -> Coord | None:
        ox, oy, cs = self._geometry_metrics()
        c = int((pos.x() - ox) // cs)
        r = int((pos.y() - oy) // cs)
        if 0 <= r < self.grid.rows and 0 <= c < self.grid.cols:
            return (r, c)
        return None

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            cell = self._cell_from_pos(event.position())
            if cell is not None:
                self._dragging = True
                self._last_painted = cell
                self.cellActivated.emit(cell[0], cell[1])
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._dragging:
            cell = self._cell_from_pos(event.position())
            if cell is not None and cell != self._last_painted:
                self._last_painted = cell
                self.cellActivated.emit(cell[0], cell[1])
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = False
            self._last_painted = None
        super().mouseReleaseEvent(event)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor("#ffffff"))

        ox, oy, cs = self._geometry_metrics()
        step: SearchStep | None = None
        if (
            self.result
            and self.result.trace
            and 0 <= self.current_step_index < len(self.result.trace)
        ):
            step = self.result.trace[self.current_step_index]

        explored = step.explored_cells if step else frozenset()
        frontier = step.frontier_cells if step else frozenset()
        collected_mask = step.collected_mask if step else 0
        food_index = self.grid.food_index_map()

        base_font = QFont("Segoe UI", max(8, int(cs * 0.28)), QFont.Weight.Bold)
        cost_font = QFont("Segoe UI", max(7, int(cs * 0.21)))

        for r in range(self.grid.rows):
            for c in range(self.grid.cols):
                pos = (r, c)
                rect = QRectF(ox + c * cs, oy + r * cs, cs, cs)
                terrain = self.grid.terrains[r][c]
                painter.fillRect(rect, TERRAIN_COLORS[terrain])

                if terrain.is_walkable:
                    if pos in explored:
                        painter.fillRect(rect, QColor(59, 130, 246, 65))
                    if pos in frontier:
                        painter.fillRect(rect, QColor(245, 158, 11, 95))

                    # Costo discreto en la esquina superior izquierda
                    if terrain is not Terrain.PLAIN and cs >= 24:
                        painter.setFont(cost_font)
                        painter.setPen(QColor("#475569"))
                        painter.drawText(
                            rect.adjusted(3, 2, -2, -2),
                            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop,
                            f"{int(terrain.cost)}",
                        )

                painter.setPen(QPen(QColor("#cbd5e1"), 1.0))
                painter.drawRect(rect)

        # Ruta óptima encontrada (al llegar al final de la traza o si está siempre visible)
        at_trace_end = (
            self.result is not None
            and self.result.found
            and (
                not self.result.trace
                or self.current_step_index >= len(self.result.trace) - 1
            )
        )
        if self.result and self.result.found and (self.show_final_path or at_trace_end):
            points = [
                QPointF(ox + (c + 0.5) * cs, oy + (r + 0.5) * cs)
                for r, c in self.result.path
            ]
            if len(points) >= 2:
                pen = QPen(QColor("#0f766e"), max(2.5, cs * 0.12))
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
                painter.setPen(pen)
                for idx in range(len(points) - 1):
                    painter.drawLine(points[idx], points[idx + 1])

        # Marcadores especiales: Alimentos, Inicio, Meta, Hormiga actual
        painter.setFont(base_font)
        for idx, (fr, fc) in enumerate(self.grid.foods):
            cx = ox + (fc + 0.5) * cs
            cy = oy + (fr + 0.5) * cs
            rad = cs * 0.30
            is_collected = bool(collected_mask & (1 << idx))
            fill = QColor("#f59e0b") if is_collected else QColor("#dc2626")
            painter.setBrush(QBrush(fill))
            painter.setPen(QPen(QColor("#ffffff"), 1.8))
            painter.drawEllipse(QPointF(cx, cy), rad, rad)
            painter.setPen(QColor("#ffffff"))
            painter.drawText(
                QRectF(cx - rad, cy - rad, 2 * rad, 2 * rad),
                Qt.AlignmentFlag.AlignCenter,
                f"F{idx + 1}",
            )

        self._draw_badge(painter, ox, oy, cs, self.grid.start, "S", QColor("#2563eb"))
        self._draw_badge(painter, ox, oy, cs, self.grid.goal, "G", QColor("#16a34a"))

        if step is not None:
            sr, sc = step.current
            cell_rect = QRectF(ox + sc * cs + 2, oy + sr * cs + 2, cs - 4, cs - 4)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor("#4338ca"), max(2.2, cs * 0.08)))
            painter.drawRoundedRect(cell_rect, 4.0, 4.0)

            # Pequeño marcador de la hormiga sobre la celda actual
            if (sr, sc) not in (self.grid.start, self.grid.goal) and (sr, sc) not in food_index:
                cx = ox + (sc + 0.5) * cs
                cy = oy + (sr + 0.5) * cs
                rad = cs * 0.22
                painter.setBrush(QBrush(QColor("#312e81")))
                painter.setPen(QPen(QColor("#ffffff"), 1.4))
                painter.drawEllipse(QPointF(cx, cy), rad, rad)

    def _draw_badge(
        self,
        painter: QPainter,
        ox: float,
        oy: float,
        cs: float,
        coord: Coord,
        label: str,
        color: QColor,
    ) -> None:
        r, c = coord
        cx = ox + (c + 0.5) * cs
        cy = oy + (r + 0.5) * cs
        rad = cs * 0.33
        painter.setBrush(QBrush(color))
        painter.setPen(QPen(QColor("#ffffff"), 1.8))
        painter.drawRoundedRect(
            QRectF(cx - rad, cy - rad, 2 * rad, 2 * rad),
            rad * 0.35,
            rad * 0.35,
        )
        painter.setPen(QColor("#ffffff"))
        painter.drawText(
            QRectF(cx - rad, cy - rad, 2 * rad, 2 * rad),
            Qt.AlignmentFlag.AlignCenter,
            label,
        )


class AntWindow(QMainWindow):
    """Ventana principal de la aplicación de búsqueda para el problema de la hormiga."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Problema de la Hormiga — BFS, Dijkstra y A*")
        self.resize(1180, 740)

        self.presets = create_preset_maps()
        first_key = next(iter(self.presets))
        self.grid: GridMap = self.presets[first_key].copy()
        self.results: dict[str, SearchResult] = {}
        self.active_algo: str = "A*"

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._advance_playback)

        self._build_ui()
        self._bind_shortcuts()
        self._run_comparison()

    def _build_ui(self) -> None:
        central = QWidget(self)
        self.setCentralWidget(central)
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(12, 12, 12, 12)
        root_layout.setSpacing(10)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        root_layout.addWidget(splitter, 1)

        # --- Panel izquierdo: controles de mapa, pinceles y comparación ---
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 6, 0)
        left_layout.setSpacing(10)

        map_box = QGroupBox("Escenario y mapa")
        map_layout = QVBoxLayout(map_box)
        self.preset_combo = QComboBox()
        for key, gmap in self.presets.items():
            self.preset_combo.addItem(gmap.name, key)
        self.preset_combo.currentIndexChanged.connect(self._on_preset_changed)
        map_layout.addWidget(self.preset_combo)

        btn_row = QHBoxLayout()
        self.random_size_combo = QComboBox()
        self.random_size_combo.addItem("7×9", (7, 9, 2))
        self.random_size_combo.addItem("9×12", (9, 12, 3))
        self.random_size_combo.addItem("12×16", (12, 16, 4))
        self.random_size_combo.setCurrentIndex(1)
        self.random_btn = QPushButton("Aleatorio")
        self.random_btn.clicked.connect(self._on_random_map)
        self.clear_map_btn = QPushButton("Limpiar mapa")
        self.clear_map_btn.clicked.connect(self._on_clear_map)
        self.clear_trace_btn = QPushButton("Limpiar traza")
        self.clear_trace_btn.clicked.connect(self._on_clear_trace)
        btn_row.addWidget(self.random_size_combo)
        btn_row.addWidget(self.random_btn)
        btn_row.addWidget(self.clear_map_btn)
        btn_row.addWidget(self.clear_trace_btn)
        map_layout.addLayout(btn_row)

        self.map_desc_label = QLabel(self.grid.description)
        self.map_desc_label.setWordWrap(True)
        self.map_desc_label.setStyleSheet("color: #475569; font-size: 12px;")
        map_layout.addWidget(self.map_desc_label)
        left_layout.addWidget(map_box)

        # Pinceles de edición
        brush_box = QGroupBox("Editor de celdas (clic / arrastre)")
        brush_grid = QGridLayout(brush_box)
        self.brush_group = QButtonGroup(self)
        brushes = [
            ("wall", "Pared (#)"),
            ("plain", "Llanura (1)"),
            ("grass", "Pasto (2)"),
            ("sand", "Arena (3)"),
            ("mud", "Lodo (5)"),
            ("start", "Inicio (S)"),
            ("food", "Alimento (F)"),
            ("goal", "Meta (G)"),
        ]
        self.selected_brush = "wall"
        for idx, (key, label) in enumerate(brushes):
            rb = QRadioButton(label)
            if key == "wall":
                rb.setChecked(True)
            rb.toggled.connect(lambda checked, k=key: self._set_brush(k, checked))
            self.brush_group.addButton(rb)
            brush_grid.addWidget(rb, idx // 2, idx % 2)
        left_layout.addWidget(brush_box)

        # Comparación de algoritmos
        algo_box = QGroupBox("Algoritmos y comparación")
        algo_layout = QVBoxLayout(algo_box)

        algo_sel_row = QHBoxLayout()
        algo_sel_row.addWidget(QLabel("Visualizar:"))
        self.algo_combo = QComboBox()
        self.algo_combo.addItems(["A*", "Dijkstra", "BFS"])
        self.algo_combo.currentTextChanged.connect(self._on_algo_selected)
        algo_sel_row.addWidget(self.algo_combo, 1)
        algo_layout.addLayout(algo_sel_row)

        self.run_btn = QPushButton("Calcular y comparar los 3")
        self.run_btn.setStyleSheet(
            "QPushButton { background-color: #1d4ed8; color: white; font-weight: bold; padding: 7px; border-radius: 5px; }"
            "QPushButton:hover { background-color: #1e40af; }"
        )
        self.run_btn.clicked.connect(self._run_comparison)
        algo_layout.addWidget(self.run_btn)

        self.compare_table = QTableWidget(0, 5)
        self.compare_table.setHorizontalHeaderLabels(
            ["Algoritmo", "Costo", "Pasos", "Expand.", "Tiempo"]
        )
        self.compare_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.compare_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.compare_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.compare_table.cellClicked.connect(self._on_table_row_clicked)
        self.compare_table.setMaximumHeight(140)
        algo_layout.addWidget(self.compare_table)
        left_layout.addWidget(algo_box)

        # Inspector de paso
        info_box = QGroupBox("Detalle de exploración")
        info_layout = QVBoxLayout(info_box)
        self.step_info_label = QLabel("Sin ejecución")
        self.step_info_label.setWordWrap(True)
        self.step_info_label.setStyleSheet("font-family: Consolas, monospace; font-size: 12px;")
        info_layout.addWidget(self.step_info_label)
        left_layout.addWidget(info_box)
        left_layout.addStretch(1)

        splitter.addWidget(left_panel)

        # --- Panel derecho: lienzo + reproducción paso a paso + leyenda ---
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(6, 0, 0, 0)
        right_layout.setSpacing(8)

        self.canvas = GridCanvas(self.grid)
        self.canvas.cellActivated.connect(self._on_canvas_cell_activated)
        frame = QFrame()
        frame.setFrameShape(QFrame.Shape.StyledPanel)
        frame_layout = QVBoxLayout(frame)
        frame_layout.setContentsMargins(2, 2, 2, 2)
        frame_layout.addWidget(self.canvas)
        right_layout.addWidget(frame, 1)

        # Controles de reproducción
        playback_box = QGroupBox("Visualización paso a paso")
        pb_layout = QVBoxLayout(playback_box)

        slider_row = QHBoxLayout()
        self.step_slider = QSlider(Qt.Orientation.Horizontal)
        self.step_slider.setMinimum(0)
        self.step_slider.setMaximum(0)
        self.step_slider.valueChanged.connect(self._on_slider_moved)
        self.step_counter_label = QLabel("Paso 0 / 0")
        slider_row.addWidget(self.step_slider, 1)
        slider_row.addWidget(self.step_counter_label)
        pb_layout.addLayout(slider_row)

        ctrl_row = QHBoxLayout()
        self.first_btn = QPushButton("|< Inicio")
        self.prev_btn = QPushButton("< Anterior")
        self.play_btn = QPushButton("Reproducir")
        self.next_btn = QPushButton("Siguiente >")
        self.last_btn = QPushButton("Final >|")
        self.first_btn.clicked.connect(lambda: self._jump_to_step(0))
        self.prev_btn.clicked.connect(lambda: self._step_delta(-1))
        self.play_btn.clicked.connect(self._toggle_playback)
        self.next_btn.clicked.connect(lambda: self._step_delta(1))
        self.last_btn.clicked.connect(self._jump_to_end)

        for btn in (self.first_btn, self.prev_btn, self.play_btn, self.next_btn, self.last_btn):
            ctrl_row.addWidget(btn)

        ctrl_row.addWidget(QLabel("Velocidad:"))
        self.speed_combo = QComboBox()
        self.speed_combo.addItems(["1x (220 ms)", "2x (110 ms)", "5x (45 ms)", "10x (20 ms)"])
        self.speed_combo.setCurrentIndex(1)
        self.speed_combo.currentIndexChanged.connect(self._update_timer_interval)
        ctrl_row.addWidget(self.speed_combo)

        self.show_path_chk = QCheckBox("Mostrar ruta")
        self.show_path_chk.setChecked(True)
        self.show_path_chk.toggled.connect(self.canvas.set_show_final_path)
        ctrl_row.addWidget(self.show_path_chk)

        self.export_png_btn = QPushButton("Exportar PNG")
        self.export_png_btn.clicked.connect(self._on_export_png)
        ctrl_row.addWidget(self.export_png_btn)

        pb_layout.addLayout(ctrl_row)
        right_layout.addWidget(playback_box)

        legend = QLabel(
            "Leyenda:  [S] Inicio   [G] Meta   [F] Alimento (dorado=recolectado)   "
            "Llanura=1   Pasto=2   Arena=3   Lodo=5   Pared=#   "
            "Azul=Explorado   Ámbar=Frontera   Línea verde=Ruta óptima"
        )
        legend.setWordWrap(True)
        legend.setStyleSheet("color: #334155; font-size: 11.5px; padding: 2px 4px;")
        right_layout.addWidget(legend)

        splitter.addWidget(right_panel)
        splitter.setSizes([370, 790])

    def _set_brush(self, key: str, checked: bool) -> None:
        if checked:
            self.selected_brush = key

    def _on_preset_changed(self) -> None:
        self._stop_playback()
        key = self.preset_combo.currentData()
        if key in self.presets:
            self.grid = self.presets[key].copy()
            self.map_desc_label.setText(self.grid.description)
            self.canvas.set_grid(self.grid)
            self._run_comparison()

    def _bind_shortcuts(self) -> None:
        QShortcut(QKeySequence(Qt.Key.Key_Space), self, activated=self._toggle_playback)
        QShortcut(QKeySequence(Qt.Key.Key_Left), self, activated=lambda: self._step_delta(-1))
        QShortcut(QKeySequence(Qt.Key.Key_Right), self, activated=lambda: self._step_delta(1))
        QShortcut(QKeySequence("Ctrl+R"), self, activated=self._run_comparison)

    def _on_random_map(self) -> None:
        self._stop_playback()
        rows, cols, foods = self.random_size_combo.currentData() or (9, 12, 3)
        self.grid = generate_random_map(rows=rows, cols=cols, num_foods=foods)
        self.map_desc_label.setText(self.grid.description)
        self.canvas.set_grid(self.grid)
        self._run_comparison()

    def _on_clear_map(self) -> None:
        self._stop_playback()
        for r in range(self.grid.rows):
            for c in range(self.grid.cols):
                self.grid.terrains[r][c] = Terrain.PLAIN
        self.canvas.set_grid(self.grid)
        self._run_comparison()

    def _on_export_png(self) -> None:
        ruta, _ = QFileDialog.getSaveFileName(
            self,
            "Exportar captura del mapa",
            f"hormiga_{self.algo_combo.currentText().lower().replace('*', 'star')}.png",
            "Imagen PNG (*.png)",
        )
        if not ruta:
            return
        pixmap = self.canvas.grab()
        if not pixmap.save(ruta, "PNG"):
            QMessageBox.warning(self, "Error", "No se pudo guardar la imagen PNG.")

    def _on_clear_trace(self) -> None:
        self._stop_playback()
        self.results = {}
        self.canvas.set_result(None)
        self.step_slider.setMaximum(0)
        self.step_counter_label.setText("Paso 0 / 0")
        self.step_info_label.setText("Traza limpiada. Pulsa 'Calcular y comparar los 3'.")

    def _on_canvas_cell_activated(self, r: int, c: int) -> None:
        self._stop_playback()
        pos = (r, c)
        brush = self.selected_brush
        if brush == "start":
            if pos != self.grid.goal:
                self.grid.start = pos
                if not self.grid.is_walkable(pos):
                    self.grid.terrains[r][c] = Terrain.PLAIN
        elif brush == "goal":
            if pos != self.grid.start:
                self.grid.goal = pos
                if not self.grid.is_walkable(pos):
                    self.grid.terrains[r][c] = Terrain.PLAIN
        elif brush == "food":
            if pos in self.grid.foods:
                self.grid.foods.remove(pos)
            else:
                if not self.grid.is_walkable(pos):
                    self.grid.terrains[r][c] = Terrain.PLAIN
                self.grid.foods.append(pos)
        else:
            terrain_map = {
                "wall": Terrain.WALL,
                "plain": Terrain.PLAIN,
                "grass": Terrain.GRASS,
                "sand": Terrain.SAND,
                "mud": Terrain.MUD,
            }
            target = terrain_map[brush]
            if target is Terrain.WALL and (pos == self.grid.start or pos == self.grid.goal):
                return
            if target is Terrain.WALL and pos in self.grid.foods:
                self.grid.foods.remove(pos)
            self.grid.terrains[r][c] = target

        self.canvas.set_grid(self.grid)

    def _run_comparison(self) -> None:
        self._stop_playback()
        self.results = compare_algorithms(self.grid, record_trace=True)
        self._populate_comparison_table()
        self._display_algorithm(self.algo_combo.currentText(), jump_end=True)

    def _populate_comparison_table(self) -> None:
        order = ["BFS", "Dijkstra", "A*"]
        found_results = [self.results[name] for name in order if self.results[name].found]
        best_cost = min((r.total_cost for r in found_results), default=None)
        min_expanded = min((r.expanded_nodes for r in found_results), default=None)

        self.compare_table.setRowCount(len(order))
        for row_idx, name in enumerate(order):
            res = self.results[name]
            values = [
                name,
                f"{res.total_cost:.1f}" if res.found else "∞",
                str(res.steps_count) if res.found else "-",
                str(res.expanded_nodes),
                f"{res.elapsed_ms:.2f} ms",
            ]
            is_best = (
                res.found
                and best_cost is not None
                and abs(res.total_cost - best_cost) < 1e-9
                and res.expanded_nodes == min_expanded
            )
            for col_idx, val in enumerate(values):
                item = QTableWidgetItem(val)
                if col_idx > 0:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                if is_best:
                    item.setBackground(QColor("#dcfce7"))
                    item.setForeground(QColor("#14532d"))
                self.compare_table.setItem(row_idx, col_idx, item)

    def _on_table_row_clicked(self, row: int, _col: int) -> None:
        item = self.compare_table.item(row, 0)
        if item is not None:
            self.algo_combo.setCurrentText(item.text())

    def _on_algo_selected(self, algo_name: str) -> None:
        self._stop_playback()
        self.active_algo = algo_name
        if algo_name in self.results:
            self._display_algorithm(algo_name, jump_end=True)

    def _display_algorithm(self, algo_name: str, jump_end: bool = True) -> None:
        res = self.results.get(algo_name)
        if res is None:
            return
        max_idx = max(0, len(res.trace) - 1)
        self.step_slider.blockSignals(True)
        self.step_slider.setMaximum(max_idx)
        target_idx = max_idx if jump_end else 0
        self.step_slider.setValue(target_idx)
        self.step_slider.blockSignals(False)

        self.canvas.set_result(res, target_idx)
        self._update_step_details(res, target_idx)

    def _on_slider_moved(self, value: int) -> None:
        res = self.results.get(self.algo_combo.currentText())
        if res is None:
            return
        self.canvas.set_step(value)
        self._update_step_details(res, value)

    def _jump_to_step(self, idx: int) -> None:
        self._stop_playback()
        self.step_slider.setValue(idx)

    def _jump_to_end(self) -> None:
        self._stop_playback()
        self.step_slider.setValue(self.step_slider.maximum())

    def _step_delta(self, delta: int) -> None:
        self._stop_playback()
        nxt = max(0, min(self.step_slider.maximum(), self.step_slider.value() + delta))
        self.step_slider.setValue(nxt)

    def _toggle_playback(self) -> None:
        res = self.results.get(self.algo_combo.currentText())
        if not res or not res.trace:
            return
        if self.timer.isActive():
            self._stop_playback()
        else:
            if self.step_slider.value() >= self.step_slider.maximum():
                self.step_slider.setValue(0)
            self._update_timer_interval()
            self.timer.start()
            self.play_btn.setText("Pausar")

    def _stop_playback(self) -> None:
        if self.timer.isActive():
            self.timer.stop()
        self.play_btn.setText("Reproducir")

    def _update_timer_interval(self) -> None:
        intervals = [220, 110, 45, 20]
        idx = max(0, min(len(intervals) - 1, self.speed_combo.currentIndex()))
        self.timer.setInterval(intervals[idx])

    def _advance_playback(self) -> None:
        cur = self.step_slider.value()
        if cur >= self.step_slider.maximum():
            self._stop_playback()
            return
        self.step_slider.setValue(cur + 1)

    def _update_step_details(self, res: SearchResult, step_idx: int) -> None:
        total_steps = len(res.trace)
        if total_steps == 0:
            self.step_counter_label.setText("Paso 0 / 0")
            self.step_info_label.setText(res.notes)
            return

        step = res.trace[min(step_idx, total_steps - 1)]
        self.step_counter_label.setText(f"Paso {step.step_index + 1} / {total_steps}")

        status = (
            f"Ruta óptima: costo={res.total_cost:.1f}, pasos={res.steps_count}"
            if res.found
            else "Sin solución posible"
        )
        food_seq = (
            " -> ".join(str(c) for c in res.food_order)
            if res.food_order
            else "(ninguno)"
        )
        self.step_info_label.setText(
            f"Algoritmo: {res.algorithm}\n"
            f"Celda actual: {step.current} | Alimentos: {step.collected_count}/{step.total_foods}\n"
            f"g = {step.g_cost:.1f}   h = {step.h_cost:.1f}   f = {step.f_cost:.1f}\n"
            f"Frontera: {len(step.frontier_cells)} celdas | Expandidos totales: {res.expanded_nodes}\n"
            f"{status}\n"
            f"Orden alimentos: {food_seq}"
        )


def _apply_light_palette(app: QApplication) -> None:
    app.setStyle("Fusion")
    pal = QPalette()
    pal.setColor(QPalette.ColorRole.Window, QColor("#f1f5f9"))
    pal.setColor(QPalette.ColorRole.WindowText, QColor("#0f172a"))
    pal.setColor(QPalette.ColorRole.Base, QColor("#ffffff"))
    pal.setColor(QPalette.ColorRole.Text, QColor("#0f172a"))
    pal.setColor(QPalette.ColorRole.Button, QColor("#e2e8f0"))
    pal.setColor(QPalette.ColorRole.ButtonText, QColor("#0f172a"))
    app.setPalette(pal)


def launch_gui() -> int:
    app = QApplication.instance() or QApplication([])
    _apply_light_palette(app)
    win = AntWindow()
    win.show()
    return app.exec()
