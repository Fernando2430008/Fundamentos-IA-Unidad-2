import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from pathlib import Path
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QFontDatabase, QFont
from PySide6.QtCore import Qt, QCoreApplication, QEvent
from PySide6.QtTest import QTest

from expression_lab.window import MainWindow
from expression_lab.engine import traversal, tree_height
from expression_lab.operations import BY_KEY


@pytest.fixture(scope="module")
def app():
    instance = QApplication.instance() or QApplication([])
    instance.setStyle("Fusion")
    for filename in ["segoeui.ttf", "seguisb.ttf", "segoeuib.ttf", "consola.ttf"]:
        path = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / filename
        if path.exists(): QFontDatabase.addApplicationFont(str(path))
    instance.setFont(QFont("Segoe UI", 10))
    yield instance
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    instance.processEvents()


@pytest.fixture
def window(app):
    instance = MainWindow()
    instance.show()
    app.processEvents()
    yield instance
    instance.close()
    instance.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    app.processEvents()


def test_build_change_variable_and_step(window, app):
    assert window.result_label.text() == "4"
    window.variable_inputs["x"].setValue(3)
    assert window.result_label.text() == "10"
    QTest.mouseClick(window.steps_section.toggle, Qt.MouseButton.LeftButton)
    QTest.mouseClick(window.next_button, Qt.MouseButton.LeftButton)
    assert window.current_step == 0
    assert window.tree_view.items_by_id[window.steps[0].node.id].active
    window.next_step()
    assert window.current_step == 1
    window.reset_steps()
    assert window.current_step == -1
    assert not any(item.active for item in window.tree_view.items_by_id.values())


def test_tree_kind_and_layout_with_different_expressions(window, app):
    for expression in ["(x+2)*(x-1)", "(3+5)*2-4/2", "x+2+3+4", "a*x^2+b*x+c", "2*sin(x)+cos(2*x)", "1/(x-1)", "sqrt(x+2)", "sqrt(-9)+2", "ln(x)", "abs(x^2-4)", "x%3"]:
        window.expression.setText(expression)
        assert window.build_expression()
        for kind in [0, 1]:
            window.tree_kind.setCurrentIndex(kind)
            window.tree_layout_kind.setCurrentIndex(kind)
            app.processEvents()
            assert window.tree_view.items_by_id
            assert window.steps


def test_error_recovery_and_domain(window):
    window.expression.setText("x+")
    assert not window.build_expression()
    assert not window.error.isHidden()
    window.expression.setText("sqrt(x)")
    assert window.build_expression()
    window.validation_mode.setCurrentIndex(1)
    window.variable_inputs["x"].setValue(-1)
    assert window.result_label.text() == "Indefinido"
    assert window.steps[-1].error
    window.variable_inputs["x"].setValue(4)
    assert window.result_label.text() == "2"
    assert window.error.isHidden()


def test_session_roundtrip_and_validation(window):
    data = {"version": 1, "expression": "a*x^2+3", "variables": {"a": 2, "x": 3}, "tree": 1, "layout": 1, "axis": "x", "range": [-4, 8]}
    window.restore_session(data)
    assert window.result_label.text() == "21"
    assert window.tree_kind.currentIndex() == 1
    assert window.tree_layout_kind.currentIndex() == 1
    assert window.xmin.value() == -4
    for broken in [{}, {**data, "range": [4, 4]}, {**data, "variables": {"x": float("inf")}}, {**data, "expression": "bad()"}]:
        with pytest.raises(ValueError): window.restore_session(broken)
    assert window.result_label.text() == "21"


def test_animation_and_export(window, app, tmp_path):
    window.toggle_steps()
    for _ in range(len(window.steps) + 1): window.tick()
    assert not window.timer.isActive()
    window.toggle_traversal()
    for _ in range(len(window.trace_nodes) + 1): window.tick()
    assert not window.timer.isActive()
    for name, export in [("tree.png", window.tree_view.export_png), ("plot.png", window.plot_view.export_png)]:
        path = tmp_path / name
        export(str(path))
        assert path.stat().st_size > 1000


def test_real_node_click(window, app):
    node = window.root
    position = window.tree_view.mapFromScene(window.tree_view.items_by_id[node.id].scenePos())
    QTest.mouseClick(window.tree_view.viewport(), Qt.MouseButton.LeftButton, pos=position)
    assert f"nodo {node.id}" in window.node_info.text()
    assert window.tree_view.items_by_id[node.id].active


def test_protected_mode_and_root_adjustment(window):
    window.expression.setText("sqrt(-9)+2")
    assert window.build_expression()
    assert window.result_label.text() == "5"
    assert "ajuste" in window.result_note.text()
    assert "abs(-9)" in window.step_table.item(1, 2).text()
    assert "ajustado" in window.step_table.item(1, 3).text()
    window.validation_mode.setCurrentIndex(1)
    assert window.result_label.text() == "Indefinido"
    window.validation_mode.setCurrentIndex(0)
    assert window.result_label.text() == "5"
    window.expression.setText("1/0")
    window.build_expression()
    assert window.result_label.text() == "Indefinido"


def test_keyboard_and_accessible_selectors(window, app):
    for combo in [window.tree_kind, window.tree_layout_kind, window.plot_variable, window.traversal_kind, window.validation_mode]:
        assert combo.accessibleName()
    window.tree_view.setFocus()
    QTest.keyClick(window.tree_view, Qt.Key.Key_Home)
    assert window.tree_view.items_by_id[window.root.id].active
    QTest.keyClick(window.tree_view, Qt.Key.Key_Right)
    assert window.tree_view.items_by_id[window.root.children[0].id].active
    QTest.keyClick(window.tree_view, Qt.Key.Key_End)
    assert "Número" in window.node_info.text()
    assert "Valor: 1" in window.node_info.text()


def test_compact_plot_controls_do_not_overlap(window, app):
    window.resize(1100, 780)
    window.show_options(window.graph_options_section)
    app.processEvents()
    plot = window.plot_view
    assert plot.toolbar.geometry().bottom() < plot.notice.geometry().top()
    assert plot.notice.geometry().bottom() < window.graph_options_section.content.height()
    assert plot.canvas.height() >= 110


def test_compact_node_details_remain_accessible(window, app):
    window.resize(1100, 780)
    window.expression.setText("sqrt(x-4)+2")
    window.build_expression()
    app.processEvents()
    root_step = next(step for step in window.steps if step.adjustment)
    window.inspect_node(root_step.node)
    app.processEvents()
    assert "Valor:" in window.node_info.text()
    assert "absoluto" in window.node_info.text()
    assert window.node_info.height() >= window.node_info.heightForWidth(180)
    assert window.width() == 1100 and window.height() == 780


def test_library_generation_and_empty_selection(window):
    window.operation_library.set_selected(["%", "sqrt"])
    window.max_height.setValue(4)
    assert window.generate_random()
    assert tree_height(window.binary_root) <= 4
    assert all(node.value in {"%", "sqrt"} for node in traversal(window.binary_root) if node.children)
    window.operation_library.set_selected([])
    assert not window.generate_random()
    assert window.library_section.isExpanded()
    assert window.settings_scroll.isVisible()
    assert "al menos una" in window.error.text()


def test_library_insertion_and_keyboard_checkboxes(window, app):
    window.show_library()
    widget = window.operation_library
    assert not widget.syntax_section.isExpanded()
    QTest.mouseClick(widget.syntax_section.toggle, Qt.MouseButton.LeftButton)
    assert widget.detail.isVisible()
    widget.list.setFocus()
    widget.list.setCurrentRow(0)
    old = widget.list.currentItem().checkState()
    QTest.keyClick(widget.list, Qt.Key.Key_Space)
    assert widget.list.currentItem().checkState() != old
    window.expression.setText("x")
    window.expression.selectAll()
    window.insert_operation(BY_KEY["sin"])
    assert window.expression.text() == "sin(x)"
    assert window.build_expression()


def test_height_limit_applies_to_manual_and_nary(window):
    window.max_height.setValue(2)
    assert "máximo es 2" in window.error.text()
    window.expression.setText("x+1")
    assert window.build_expression()
    window.tree_kind.setCurrentIndex(1)
    window.expression.setText("x+1+2")
    assert not window.build_expression()
    window.max_height.setValue(3)
    assert window.error.isHidden()


def test_sampling_step_and_session_settings(window):
    window.plot_step.setValue(.5)
    assert window.update_plot()
    assert len(window.plot_view.sampled_x) == 25
    window.plot_step.setValue(.000001)
    assert not window.update_plot()
    assert len(window.plot_view.sampled_x) == 25
    window.plot_step.setValue(.25)
    window.max_height.setValue(4)
    window.operation_library.set_selected(["+", "%", "sin"])
    data = window.session_data()
    window.operation_library.set_selected([])
    window.restore_session(data)
    assert window.plot_step.value() == .25
    assert window.max_height.value() == 4
    assert set(window.operation_library.selected_keys()) == {"+", "%", "sin"}
    for broken in [{**data, "plot_step": 0}, {**data, "max_height": 1}, {**data, "operations": ["bad"]}]:
        with pytest.raises(ValueError): window.restore_session(broken)


def test_older_session_gets_sufficient_height_without_losing_expression(window):
    source = "x+1+2+3+4+5+6"
    window.restore_session({"version": 1, "expression": source})
    assert window.expression.text() == source
    assert window.max_height.value() == 7
    assert window.result_label.text() == "23"


@pytest.mark.parametrize("failure", ["height", "selection"])
def test_compact_error_does_not_overlap_tree_or_plot(window, app, failure):
    window.resize(1100, 780)
    app.processEvents()
    if failure == "height": window.max_height.setValue(2)
    else:
        window.operation_library.set_selected([])
        window.generate_random()
    app.processEvents()
    assert not window.error.isHidden()
    plot = window.plot_view
    assert plot.canvas.height() >= plot.canvas.minimumHeight()
    assert window.tree_view.height() >= window.tree_view.minimumHeight()
    assert window.workspace_scroll.widget().height() >= window.workspace_scroll.widget().minimumSizeHint().height()
    assert window.width() == 1100 and window.height() == 780


def test_initial_view_is_simple_and_sections_use_keyboard(window, app):
    assert not hasattr(window, "examples")
    assert not window.settings_scroll.isVisible()
    assert not window.steps_section.isExpanded()
    assert not window.step_table.isVisible()
    assert not window.plot_view.toolbar.isVisible()
    QTest.mouseClick(window.options_button, Qt.MouseButton.LeftButton)
    assert window.settings_scroll.isVisible()
    window.library_section.toggle.setFocus()
    QTest.keyClick(window.library_section.toggle, Qt.Key.Key_Space)
    assert window.library_section.isExpanded()
    assert not window.variables_section.isExpanded()
    QTest.keyClick(window.library_section.toggle, Qt.Key.Key_Space)
    assert not window.library_section.isExpanded()
    QTest.keyClick(window, Qt.Key.Key_F6)
    assert window.steps_section.isExpanded()
    QTest.keyClick(window, Qt.Key.Key_F6)
    assert not window.steps_section.isExpanded()


def test_closing_steps_pauses_animation_and_menus_preserve_actions(window):
    window.toggle_steps()
    assert window.timer.isActive()
    window.steps_section.setExpanded(False)
    assert not window.timer.isActive()
    menus = [action.text() for action in window.menuBar().actions()]
    assert menus == ["Archivo", "Ver", "Ayuda"]
    file_menu = window.menuBar().actions()[0].menu()
    assert any(action.text() == "Exportar" for action in file_menu.actions())


def test_csv_overlay_scores_and_formula_snapshots(window, tmp_path):
    path = tmp_path / "puntos.csv"
    path.write_text("x,y\n0,1\n1,3\n2,5\n", encoding="utf-8")
    window.expression.setText("a*x+1")
    window.build_expression()
    window.variable_inputs["a"].setValue(2)
    window.load_csv_path(path)
    assert window.comparison.mse == 0
    assert window.data_panel.values["MSE"].text() == "0"
    assert len(window.plot_view.dataset_artist.get_offsets()) == 3
    first = window.add_current_formula()
    window.variable_inputs["a"].setValue(3)
    assert window.comparison.mse == pytest.approx(5 / 3)
    assert first.environment["a"] == 2
    window.add_current_formula()
    assert len(window.formulas) == 2
    saved = window.session_data()
    window.clear_dataset()
    assert window.dataset is None and window.comparison is None
    window.restore_session(saved)
    assert len(window.formulas) == 2 and window.dataset.x.size == 3
    window.load_formula(0)
    assert window.variable_inputs["a"].value() == 2
    assert window.comparison.mse == 0
    for broken in [{**saved, "dataset": {"x": [0], "y": [float("nan")]}}, {**saved, "formulas": [{}]}]:
        with pytest.raises(ValueError): window.restore_session(broken)
    assert window.comparison.mse == 0


def test_csv_export_actions_write_real_files(window, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QFileDialog
    from expression_lab.csv_data import Dataset
    import csv
    window.dataset = Dataset.create([0, 1], [0, 2])
    window.expression.setText("2*x")
    window.build_expression()
    path = tmp_path / "export.csv"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args, **kwargs: (str(path), "CSV (*.csv)"))
    window.export_formulas()
    with path.open(encoding="utf-8-sig", newline="") as stream: rows = list(csv.DictReader(stream))
    assert rows[0]["formula"] == "2*x" and rows[0]["mse"] == "0"
    window.export_comparison()
    with path.open(encoding="utf-8-sig", newline="") as stream: rows = list(csv.DictReader(stream))
    assert len(rows) == 2 and rows[1]["error"] == "0"


def test_csv_import_resolves_pending_editor_before_comparing(window, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QFileDialog
    path = tmp_path / "datos.csv"
    path.write_text("x,y\n0,0\n1,1\n", encoding="utf-8")
    window.expression.setText("x")
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *args, **kwargs: (str(path), "CSV (*.csv)"))
    window.import_csv()
    assert window.root.value == "x"
    assert window.comparison.mse == 0


def wait_until(app, predicate, seconds=12):
    import time
    end = time.monotonic() + seconds
    while not predicate() and time.monotonic() < end:
        app.processEvents()
        QTest.qWait(20)
    assert predicate(), "La operación no terminó dentro del tiempo esperado"


def test_navigation_exposes_data_and_evolution_without_options(window, app):
    assert [window.navigation.tabText(i) for i in range(3)] == ["Explorar", "Datos y fórmulas", "Evolución"]
    window.navigation.setCurrentIndex(1)
    assert window.data_panel.isVisible() and window.data_plot.isVisible()
    assert not window.options_button.isVisible()
    window.data_panel.tabs.setCurrentIndex(1)
    assert window.data_panel.formula_list.isVisible()
    window.navigation.setCurrentIndex(2)
    assert window.evolution_panel.start_button.isVisible()
    assert not window.input_panel.isVisible()
    window.navigation.setCurrentIndex(0)
    assert window.input_panel.isVisible()


def test_evolution_updates_elite_points_every_generation_and_applies_result(window, app):
    import numpy as np
    from expression_lab.csv_data import Dataset, predict_dataset
    from expression_lab.engine import DomainPolicy
    panel = window.evolution_panel
    window.adopt_dataset(Dataset.create([-2, -1, 0, 1, 2], [-3, -1, 1, 3, 5]))
    window.navigation.setCurrentIndex(2)
    panel.population.setValue(12)
    panel.generations.setValue(3)
    panel.start()
    assert not window.input_panel.isEnabled()
    shown = []
    def observe(generation):
        shown.append(generation.index)
        assert panel.previewed.id == generation.best.id
        expected = predict_dataset(generation.best.root, panel.dataset, {}, "x", DomainPolicy(panel.config.protected))
        offsets = panel.plot.axes.collections[-1].get_offsets()
        assert len(offsets) == panel.dataset.x.size
        assert np.allclose(offsets[:, 1], expected)
    panel.worker.generation_ready.connect(observe)
    wait_until(app, lambda: panel.worker is None)
    assert shown == [0, 1, 2, 3]
    assert panel.history_table.rowCount() == 4
    assert panel.population_table.rowCount() == 12
    assert panel.progress.value() == 3
    assert panel.apply_button.isEnabled()
    source = panel.latest.best.expression
    panel.apply_best()
    assert window.expression.text() == source
    assert window.formulas[-1].expression == source
    assert window.navigation.currentIndex() == 1
    assert window.input_panel.isEnabled()


def test_pause_stop_and_close_leave_no_background_thread(window, app):
    from expression_lab.csv_data import Dataset
    panel = window.evolution_panel
    window.adopt_dataset(Dataset.create([0, 1, 2], [1, 3, 5]))
    window.navigation.setCurrentIndex(2)
    panel.population.setValue(12)
    panel.generations.setValue(100)
    panel.start()
    wait_until(app, lambda: panel.latest is not None)
    panel.pause_button.setChecked(True)
    QTest.qWait(100)
    app.processEvents()
    index = panel.latest.index
    QTest.qWait(150)
    app.processEvents()
    assert panel.latest.index == index
    panel.history_table.selectRow(0)
    assert "generación 0" in panel.best_label.text()
    panel.pause_button.setChecked(False)
    panel.stop()
    wait_until(app, lambda: panel.worker is None)
    assert panel.latest.index < 100
    panel.start()
    window.close()
    wait_until(app, lambda: panel.worker is None and not window.isVisible())


def test_board_action_does_not_seed_known_answer_and_nmse_session_roundtrip(window):
    panel = window.evolution_panel
    panel.load_board()
    assert panel.dataset.x.size == window.dataset.x.size == 20001
    assert not hasattr(panel, "use_initial")
    assert window.data_panel.normalization.currentData() == "energy"
    saved = window.session_data()
    window.data_panel.normalization.setCurrentIndex(1)
    window.restore_session(saved)
    assert window.data_panel.normalization.currentData() == "energy"
    saved.pop("nmse_normalization")
    window.restore_session(saved)
    assert window.data_panel.normalization.currentData() == "variance"


def test_minimum_window_can_scroll_to_full_elite_tree_and_metrics(window, app):
    from expression_lab.csv_data import Dataset
    from expression_lab.evolution import EvolutionConfig, SymbolicRegressor
    panel = window.evolution_panel
    window.resize(980, 640)
    window.adopt_dataset(Dataset.create([-1, 0, 1], [-1, 1, 3]))
    window.navigation.setCurrentIndex(2)
    panel.config = EvolutionConfig(population=4, generations=1)
    SymbolicRegressor(panel.dataset, panel.config).run(panel.on_generation)
    panel.tree_section.setExpanded(True)
    app.processEvents()
    assert window.size().width() == 980 and window.size().height() == 640
    assert panel.workspace_scroll.verticalScrollBar().maximum() > 0
    assert panel.plot.height() >= 230
    panel.workspace_scroll.ensureWidgetVisible(panel.scores)
    app.processEvents()
    bottom = panel.scores.mapTo(panel.workspace_scroll.viewport(), panel.scores.rect().bottomRight())
    assert bottom.y() <= panel.workspace_scroll.viewport().height()
    assert panel.tree.height() == 200


def test_dark_system_palette_keeps_labels_and_selected_values_readable(app):
    from PySide6.QtGui import QPalette, QColor
    previous = app.palette()
    dark = QPalette(previous)
    for role in (QPalette.ColorRole.Window, QPalette.ColorRole.Base, QPalette.ColorRole.Button):
        dark.setColor(role, QColor("#202020"))
    for role in (QPalette.ColorRole.Text, QPalette.ColorRole.WindowText, QPalette.ColorRole.HighlightedText):
        dark.setColor(role, QColor("#ffffff"))
    app.setPalette(dark)
    instance = None
    try:
        instance = MainWindow()
        instance.navigation.setCurrentIndex(2)
        instance.show()
        app.processEvents()
        panel = instance.evolution_panel
        from PySide6.QtCore import QPoint
        origin = panel.best_label.mapTo(instance, QPoint(0, 0))
        ratio = instance.devicePixelRatioF()
        background = instance.grab().toImage().pixelColor(int(origin.x() * ratio), int(origin.y() * ratio))
        assert background.lightness() > 220
        assert panel.best_label.palette().color(QPalette.ColorRole.WindowText).lightness() < 100
        field_palette = panel.generations.lineEdit().palette()
        assert field_palette.color(QPalette.ColorRole.Highlight).lightness() > 180
        assert field_palette.color(QPalette.ColorRole.HighlightedText).lightness() < 120
        assert panel.config_scroll.widget().grab().toImage().pixelColor(0, 0).lightness() > 220
    finally:
        if instance is not None:
            instance.close()
            instance.deleteLater()
            QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        app.setPalette(previous)
        app.processEvents()


def test_dense_plot_preserves_all_points_and_legend_avoids_data(window, app):
    from expression_lab.csv_data import board_dataset, BOARD_EXPRESSION
    from expression_lab.evolution import EvolutionConfig, SymbolicRegressor, Generation
    from expression_lab.engine import parse_expression
    data = board_dataset()
    window.adopt_dataset(data)
    window.navigation.setCurrentIndex(2)
    panel = window.evolution_panel
    panel.config = EvolutionConfig()
    engine = SymbolicRegressor(data, panel.config)
    item = engine.evaluate(engine.individual(parse_expression(BOARD_EXPRESSION), "Prueba visual"))
    panel.on_generation(Generation(0, (item,), 1))
    app.processEvents()
    plot = panel.plot
    plot.canvas.draw()
    predicted = plot.axes.collections[-1]
    assert len(plot.dataset_artist.get_offsets()) == len(predicted.get_offsets()) == 20001
    assert plot.dataset_artist.get_sizes()[0] <= 2
    assert plot.dataset_artist.get_linewidths()[0] == 0
    assert plot.dataset_artist.get_alpha() <= .3
    assert predicted.get_zorder() > plot.dataset_artist.get_zorder()
    assert plot.toolbar.isVisible()
    assert [text.get_text() for text in plot.figure.legends[0].get_texts()] == ["Élite", "Puntos objetivo"]
    legend_bounds = plot.figure.legends[0].get_window_extent(plot.canvas.get_renderer())
    assert not legend_bounds.overlaps(plot.axes.get_window_extent())
    panel.on_generation(Generation(1, (item,), 1))
    assert len(plot.figure.legends) == 1


def test_evolution_formula_editor_generates_objective_points_without_csv(window, app):
    import numpy as np
    panel = window.evolution_panel
    window.navigation.setCurrentIndex(2)
    assert panel.formula_input.isVisible()
    assert panel.formula_source == "" and not hasattr(panel, "use_initial")
    panel.target_xmin.setValue(-2)
    panel.target_xmax.setValue(2)
    panel.target_step.setValue(1)
    panel.formula_input.setFocus()
    QTest.keyClicks(panel.formula_input, "y = x^2 + 1")
    QTest.keyClick(panel.formula_input, Qt.Key.Key_Return)
    assert window.dataset is panel.dataset
    assert np.array_equal(panel.dataset.x, [-2, -1, 0, 1, 2])
    assert np.array_equal(panel.dataset.y, [5, 2, 1, 2, 5])
    assert panel.plot.root is None and not panel.tree.items_by_id
    assert len(panel.plot.dataset_artist.get_offsets()) == 5
    assert panel.worker is None and not panel.history
    assert panel.formula_error.isHidden()
    window.navigation.setCurrentIndex(0)
    window.expression.setText("x+4")
    window.build_expression()
    window.navigation.setCurrentIndex(2)
    assert panel.formula_source == "y = x^2 + 1"
    QTest.mouseClick(panel.copy_button, Qt.MouseButton.LeftButton)
    assert panel.formula_source == "x+4"
    assert panel.generate_points()
    assert np.array_equal(panel.dataset.y, [2, 3, 4, 5, 6])


def test_evolution_learns_generated_points_without_seeding_target_function(window, app):
    import numpy as np
    panel = window.evolution_panel
    window.navigation.setCurrentIndex(2)
    panel.set_formula("f(x) = 2.718*x+1.414")
    panel.target_xmin.setValue(-2)
    panel.target_xmax.setValue(2)
    panel.target_step.setValue(1)
    panel.population.setValue(6)
    panel.generations.setValue(1)
    assert panel.generate_points()
    target_data = panel.dataset
    panel.start()
    assert panel.worker is not None
    assert panel.worker.initial is None
    assert np.allclose(panel.worker.dataset.y, 2.718 * target_data.x + 1.414)
    assert not panel.formula_box.isEnabled()
    wait_until(app, lambda: panel.worker is None)
    assert panel.formula_box.isEnabled()
    assert panel.history[0].best.origin == "Aleatorio"
    assert len(panel.history) == 2
    latest, history_size = panel.latest, len(panel.history)
    panel.set_formula("x+1")
    panel.start()
    assert panel.worker is None and "Generar puntos" in panel.formula_error.text()
    assert panel.latest is latest and len(panel.history) == history_size
    assert panel.dataset is target_data
    assert panel.generate_points()
    assert not panel.history and panel.latest is None


@pytest.mark.parametrize("source,message", [("x+", "esperaba"), ("a*x", "solo admite"),
                                            ("z=x", "Usa y"), ("1/x", "no se omiten")])
def test_invalid_target_function_preserves_existing_points(window, source, message):
    from expression_lab.csv_data import Dataset
    panel = window.evolution_panel
    window.adopt_dataset(Dataset.create([0, 1, 2], [0, 1, 4]))
    window.navigation.setCurrentIndex(2)
    panel.set_formula(source)
    old_data = panel.dataset
    assert not panel.generate_points()
    assert panel.worker is None
    assert panel.dataset is old_data and window.dataset is old_data
    assert not panel.formula_error.isHidden()
    assert message.casefold() in panel.formula_error.text().casefold()
    assert panel.start_button.isEnabled()


def test_target_formula_is_independent_of_population_height_and_library(window):
    import numpy as np
    panel = window.evolution_panel
    window.navigation.setCurrentIndex(2)
    panel.set_formula("sqrt(x^2)")
    panel.target_xmin.setValue(-1)
    panel.target_xmax.setValue(1)
    panel.target_step.setValue(1)
    panel.height_limit.setValue(1)
    assert panel.generate_points()
    assert np.array_equal(panel.dataset.y, [1, 0, 1])
    assert panel.height_limit.value() == 1


def test_target_formula_draft_and_active_points_session_roundtrip(window):
    import numpy as np
    panel = window.evolution_panel
    window.navigation.setCurrentIndex(2)
    panel.set_formula("x+1")
    panel.target_xmin.setValue(-2)
    panel.target_xmax.setValue(2)
    panel.target_step.setValue(.5)
    assert panel.generate_points()
    saved = window.session_data()
    panel.set_formula("x+2")
    window.restore_session(saved)
    assert panel.formula_source == "x+1"
    assert panel.target_signature() == panel.active_formula_signature
    assert panel.target_xmin.value() == -2 and panel.target_step.value() == .5
    assert np.array_equal(panel.dataset.y, panel.dataset.x + 1)
    for field, broken in [("evolution_formula", []), ("evolution_step", 0), ("evolution_target_signature", [])]:
        with pytest.raises(ValueError): window.restore_session({**saved, field: broken})
    assert panel.formula_source == "x+1"
    panel.target_xmin.setValue(3)
    window.restore_session(window.session_data())
    assert panel.target_xmin.value() == 3
    assert panel.active_formula_signature != panel.target_signature()
    saved.pop("evolution_formula")
    saved.pop("evolution_target_signature")
    saved["evolution_use_formula"] = True  # Una sesión antigua nunca activa una semilla.
    window.restore_session(saved)
    assert panel.formula_source == "" and not hasattr(panel, "use_initial")
