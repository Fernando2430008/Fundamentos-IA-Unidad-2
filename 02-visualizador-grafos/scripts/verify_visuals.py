"""Genera evidencia de revisión local; no es parte de la interfaz de la aplicación."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtCore import QSettings
from PySide6.QtTest import QTest
import graph_explorer.window as window_module
from graph_explorer.algorithms import ALGORITHMS, execute
from graph_explorer.exporters import export_excel, export_pdf
from graph_explorer.model import default_graph
from graph_explorer.window import MainWindow


def main():
    output = Path("output/examples")
    output.mkdir(parents=True, exist_ok=True)
    temporary = Path("tmp/qa")
    temporary.mkdir(parents=True, exist_ok=True)
    app = QApplication([])
    for font in ("segoeui.ttf", "segoeuib.ttf", "segoeuii.ttf", "segoeuiz.ttf"):
        font_path = Path("C:/Windows/Fonts") / font
        if font_path.exists():
            QFontDatabase.addApplicationFont(str(font_path))
    app.setStyle("Fusion")
    app.setFont(QFont("Segoe UI", 10))
    settings = QSettings(str((temporary / "visual-settings.ini").resolve()), QSettings.Format.IniFormat)
    settings.clear()
    window_module.QSettings = lambda: settings
    window = MainWindow()
    window.set_reduce_motion(True)
    window.resize(1540, 920)
    window.show()
    QTest.qWait(130)
    window.graph_view.fit_graph()
    window.grab().save(str(temporary / "visualizar.png"))
    window.toggle_sidebar()
    app.processEvents()
    window.grab().save(str(temporary / "colapsado.png"))
    window.resize(1000, 720)
    app.processEvents()
    window.grab().save(str(temporary / "compacto.png"))
    window.resize(1540, 920)
    window.toggle_sidebar()
    app.processEvents()
    graph = default_graph()
    graph.save(output / "grafo_referencia.json")
    for algorithm in ALGORITHMS:
        run = execute(graph, algorithm, "29", "70")
        name = algorithm.lower().replace("*", "_estrella").replace("-", "_")
        if "--screens-only" not in sys.argv:
            export_excel(run, output / f"{name}.xlsx")
            export_pdf(run, output / f"{name}.pdf")
        print(f"{algorithm}: {len(run.steps)} pasos, costo={run.cost}", flush=True)
        window.algorithm.setCurrentText(algorithm)
        window.calculated(run)
        if algorithm == "Floyd-Warshall":
            window.show_step(8)
            window.visual_tabs.setCurrentIndex(1)
            app.processEvents()
            window.grab().save(str(temporary / "matrices.png"))
        else:
            window.show_step(next(i for i, s in enumerate(run.steps) if s.accepted))
            app.processEvents()
            window.grab().save(str(temporary / f"{name}.png"))
    window.switch_page(1)
    window.select_editor("edge", graph.edges[0].id)
    app.processEvents()
    window.edit_view.fit_graph()
    window.grab().save(str(temporary / "editor.png"))
    window.switch_page(2)
    app.processEvents()
    window.grab().save(str(temporary / "exportar.png"))
    window.close()


if __name__ == "__main__":
    main()
