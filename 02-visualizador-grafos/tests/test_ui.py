import os
import time
import pytest
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QAbstractAnimation, QPoint, Qt, QThread
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from graph_explorer.algorithms import execute
from graph_explorer.window import MainWindow

pytestmark = pytest.mark.usefixtures("qt_environment")


def test_navigation_editing_and_playback():
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.show()
    app.processEvents()
    run = execute(window.graph, "Dijkstra", "29", "70")
    window.calculated(run)
    QTest.mouseClick(window.next_btn, Qt.MouseButton.LeftButton)
    assert window.step_index == 1
    QTest.mouseClick(window.prev_btn, Qt.MouseButton.LeftButton)
    assert window.step_index == 0
    window.last_step()
    assert window.step_index == len(run.steps) - 1
    assert any(edge.width == 5 for edge in window.graph_view.edges.values())
    window.toggle_play()
    assert window.timer.isActive() and window.step_index == 0
    window.pause()
    QTest.mouseClick(window.nav[1], Qt.MouseButton.LeftButton)
    assert window.pages.currentIndex() == 1
    window.select_editor("node", "29")
    window.node_name.setText("inicio")
    window.node_x.setValue(100)
    window.apply_node()
    assert "inicio" in window.graph.ids
    assert window.graph.edges[0].source == "inicio"
    assert window.start.currentText() == "inicio"
    assert window.graph.nodes[0].x == 100
    assert window.run is None
    window.select_editor("edge", window.graph.edges[0].id)
    window.edge_weight.setValue(-3.5)
    window.apply_edge()
    assert window.graph.edges[0].weight == -3.5
    window.switch_page(2)
    assert "inicio" in window.export_context.text()
    window.dirty = False
    window.close()
    app.processEvents()


def test_floyd_matrices_and_worker():
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.algorithm.setCurrentText("Floyd-Warshall")
    window.calculate()
    for _ in range(300):
        app.processEvents()
        if window.run and not window.jobs:
            break
        QTest.qWait(10)
    assert window.run is not None and not window.jobs
    window.show_step(1)
    assert window.matrix_distance.rowCount() == 30
    assert window.matrix_routes.columnCount() == 30
    window.start.setCurrentText("70")
    assert window.run is None
    assert window.matrix_routes.columnCount() == 0
    window.close()
    app.processEvents()


def test_clicking_node_preserves_run_but_dragging_invalidates_it(qt_environment):
    app = qt_environment
    window = MainWindow()
    window.show()
    window.switch_page(1)
    window.set_reduce_motion(True)
    app.processEvents()
    run = execute(window.graph, "Dijkstra", "29", "70")
    window.calculated(run)
    view = window.edit_view
    item = view.nodes["29"]
    point = view.mapFromScene(item.pos())
    QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton, pos=point)
    assert not window.dirty and window.run is run
    QTest.mousePress(view.viewport(), Qt.MouseButton.LeftButton, pos=point)
    QTest.mouseMove(view.viewport(), point + QPoint(30, 20), delay=20)
    QTest.mouseRelease(view.viewport(), Qt.MouseButton.LeftButton, pos=point + QPoint(30, 20))
    assert window.dirty and window.run is None
    window.dirty = False
    window.close()


def test_algorithm_change_restores_original_negative_weights(qt_environment):
    window = MainWindow()
    window.algorithm.setCurrentText("Dijkstra")
    window.calculated(execute(window.graph, "Dijkstra", "29", "70"))
    assert all(edge.edge.weight >= 0 for edge in window.graph_view.edges.values())
    window.algorithm.setCurrentText("Bellman-Ford")
    assert sum(edge.edge.weight < 0 for edge in window.graph_view.edges.values()) == 8
    assert not window.graph_view.positive
    window.close()


def test_editing_preserves_small_decimal_weights(qt_environment):
    window = MainWindow()
    weight = 1.234567890123e-10
    window.graph.edges[0].weight = weight
    window.refresh_graph()
    window.select_editor("edge", window.graph.edges[0].id)
    window.apply_edge()
    assert window.graph.edges[0].weight == weight
    window.edge_weight.lineEdit().setText("2e-12")
    window.edge_weight.interpretText()
    window.apply_edge()
    assert window.graph.edges[0].weight == 2e-12
    window.dirty = False
    window.close()


def test_interrupted_transitions_and_reduced_motion(qt_environment):
    window = MainWindow()
    window.show()
    qt_environment.processEvents()
    window.set_reduce_motion(False)
    window.toggle_sidebar()
    QTest.qWait(40)
    window.toggle_sidebar()
    window.switch_page(1)
    window.switch_page(2)
    window.switch_page(0)
    window.visual_tabs.setCurrentIndex(1)
    window.visual_tabs.setCurrentIndex(3)
    QTest.qWait(280)
    assert window.sidebar.width() == 184 and not window.sidebar_collapsed
    assert window.pages.currentIndex() == 0 and window.visual_tabs.currentIndex() == 3
    assert window.pages._overlay is None and window.visual_tabs._overlay is None
    window.set_reduce_motion(True)
    window.toggle_sidebar()
    window.switch_page(1)
    assert window.sidebar.width() == 68
    assert all(btn.text() == "" and btn.accessibleName() for btn in window.nav)
    assert window.pages._overlay is None
    assert window.sidebar_animation.state() == QAbstractAnimation.State.Stopped
    window.close()


def test_manual_zoom_survives_sidebar_and_page_changes(qt_environment):
    window = MainWindow()
    window.set_reduce_motion(True)
    window.show()
    qt_environment.processEvents()
    window.graph_view.scale(1.5, 1.5)
    window.graph_view.auto_fit = False
    scale = window.graph_view.transform().m11()
    window.toggle_sidebar()
    qt_environment.processEvents()
    window.switch_page(2)
    window.switch_page(0)
    qt_environment.processEvents()
    assert window.graph_view.transform().m11() == pytest.approx(scale)
    window.close()


def test_worker_blocks_swapping_and_editor_until_finished(qt_environment):
    window = MainWindow()
    source, target = window.start.currentText(), window.end.currentText()
    callbacks_in_gui = []
    window._job(lambda: time.sleep(.08), lambda result: callbacks_in_gui.append(QThread.currentThread() == window.thread()))
    assert not window.swap_btn.isEnabled()
    window.swap_nodes()
    window.switch_page(1)
    assert window.pages.currentIndex() == 0
    assert (window.start.currentText(), window.end.currentText()) == (source, target)
    for _ in range(100):
        QTest.qWait(10)
        if not window.jobs:
            break
    assert not window.jobs and window.swap_btn.isEnabled()
    assert callbacks_in_gui == [True]
    window.close()


def test_failed_save_preserves_previous_path(qt_environment, monkeypatch, tmp_path):
    from PySide6.QtWidgets import QFileDialog
    from graph_explorer.model import Graph
    window = MainWindow()
    original = tmp_path / "original.json"
    window.path = original
    window.dirty = True
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args: (str(tmp_path / "new.json"), ""))
    monkeypatch.setattr(Graph, "save", lambda *args: (_ for _ in ()).throw(OSError("sin permiso")))
    monkeypatch.setattr(window, "error", lambda message: None)
    assert not window.save_graph() and window.path == original and window.dirty
    window.dirty = False
    window.close()


def test_unavailable_export_directory_reports_error(qt_environment, monkeypatch, tmp_path):
    from PySide6.QtWidgets import QFileDialog
    window = MainWindow()
    errors = []
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *args: str(tmp_path / "missing"))
    monkeypatch.setattr(window, "error", errors.append)
    window.export_reports()
    assert not window.jobs and len(errors) == 1
    assert "carpeta de reportes" in errors[0]
    window.close()


def test_export_page_generates_selected_reports_in_background(tmp_path, monkeypatch):
    from PySide6.QtWidgets import QFileDialog
    from graph_explorer.model import Edge, Graph, Node
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *args: str(tmp_path))
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.graph = Graph([Node("29", 0, 0), Node("7", 100, 100), Node("70", 250, 0)],
                         [Edge("29", "7", 5), Edge("7", "70", 3)])
    window.refresh_graph()
    window.switch_page(2)
    for name, checkbox in window.export_algorithms.items():
        checkbox.setChecked(name == "Dijkstra")
    window.export_reports()
    for _ in range(1500):
        app.processEvents()
        if not window.jobs:
            break
        QTest.qWait(10)
    assert not window.jobs
    assert len(list(tmp_path.glob("procesos_*/*.xlsx"))) == 1
    assert len(list(tmp_path.glob("procesos_*/*.pdf"))) == 1
    assert "2 archivos" in window.export_status.text()
    assert window.export_button.isEnabled()
    window.close()
    app.processEvents()
