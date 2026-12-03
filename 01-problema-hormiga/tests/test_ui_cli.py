"""Pruebas de CLI e interfaz gráfica Qt para el problema de la hormiga."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from ant_solver.cli import run_cli
from ant_solver.gui import AntWindow


def test_cli_runs_comparison_and_steps(capsys):
    exit_code = run_cli(["--preset", "terrenos_variables", "--algo", "all", "--steps"])
    assert exit_code == 0
    out = capsys.readouterr().out
    assert "BFS" in out
    assert "Dijkstra" in out
    assert "A*" in out
    assert "Traza paso a paso" in out


def test_cli_random_map(capsys):
    exit_code = run_cli(["--random", "--rows", "6", "--cols", "6", "--foods", "2", "--seed", "7", "--algo", "astar"])
    assert exit_code == 0
    out = capsys.readouterr().out
    assert "Mapa aleatorio" in out


def test_gui_window_comparison_and_playback():
    app = QApplication.instance() or QApplication([])
    win = AntWindow()
    try:
        assert win.compare_table.rowCount() == 3
        assert set(win.results.keys()) == {"BFS", "Dijkstra", "A*"}
        assert win.results["A*"].found

        # Cambiar algoritmo mostrado y mover slider paso a paso
        win.algo_combo.setCurrentText("Dijkstra")
        assert win.step_slider.maximum() == len(win.results["Dijkstra"].trace) - 1
        win._jump_to_step(0)
        assert win.canvas.current_step_index == 0
        win._step_delta(1)
        assert win.canvas.current_step_index == 1

        # Editar una celda como pasto y recalcular
        win.selected_brush = "grass"
        win._on_canvas_cell_activated(0, 1)
        win._run_comparison()
        assert win.results["A*"].found

        # Limpiar paredes/terrenos manteniendo S, G y alimentos
        win._on_clear_map()
        assert win.results["A*"].found
        app.processEvents()
    finally:
        win.close()
