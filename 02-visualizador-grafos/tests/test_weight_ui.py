"""Regressions for the signs shown, executed, and passed to report exporters."""
import time

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QFileDialog, QMessageBox

from graph_explorer.model import Edge, Graph, Node
from graph_explorer.window import MainWindow

pytestmark = pytest.mark.usefixtures("qt_environment")

REFERENCE_NEGATIVES = {
    ("11", "21"): -2,
    ("11", "24"): -7,
    ("6", "9"): -7,
    ("9", "10"): -3,
    ("5", "20"): -2,
    ("3", "69"): -6,
    ("23", "16"): -11,
    ("666", "13"): -777,
}


def negative_weights(graph):
    return {(edge.source, edge.target): edge.weight for edge in graph.edges if edge.weight < 0}


def displayed_reference_weights(window):
    return {(item.edge.source, item.edge.target): item.displayed_weight
            for item in window.graph_view.edges.values()
            if (item.edge.source, item.edge.target) in REFERENCE_NEGATIVES}


def wait_for_job(window):
    for _ in range(500):
        QTest.qWait(10)
        if not window.jobs:
            return
    pytest.fail("The background operation did not finish within five seconds.")


def choose_reference_route(window):
    # A single edge makes the expected cost and sign explicit.
    window.start.setCurrentText("6")
    window.end.setCurrentText("9")


def test_bellman_displays_and_executes_all_reference_negative_weights():
    window = MainWindow()
    choose_reference_route(window)
    assert negative_weights(window.graph) == REFERENCE_NEGATIVES
    assert displayed_reference_weights(window) == REFERENCE_NEGATIVES
    window.calculate()
    wait_for_job(window)
    assert window.run.cost == -7
    assert window.run.path == ["6", "9"]
    assert negative_weights(window.run.graph) == REFERENCE_NEGATIVES
    assert displayed_reference_weights(window) == REFERENCE_NEGATIVES
    assert window.run.converted == 0 and window.run.weight_mode == "original"
    window.close()


@pytest.mark.parametrize("algorithm", ["Dijkstra", "Floyd-Warshall", "A*"])
def test_switching_back_to_bellman_restores_signs_after_a_positive_run(algorithm):
    window = MainWindow()
    choose_reference_route(window)
    window.algorithm.setCurrentText(algorithm)
    assert window.use_absolute_weights
    assert displayed_reference_weights(window) == {pair: abs(value) for pair, value in REFERENCE_NEGATIVES.items()}
    item = next(item for item in window.graph_view.edges.values()
                if (item.edge.source, item.edge.target) == ("6", "9"))
    assert "7" in item.toolTip() and "-7" not in item.toolTip()
    window.calculate()
    wait_for_job(window)
    assert window.run.cost == 7 and window.run.converted == 8
    window.algorithm.setCurrentText("Bellman-Ford")
    assert not window.use_absolute_weights and window.run is None
    assert displayed_reference_weights(window) == REFERENCE_NEGATIVES
    assert negative_weights(window.graph) == REFERENCE_NEGATIVES
    assert window.weight_warning.isHidden()
    window.close()


def test_weight_button_changes_effective_graph_without_editing_or_losing_override():
    window = MainWindow()
    choose_reference_route(window)
    QTest.mouseClick(window.weight_toggle_btn, Qt.MouseButton.LeftButton)
    assert window.use_absolute_weights and not window.dirty
    # Route changes must not silently reset the user's explicit choice.
    window.start.setCurrentText("3")
    window.end.setCurrentText("69")
    assert window.use_absolute_weights
    choose_reference_route(window)
    window.calculate()
    wait_for_job(window)
    assert window.run.cost == 7 and window.run.weight_mode == "absolute"
    assert negative_weights(window.run.original_graph) == REFERENCE_NEGATIVES
    assert negative_weights(window.graph) == REFERENCE_NEGATIVES
    assert negative_weights(window.edit_view.graph) == REFERENCE_NEGATIVES
    QTest.mouseClick(window.weight_toggle_btn, Qt.MouseButton.LeftButton)
    assert window.run is None and not window.use_absolute_weights
    assert displayed_reference_weights(window) == REFERENCE_NEGATIVES
    window.close()


@pytest.mark.parametrize("algorithm", ["Dijkstra", "A*"])
def test_unsupported_original_weights_warn_and_block_execution(algorithm, monkeypatch):
    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda parent, title, message: warnings.append(message))
    window = MainWindow()
    window.algorithm.setCurrentText(algorithm)
    assert not window.weight_warning.isHidden() and window.compute_btn.isEnabled()
    QTest.mouseClick(window.weight_toggle_btn, Qt.MouseButton.LeftButton)
    assert warnings and not window.use_absolute_weights
    assert not window.compute_btn.isEnabled()
    assert displayed_reference_weights(window) == REFERENCE_NEGATIVES
    window.calculate()  # Calling the slot directly must also be safe.
    assert window.run is None and not window.jobs
    QTest.mouseClick(window.weight_toggle_btn, Qt.MouseButton.LeftButton)
    assert window.use_absolute_weights and window.compute_btn.isEnabled()
    window.close()


def test_running_job_locks_weight_selection_until_finished():
    window = MainWindow()
    window._job(lambda: time.sleep(.06), lambda result: None)
    assert not window.weight_toggle_btn.isEnabled()
    assert not window.export_weight_mode.isEnabled()
    window.toggle_weights()
    assert not window.use_absolute_weights
    wait_for_job(window)
    assert window.weight_toggle_btn.isEnabled() and window.export_weight_mode.isEnabled()
    window.close()


@pytest.mark.parametrize("mode, algorithms, expected", [
    ("auto", ("Bellman-Ford", "Dijkstra", "Floyd-Warshall"),
     {"Bellman-Ford": (-7, "original"), "Dijkstra": (7, "absolute"), "Floyd-Warshall": (7, "absolute")}),
    ("absolute", ("Bellman-Ford", "Dijkstra", "Floyd-Warshall"),
     {"Bellman-Ford": (7, "absolute"), "Dijkstra": (7, "absolute"), "Floyd-Warshall": (7, "absolute")}),
    ("original", ("Bellman-Ford", "Floyd-Warshall"),
     {"Bellman-Ford": (-7, "original"), "Floyd-Warshall": (-7, "original")}),
])
def test_exports_receive_requested_weights_independently_of_current_preview(mode, algorithms, expected, tmp_path, monkeypatch):
    from graph_explorer import window as module
    captured = []

    def capture(run, destination):
        captured.append((destination.suffix, run.algorithm, run.cost, run.weight_mode,
                         run.graph.edges[0].weight, run.original_graph.edges[0].weight))
        destination.write_text("captured", encoding="utf-8")

    monkeypatch.setattr(module, "export_excel", capture)
    monkeypatch.setattr(module, "export_pdf", capture)
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *args: str(tmp_path))
    window = MainWindow()
    window.graph = Graph([Node("6", 0, 0), Node("9", 120, 0)], [Edge("6", "9", -7)])
    window.refresh_graph()
    choose_reference_route(window)
    window.toggle_weights()  # The preview's absolute override must not leak into exports.
    window.export_weight_mode.setCurrentIndex(window.export_weight_mode.findData(mode))
    for name, checkbox in window.export_algorithms.items():
        checkbox.setChecked(name in algorithms)
    window.export_reports()
    wait_for_job(window)
    assert len(captured) == len(algorithms) * 2
    assert {record[0] for record in captured} == {".pdf", ".xlsx"}
    for _, algorithm, cost, weight_mode, effective_weight, original_weight in captured:
        assert (cost, weight_mode) == expected[algorithm]
        assert effective_weight == cost and original_weight == -7
    assert window.graph.edges[0].weight == -7
    window.close()


@pytest.mark.parametrize("algorithm", ["Dijkstra", "A*"])
def test_incompatible_export_is_rejected_before_selecting_or_creating_directory(algorithm, tmp_path, monkeypatch):
    warnings, directory_requests = [], []
    monkeypatch.setattr(QMessageBox, "warning", lambda parent, title, message: warnings.append(message))
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *args: directory_requests.append(args) or str(tmp_path))
    window = MainWindow()
    window.export_weight_mode.setCurrentIndex(window.export_weight_mode.findData("original"))
    for name, checkbox in window.export_algorithms.items():
        checkbox.setChecked(name == algorithm)
    window.export_reports()
    assert warnings and not directory_requests and not window.jobs
    assert not list(tmp_path.glob("procesos_*"))
    window.close()
