"""Ventana principal de Árboles de expresiones."""
from __future__ import annotations

import json
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QFont, QKeySequence, QColor
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QDoubleSpinBox, QTableWidgetItem, QFileDialog, QMessageBox,
)

from .engine import (
    ExpressionError, DomainPolicy, Node, parse_expression, to_nary, traversal, variables,
    evaluation_steps, evaluate, infix, format_number, tree_height, sampling_grid, validate_height,
)
from .operations import generate_expression, BY_KEY, DEFAULT_OPERATIONS
from .csv_data import (Dataset, FormulaRecord, compare_dataset, read_xy_csv, write_formulas_csv,
                       write_comparison_csv, MAX_FILE_BYTES, MAX_FORMULAS)
from .interface import STYLE, build_interface, text_label
from .theme import light_palette


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Árboles de expresiones · Laboratorio matemático")
        self.resize(1450, 940)
        self.setMinimumSize(980, 640)
        # Los viewports de Qt y menús emergentes usan la paleta de QApplication.
        # Fijarla solo en la ventana deja superficies oscuras entre las etiquetas.
        QApplication.instance().setPalette(light_palette())
        self.setPalette(light_palette())
        self.setStyleSheet(STYLE)
        self.binary_root: Node | None = None
        self.root: Node | None = None
        self.variable_inputs: dict[str, QDoubleSpinBox] = {}
        self.steps = []
        self.current_step = -1
        self._loading = False
        self.timer = QTimer(self)
        self.timer.setInterval(750)
        self.timer.timeout.connect(self.tick)
        self.animation_mode = "steps"
        self.trace_nodes = []
        self.trace_index = 0
        self.dataset = None
        self.formulas = []
        self.comparison = None
        self._close_after_evolution = False
        self.mutating_actions = []
        self.setup_ui()
        self.setup_actions()
        self.expression.setText("(x + 2) * (x - 1)")
        self.build_expression()
        self.expression.setFocus()

    def setup_ui(self):
        build_interface(self)

    def setup_actions(self):
        def action(menu, title, callback, shortcut=None, checkable=False):
            action = QAction(self)
            action.setText(title)
            action.setCheckable(checkable)
            if shortcut: action.setShortcut(QKeySequence(shortcut))
            (action.toggled if checkable else action.triggered).connect(callback)
            menu.addAction(action)
            if title in ("Abrir sesión…", "Guardar sesión…", "Importar datos CSV…", "Agregar fórmula actual", "Resolver",
                         "Fórmulas como CSV…", "Datos y predicciones como CSV…"):
                self.mutating_actions.append(action)
            return action
        file_menu = self.menuBar().addMenu("Archivo")
        action(file_menu, "Abrir sesión…", self.load_session, "Ctrl+O")
        action(file_menu, "Guardar sesión…", self.save_session, "Ctrl+S")
        action(file_menu, "Importar datos CSV…", self.import_csv, "Ctrl+I")
        action(file_menu, "Agregar fórmula actual", self.add_current_formula, "Ctrl+D")
        export_menu = file_menu.addMenu("Exportar")
        action(export_menu, "Árbol como PNG…", self.export_tree)
        action(export_menu, "Gráfica como PNG…", self.export_plot)
        action(export_menu, "Fórmulas como CSV…", self.export_formulas)
        action(export_menu, "Datos y predicciones como CSV…", self.export_comparison)
        file_menu.addSeparator()
        action(file_menu, "Salir", self.close, "Ctrl+Q")
        view_menu = self.menuBar().addMenu("Ver")
        options = action(view_menu, "Opciones", self.options_button.setChecked, "Ctrl+,", True)
        self.options_button.toggled.connect(options.setChecked)
        steps = action(view_menu, "Resolución paso a paso", self.steps_section.setExpanded, "F6", True)
        self.steps_section.expandedChanged.connect(steps.setChecked)
        action(view_menu, "Biblioteca de operaciones", self.show_library, "Ctrl+L")
        action(view_menu, "Datos y fórmulas", lambda: self.navigation.setCurrentIndex(1), "Ctrl+J")
        action(view_menu, "Evolución", lambda: self.navigation.setCurrentIndex(2), "Ctrl+E")
        view_menu.addSeparator()
        action(view_menu, "Acercar árbol", lambda: self.tree_view.zoom(1.2), "Ctrl++")
        action(view_menu, "Alejar árbol", lambda: self.tree_view.zoom(1 / 1.2), "Ctrl+-")
        action(view_menu, "Ajustar árbol", self.tree_view.fit_tree)
        help_menu = self.menuBar().addMenu("Ayuda")
        action(help_menu, "Guía de uso", self.show_help, "F1")
        resolve = QAction("Resolver", self)
        resolve.setShortcuts([QKeySequence("Ctrl+Return"), QKeySequence("F5")])
        resolve.triggered.connect(self.build_expression)
        self.addAction(resolve)
        self.mutating_actions.append(resolve)

    def change_workspace(self, index):
        self.stop_animation()
        self.workspaces.setCurrentIndex(index)
        self.input_panel.setVisible(index != 2)
        self.result_summary.setVisible(index == 0)
        self.options_button.setVisible(index == 0)
        if index == 1:
            self.data_section.setExpanded(True)
            self.update_plot()

    def evolution_busy(self, busy):
        self.input_panel.setEnabled(not busy)
        self.workspaces.widget(0).setEnabled(not busy)
        self.workspaces.widget(1).setEnabled(not busy)
        for action in self.mutating_actions: action.setEnabled(not busy)

    def evolution_idle(self):
        if self._close_after_evolution: self.close()

    def import_evolution_csv(self):
        if self.evolution_panel.worker is not None: return
        path, _ = QFileDialog.getOpenFileName(self, "Importar puntos para evolución", "", "Datos CSV (*.csv *.tsv);;Todos los archivos (*)")
        if not path: return
        try:
            self.adopt_dataset(read_xy_csv(path))
            self.navigation.setCurrentIndex(2)
        except (OSError, ValueError) as exc:
            self.evolution_panel.state.setText(str(exc))

    def apply_evolved_formula(self, individual, config):
        self._loading = True
        self.max_height.setValue(max(self.max_height.value(), tree_height(individual.root)))
        self.validation_mode.setCurrentIndex(0 if config.protected else 1)
        self._loading = False
        self.expression.setText(individual.expression)
        self.build_expression()
        self.data_panel.normalization.setCurrentIndex(0 if config.normalization == "energy" else 1)
        self.add_current_formula()
        self.navigation.setCurrentIndex(1)
        self.statusBar().showMessage("Élite aplicado y agregado a las fórmulas guardadas.")

    def toggle_options(self, visible):
        self.settings_scroll.setVisible(visible)
        if not visible: self.stop_animation()

    def show_options(self, section=None):
        if section is self.data_section:
            self.navigation.setCurrentIndex(1)
            self.data_section.setExpanded(True)
            return
        self.navigation.setCurrentIndex(0)
        self.options_button.setChecked(True)
        if section is not None: section.setExpanded(True)

    def option_expanded(self, section, expanded):
        if not expanded: return
        for other in self.option_sections:
            if other is not section: other.setExpanded(False)
        QTimer.singleShot(0, lambda: self.settings_scroll.ensureWidgetVisible(section.toggle, 0, 8))

    @staticmethod
    def spin(value):
        field = QDoubleSpinBox()
        field.setRange(-1_000_000, 1_000_000)
        field.setDecimals(4)
        field.setValue(value)
        field.setSingleStep(0.5)
        field.setKeyboardTracking(False)
        return field

    def environment(self):
        return {name: field.value() for name, field in self.variable_inputs.items()}

    def domain_policy(self):
        return DomainPolicy(protected=self.validation_mode.currentIndex() == 0)

    def mark_dirty(self):
        self.stop_animation()
        self.result_note.setText("Pulsa Resolver para actualizar.")
        self.statusBar().showMessage("Cambios pendientes")

    def show_library(self):
        self.show_options(self.library_section)

    def insert_operation(self, operation):
        argument = self.expression.selectedText() or "x"
        self.expression.insert(operation.template(argument))
        self.expression.setFocus()
        self.mark_dirty()

    def height_changed(self):
        if not self._loading and self.binary_root is not None:
            self.build_expression()

    def generate_random(self):
        self.stop_animation()
        try:
            source = generate_expression(self.operation_library.selected_keys(), self.max_height.value(), self.environment(), self.domain_policy())
        except ExpressionError as exc:
            self.show_error(str(exc))
            self.show_library()
            return False
        self.expression.setText(source)
        built = self.build_expression()
        if built:
            self.statusBar().showMessage(f"Expresión aleatoria generada con las operaciones seleccionadas · altura {tree_height(self.binary_root)} de {self.max_height.value()}")
        return built

    def build_expression(self):
        self.stop_animation()
        try:
            parsed = parse_expression(self.expression.text(), max_height=self.max_height.value())
        except ExpressionError as exc:
            self.show_error(str(exc))
            self.result_note.setText("La vista conserva la última expresión válida.")
            return False
        previous = self.environment()
        self.binary_root = parsed
        self.error.hide()
        self.expression.setProperty("invalid", False)
        self.expression.style().unpolish(self.expression)
        self.expression.style().polish(self.expression)
        self._loading = True
        self.variable_inputs.clear()
        while self.variable_form.rowCount(): self.variable_form.removeRow(0)
        names = variables(parsed)
        for name in names:
            field = self.spin(previous.get(name, 2.0 if name == "x" else 1.0))
            field.setAccessibleName(f"Valor de {name}")
            field.valueChanged.connect(self.recalculate)
            self.variable_inputs[name] = field
            self.variable_form.addRow(name + " =", field)
        if not names: self.variable_form.addRow(text_label("Expresión sin variables", "muted"))
        old_variable = self.plot_variable.currentText()
        self.plot_variable.clear()
        self.plot_variable.addItems(names or ["x"])
        self.plot_variable.setCurrentText(old_variable if old_variable in names else ("x" if "x" in names else (names or ["x"])[0]))
        self._loading = False
        self.refresh_tree()
        self.statusBar().showMessage("Expresión actualizada")
        return True

    def refresh_tree(self):
        if self._loading or self.binary_root is None: return
        self.stop_animation()
        self.root = to_nary(self.binary_root) if self.tree_kind.currentIndex() == 1 else self.binary_root
        self.redraw_tree()
        self.recalculate()
        self.update_traversal()

    def redraw_tree(self):
        if self._loading or self.root is None: return
        self.stop_animation()
        self.tree_view.draw_tree(self.root, self.tree_layout_kind.currentIndex() == 1)
        nodes = traversal(self.root)
        leaves = sum(not n.children for n in nodes)
        self.tree_stats.setText(f"{len(nodes)} nodos · {leaves} hojas\nAltura binaria: {tree_height(self.binary_root)} de {self.max_height.value()}")

    def recalculate(self):
        if self._loading or self.root is None: return
        self.reset_steps()
        env = self.environment()
        policy = self.domain_policy()
        self.validation_note.setText("Se calcula √|u|, también en la gráfica." if policy.protected else "Requiere un argumento mayor o igual a cero.")
        self.steps = evaluation_steps(self.root, env, policy)
        self.step_table.blockSignals(True)
        self.step_table.setRowCount(len(self.steps))
        for row, step in enumerate(self.steps):
            result_text = step.error or (format_number(step.result) + (" · ajustado" if step.adjustment else ""))
            contents = [str(row + 1), step.expression, step.substituted, result_text]
            for column, content in enumerate(contents):
                item = QTableWidgetItem(content)
                item.setToolTip(content + ("\n" + step.adjustment if step.adjustment else ""))
                if step.error: item.setForeground(Qt.GlobalColor.darkRed)
                elif step.adjustment and column == 3: item.setForeground(QColor("#88520d"))
                self.step_table.setItem(row, column, item)
            self.step_table.setRowHeight(row, 32)
        self.step_table.blockSignals(False)
        try:
            result = evaluate(self.root, env, policy)
            self.result_label.setText(format_number(result))
            adjusted = sum(bool(step.adjustment) for step in self.steps)
            note = "  ·  ".join(f"{key} = {format_number(value)}" for key, value in env.items()) or "Resultado numérico"
            if adjusted: note += f"\n{adjusted} ajuste(s): raíz con absoluto."
            self.result_note.setText(note)
        except ExpressionError as exc:
            self.result_label.setText("Indefinido")
            self.result_note.setText(str(exc))
        adjusted = sum(bool(step.adjustment) for step in self.steps)
        self.step_caption.setText(f"{len(self.steps)} operaciones" + (f" · {adjusted} ajuste(s)" if adjusted else ""))
        self.node_info.setText("Selecciona un nodo del árbol.")
        self.node_info.setMinimumHeight(self.node_info.heightForWidth(180))
        self.update_plot()

    def update_plot(self):
        if self._loading or self.root is None: return
        self.refresh_comparison()
        try:
            self.plot_view.plot(self.root, self.plot_variable.currentText() or "x", self.environment(), self.xmin.value(), self.xmax.value(), self.domain_policy(), self.plot_step.value(), self.dataset)
            if self.navigation.currentIndex() == 1:
                self.data_plot.plot(self.root, self.plot_variable.currentText() or "x", self.environment(), self.xmin.value(), self.xmax.value(), self.domain_policy(), self.plot_step.value(), self.dataset)
            return True
        except ExpressionError as exc:
            self.statusBar().showMessage(str(exc))
            self.plot_view.notice.setText(str(exc) + " La gráfica conserva el intervalo anterior.")
            self.show_options(self.graph_options_section)
            return False

    def inspect_node(self, node):
        self.show_options(self.node_section)
        self.tree_view.highlight(node.id)
        self.describe_node(node)

    def describe_node(self, node):
        names = {"operator": "Operador", "function": "Función", "variable": "Variable", "number": "Número", "constant": "Constante"}
        expression = infix(node)
        shown = expression if len(expression) <= 100 else expression[:97] + "…"
        try: value = format_number(evaluate(node, self.environment(), self.domain_policy()))
        except ExpressionError: value = "Fuera del dominio real"
        adjustment = next((step.adjustment for step in self.steps if step.node.id == node.id), "")
        self.node_info.setText(f"{names[node.kind]} · nodo {node.id}\n\n{shown}\n\nValor: {value}" + ("\n\n" + adjustment if adjustment else ""))
        self.node_info.setMinimumHeight(self.node_info.heightForWidth(180))
        self.node_info.setToolTip(expression)

    def reset_steps(self):
        self.stop_animation()
        self.current_step = -1
        self.step_table.clearSelection()
        self.tree_view.highlight(None)
        self.next_button.setEnabled(True)

    def select_step(self):
        if not self.step_table.selectedItems(): return
        row = self.step_table.currentRow()
        if row < 0 or row >= len(self.steps): return
        self.current_step = row
        step = self.steps[row]
        visited = [s.node.id for s in self.steps[:row]]
        self.tree_view.highlight(step.node.id, visited)
        self.describe_node(step.node)
        self.next_button.setEnabled(row < len(self.steps) - 1)

    def next_step(self):
        self.steps_section.setExpanded(True)
        if self.current_step + 1 < len(self.steps):
            self.current_step += 1
            self.step_table.selectRow(self.current_step)
            self.step_table.scrollToItem(self.step_table.item(self.current_step, 0))
        else:
            self.stop_animation()

    def stop_animation(self):
        self.timer.stop()
        if hasattr(self, "play_button"): self.play_button.setText("Reproducir")
        if hasattr(self, "trace_button"): self.trace_button.setText("Animar recorrido")

    def toggle_steps(self):
        if self.timer.isActive() and self.animation_mode == "steps":
            self.stop_animation()
            return
        self.stop_animation()
        if self.current_step >= len(self.steps) - 1: self.reset_steps()
        self.animation_mode = "steps"
        self.play_button.setText("Pausar")
        self.next_step()
        self.timer.start()

    def update_traversal(self):
        if self.root is None: return
        self.stop_animation()
        order = self.traversal_kind.currentData()
        self.trace_nodes = traversal(self.root, order)
        sequence = " → ".join(node.label for node in self.trace_nodes)
        self.traversal_text.setText(sequence)
        self.traversal_text.setCursorPosition(0)
        self.traversal_text.setToolTip(sequence + ("\nEn n-ario, inorden visita el padre después del primer hijo." if order == "inorder" else ""))

    def toggle_traversal(self):
        if self.timer.isActive() and self.animation_mode == "traversal":
            self.stop_animation()
            return
        self.stop_animation()
        self.show_options(self.tree_options_section)
        self.animation_mode = "traversal"
        self.trace_index = 0
        self.trace_button.setText("Detener recorrido")
        self.timer.start()
        self.tick()

    def tick(self):
        if self.animation_mode == "steps":
            self.next_step()
            if self.current_step >= len(self.steps) - 1: self.stop_animation()
        else:
            if self.trace_index >= len(self.trace_nodes):
                self.stop_animation()
                return
            current = self.trace_nodes[self.trace_index]
            self.tree_view.highlight(current.id, [n.id for n in self.trace_nodes[:self.trace_index]])
            self.describe_node(current)
            self.statusBar().showMessage(f"{self.traversal_kind.currentText()}: nodo {self.trace_index + 1} de {len(self.trace_nodes)} · {current.label}")
            self.trace_index += 1

    def show_error(self, message):
        self.error.setText(message)
        self.error.show()
        self.expression.setProperty("invalid", True)
        self.expression.style().unpolish(self.expression)
        self.expression.style().polish(self.expression)
        self.statusBar().showMessage(message)

    def export_tree(self):
        path, _ = QFileDialog.getSaveFileName(self, "Exportar árbol", "arbol-expresion.png", "Imagen PNG (*.png)")
        if path:
            try:
                (self.evolution_panel.tree if self.navigation.currentIndex() == 2 else self.tree_view).export_png(path)
                self.statusBar().showMessage(f"Árbol guardado: {path}")
            except (OSError, ValueError) as exc: QMessageBox.warning(self, "No se pudo exportar", str(exc))

    def export_plot(self):
        path, _ = QFileDialog.getSaveFileName(self, "Exportar gráfica", "funcion.png", "Imagen PNG (*.png)")
        if path:
            try:
                view = self.evolution_panel.plot if self.navigation.currentIndex() == 2 else (self.data_plot if self.navigation.currentIndex() == 1 else self.plot_view)
                view.export_png(path)
                self.statusBar().showMessage(f"Gráfica guardada: {path}")
            except (OSError, ValueError) as exc: QMessageBox.warning(self, "No se pudo exportar", str(exc))

    def refresh_comparison(self):
        self.comparison = None
        if self.dataset is None or self.root is None:
            self.data_panel.set_comparison()
            return
        axis = self.plot_variable.currentText() or "x"
        try:
            self.comparison = compare_dataset(self.root, self.dataset, self.environment(), axis, self.domain_policy(), self.data_panel.normalization.currentData())
            self.data_panel.set_comparison(self.comparison, variable=axis)
        except ExpressionError as exc:
            self.data_panel.set_comparison(error=str(exc), variable=axis)

    def import_csv(self):
        if not self.build_expression(): return
        path, _ = QFileDialog.getOpenFileName(self, "Importar puntos x,y", "", "Datos CSV (*.csv *.tsv);;Todos los archivos (*)")
        if not path: return
        try:
            self.load_csv_path(path)
        except (OSError, ValueError) as exc:
            self.show_options(self.data_section)
            QMessageBox.warning(self, "No se pudo importar el CSV", str(exc))

    def load_csv_path(self, path):
        self.adopt_dataset(read_xy_csv(path))
        self.show_options(self.data_section)

    def adopt_dataset(self, data):
        lower, upper = float(data.x.min()), float(data.x.max())
        if max(abs(lower), abs(upper)) > 1e6:
            raise ExpressionError("Las coordenadas x deben estar entre -1,000,000 y 1,000,000 para graficarlas.")
        margin = max((upper - lower) * .05, .001)
        if upper == lower: margin = max(abs(lower) * .05, 1.0)
        left, right = max(-1e6, lower - margin), min(1e6, upper + margin)
        self._loading = True
        self.xmin.setValue(left)
        self.xmax.setValue(right)
        span = self.xmax.value() - self.xmin.value()
        if span / self.plot_step.value() > 20000:
            self.plot_step.setValue(max(.000001, round(span / 1000, 6)))
        self.dataset = data
        self.data_panel.set_dataset(data)
        self.data_panel.tabs.setCurrentIndex(0)
        if self.evolution_panel.dataset is not data: self.evolution_panel.set_dataset(data)
        self._loading = False
        self.update_plot()
        self.statusBar().showMessage(f"Datos cargados: {data.x.size:,} puntos")

    def clear_dataset(self):
        self.dataset = None
        self.data_panel.set_dataset(None)
        self.evolution_panel.set_dataset(None)
        self.update_plot()
        self.statusBar().showMessage("Datos objetivo retirados")

    def current_formula(self, name="Actual"):
        if not self.build_expression(): return None
        return FormulaRecord.from_dict({"name": name, "expression": self.expression.text(),
            "environment": self.environment(), "variable": self.plot_variable.currentText() or "x",
            "protected": self.domain_policy().protected})

    def add_current_formula(self):
        if len(self.formulas) >= MAX_FORMULAS:
            self.statusBar().showMessage(f"Se admite un máximo de {MAX_FORMULAS} fórmulas guardadas.")
            return None
        names = {record.name for record in self.formulas}
        index = 1
        while f"f{index}" in names: index += 1
        record = self.current_formula(f"f{index}")
        if record is None: return None
        self.formulas.append(record)
        self.data_panel.set_formulas(self.formulas)
        self.show_options(self.data_section)
        self.data_panel.formulas_section.setExpanded(True)
        self.data_panel.tabs.setCurrentIndex(1)
        self.statusBar().showMessage(f"Fórmula {record.name} agregada")
        return record

    def remove_formula(self, index):
        if 0 <= index < len(self.formulas):
            self.formulas.pop(index)
            self.data_panel.set_formulas(self.formulas)

    def load_formula(self, index):
        if not 0 <= index < len(self.formulas): return
        record = self.formulas[index]
        data = self.session_data()
        data.update(expression=record.expression, variables=dict(record.environment), axis=record.variable,
                    protected=record.protected, max_height=max(self.max_height.value(), tree_height(parse_expression(record.expression))))
        self.restore_session(data)
        self.statusBar().showMessage(f"Fórmula {record.name} cargada")

    def export_formulas(self):
        if not self.formulas and self.add_current_formula() is None: return
        path, _ = QFileDialog.getSaveFileName(self, "Exportar fórmulas", "formulas.csv", "CSV (*.csv)")
        if not path: return
        try:
            write_formulas_csv(path, self.formulas, self.dataset, self.data_panel.normalization.currentData())
            self.statusBar().showMessage(f"{len(self.formulas)} fórmulas exportadas: {path}")
        except (OSError, ValueError) as exc: QMessageBox.warning(self, "No se pudo exportar", str(exc))

    def export_comparison(self):
        if self.dataset is None:
            self.show_options(self.data_section)
            self.statusBar().showMessage("Importa datos x,y antes de exportar una comparación.")
            return
        record = self.current_formula()
        if record is None: return
        path, _ = QFileDialog.getSaveFileName(self, "Exportar datos y predicciones", "comparacion.csv", "CSV (*.csv)")
        if not path: return
        try:
            write_comparison_csv(path, record, self.dataset)
            self.statusBar().showMessage(f"Comparación exportada: {path}")
        except (OSError, ValueError) as exc: QMessageBox.warning(self, "No se pudo exportar", str(exc))

    def save_session(self):
        # Construir primero impide guardar controles que pertenecen a otra expresión.
        if not self.build_expression(): return
        if not self.update_plot(): return
        path, _ = QFileDialog.getSaveFileName(self, "Guardar sesión", "sesion-expresion.json", "Sesión JSON (*.json)")
        if not path: return
        data = self.session_data()
        try:
            Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            self.statusBar().showMessage(f"Sesión guardada: {path}")
        except OSError as exc: QMessageBox.warning(self, "No se pudo guardar", str(exc))

    def session_data(self):
        return {"version": 1, "expression": self.expression.text(), "variables": self.environment(),
                "protected": self.domain_policy().protected, "tree": self.tree_kind.currentIndex(),
                "layout": self.tree_layout_kind.currentIndex(), "axis": self.plot_variable.currentText(),
                "range": [self.xmin.value(), self.xmax.value()], "plot_step": self.plot_step.value(),
                "max_height": self.max_height.value(), "operations": self.operation_library.selected_keys(),
                "nmse_normalization": self.data_panel.normalization.currentData(),
                "evolution_formula": self.evolution_panel.formula_source,
                "evolution_range": [self.evolution_panel.target_xmin.value(), self.evolution_panel.target_xmax.value()],
                "evolution_step": self.evolution_panel.target_step.value(),
                "evolution_target_signature": self.evolution_panel.active_formula_signature,
                "dataset": None if self.dataset is None else self.dataset.to_dict(),
                "formulas": [record.to_dict() for record in self.formulas]}

    def load_session(self):
        path, _ = QFileDialog.getOpenFileName(self, "Abrir sesión", "", "Sesión JSON (*.json)")
        if not path: return
        try:
            if Path(path).stat().st_size > MAX_FILE_BYTES: raise ValueError("La sesión supera los 8 MB.")
            data = json.loads(Path(path).read_text(encoding="utf-8"))
            self.restore_session(data)
            self.statusBar().showMessage(f"Sesión cargada: {path}")
        except (OSError, ValueError, KeyError, TypeError, OverflowError) as exc:
            QMessageBox.warning(self, "Sesión inválida", f"No se pudo abrir la sesión.\n{exc}")

    def restore_session(self, data):
        import math
        if not isinstance(data, dict) or data.get("version") != 1: raise ValueError("Formato de sesión no reconocido.")
        expression = data["expression"]
        if not isinstance(expression, str): raise ValueError("Expresión inválida.")
        parsed = parse_expression(expression)
        max_height = data.get("max_height", max(6, tree_height(parsed)))
        if isinstance(max_height, bool) or not isinstance(max_height, int) or not 1 <= max_height <= 15:
            raise ValueError("La altura máxima debe estar entre 1 y 15 niveles.")
        validate_height(parsed, max_height)
        env = data.get("variables", {})
        if not isinstance(env, dict): raise ValueError("Variables inválidas.")
        values = {name: float(env.get(name, 2 if name == "x" else 1)) for name in variables(parsed)}
        limits = [float(x) for x in data.get("range", [-6, 6])]
        if len(limits) != 2 or not all(math.isfinite(x) and abs(x) <= 1e6 for x in [*values.values(), *limits]) or limits[0] >= limits[1]:
            raise ValueError("Valores o intervalo fuera de los límites permitidos.")
        kind, layout = data.get("tree", 0), data.get("layout", 0)
        if kind not in (0, 1) or layout not in (0, 1): raise ValueError("Tipo de árbol o distribución inválidos.")
        if not isinstance(data.get("protected", True), bool): raise ValueError("Modo de validación inválido.")
        step = float(data.get("plot_step", 0.05))
        if not 0.000001 <= step <= 2_000_000: raise ValueError("Paso de gráfica fuera de los límites permitidos.")
        sampling_grid(limits[0], limits[1], step)
        selected = data.get("operations", list(DEFAULT_OPERATIONS))
        if not isinstance(selected, list) or any(not isinstance(key, str) or key not in BY_KEY for key in selected):
            raise ValueError("Biblioteca de operaciones inválida.")
        raw_data = data.get("dataset")
        dataset = None
        if raw_data is not None:
            if not isinstance(raw_data, dict): raise ValueError("Datos de sesión inválidos.")
            dataset = Dataset.create(raw_data.get("x"), raw_data.get("y"), raw_data.get("name", "Datos CSV"))
            if max(abs(float(dataset.x.min())), abs(float(dataset.x.max()))) > 1e6:
                raise ValueError("Las coordenadas x de la sesión superan los límites de la gráfica.")
        raw_formulas = data.get("formulas", [])
        if not isinstance(raw_formulas, list) or len(raw_formulas) > MAX_FORMULAS:
            raise ValueError("Lista de fórmulas inválida.")
        formulas = [FormulaRecord.from_dict(record) for record in raw_formulas]
        normalization = data.get("nmse_normalization", "variance")
        if normalization not in ("energy", "variance"): raise ValueError("Normalización NMSE inválida.")
        evolution_formula = data.get("evolution_formula", "")
        if not isinstance(evolution_formula, str) or len(evolution_formula) > 2000:
            raise ValueError("Función objetivo de evolución inválida.")
        target_range = [float(value) for value in data.get("evolution_range", [-10, 10])]
        target_step = float(data.get("evolution_step", .001))
        if len(target_range) != 2 or any(not math.isfinite(value) or abs(value) > 1e6 for value in target_range) or not .000001 <= target_step <= 2e6:
            raise ValueError("Intervalo o paso de los puntos objetivo inválido.")
        target_signature = data.get("evolution_target_signature")
        if target_signature is not None:
            if not isinstance(target_signature, (tuple, list)) or len(target_signature) != 4 or not isinstance(target_signature[0], str) or len(target_signature[0]) > 2000 or dataset is None:
                raise ValueError("Origen de los puntos objetivo inválido.")
            bounds = [float(value) for value in target_signature[1:]]
            if any(not math.isfinite(value) for value in bounds) or max(abs(bounds[0]), abs(bounds[1])) > 1e6 or not .000001 <= bounds[2] <= 2e6:
                raise ValueError("Origen de los puntos objetivo inválido.")
            sampling_grid(*bounds, max_samples=100000)
            target_signature = (target_signature[0], *bounds)
        self._loading = True
        self.max_height.setValue(max_height)
        self._loading = False
        self.expression.setText(expression)
        self.build_expression()
        self._loading = True
        self.validation_mode.setCurrentIndex(0 if data.get("protected", True) else 1)
        for name, value in values.items(): self.variable_inputs[name].setValue(value)
        self.tree_kind.setCurrentIndex(kind)
        self.tree_layout_kind.setCurrentIndex(layout)
        self.xmin.setValue(limits[0])
        self.xmax.setValue(limits[1])
        self.plot_step.setValue(step)
        self.operation_library.set_selected(selected)
        self.dataset, self.formulas = dataset, formulas
        self.data_panel.set_dataset(dataset)
        self.data_panel.set_formulas(formulas)
        self.data_panel.normalization.setCurrentIndex(0 if normalization == "energy" else 1)
        self.evolution_panel.set_dataset(dataset)
        self.evolution_panel.set_formula(evolution_formula)
        self.evolution_panel.target_xmin.setValue(target_range[0])
        self.evolution_panel.target_xmax.setValue(target_range[1])
        self.evolution_panel.target_step.setValue(target_step)
        self.evolution_panel.active_formula_signature = target_signature
        self.evolution_panel.formula_edited()
        axis = data.get("axis", "x")
        if axis in (variables(parsed) or ["x"]): self.plot_variable.setCurrentText(axis)
        self._loading = False
        self.refresh_tree()

    def show_help(self):
        QMessageBox.information(self, "Guía de uso",
            "Escribe una expresión y pulsa Resolver o Enter.\n"
            "Generar aleatoria crea una expresión con tu selección de operaciones.\n\n"
            "Opciones abre menús desplegables para variables, dominio, biblioteca,\n"
            "altura máxima, distribución del árbol, recorridos y gráfica.\n"
            "En Gráfica puedes cambiar intervalo, paso Δx y usar zoom o arrastre.\n\n"
            "Abre Resolución paso a paso debajo de los lienzos para seguir el cálculo.\n"
            "Haz clic en un nodo para inspeccionarlo; la rueda acerca el árbol.\n\n"
            "Archivo permite guardar sesiones y exportar imágenes.\n"
            "También permite importar puntos CSV x,y y exportar fórmulas o predicciones.\n"
            "Datos y fórmulas muestra MSE, NMSE, RMSE y R².\n"
            "Evolución busca una ecuación para los puntos objetivo.\n"
            "Función objetivo genera puntos con el intervalo y paso elegidos.\n"
            "Pulsa Generar puntos o Enter; la población se genera aleatoriamente.\n"
            "Configura población, generaciones, altura y operaciones; pulsa Iniciar búsqueda.\n"
            "Cada generación muestra su élite junto a los datos. Pausa para\n"
            "inspeccionar población e historial; al terminar puedes guardar el élite.\n"
            "Prueba del pizarrón genera datos sintéticos de la función de referencia.\n"
            "Biblioteca muestra sintaxis, ejemplos y condiciones de cada operación.\n\n"
            "Atajos: F5 resolver · F6 pasos · Ctrl+L biblioteca · Ctrl+O abrir · Ctrl+S guardar.")

    def closeEvent(self, event):
        self.stop_animation()
        if self.evolution_panel.worker is not None:
            self._close_after_evolution = True
            self.evolution_panel.stop()
            event.ignore()
            return
        super().closeEvent(event)


def run():
    app = QApplication.instance() or QApplication([])
    app.setApplicationName("Árboles de expresiones")
    app.setStyle("Fusion")
    app.styleHints().setColorScheme(Qt.ColorScheme.Light)
    app.setPalette(light_palette())
    app.setFont(QFont("Segoe UI", 10))
    window = MainWindow()
    screen = app.primaryScreen().availableGeometry()
    window.resize(min(1450, screen.width() - 48), min(940, screen.height() - 60))
    window.show()
    return app.exec()
