"""Captura la interfaz real de Qt en dos tamaños para revisión visual."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QFontDatabase, QFont
from expression_lab.window import MainWindow
from expression_lab.csv_data import Dataset
from PySide6.QtTest import QTest
from PySide6.QtCore import QCoreApplication, QEvent
import numpy as np
import time

app = QApplication([])
app.setStyle("Fusion")
# El plugin offscreen de Qt en Windows no descubre las fuentes del sistema.
# Se registran para capturar los mismos textos que el backend nativo qwindows.
for filename in ["segoeui.ttf", "seguisb.ttf", "segoeuib.ttf", "consola.ttf", "consolab.ttf"]:
    font_path = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / filename
    if font_path.exists(): QFontDatabase.addApplicationFont(str(font_path))
app.setFont(QFont("Segoe UI", 10))
window = MainWindow()
directory = Path(__file__).resolve().parents[1] / ".impeccable" / "review"
directory.mkdir(parents=True, exist_ok=True)
def capture(name, width=1100, height=780):
    window.resize(width, height)
    window.show()
    app.processEvents()
    window.tree_view.fit_tree()
    app.processEvents()
    window.grab().save(str(directory / f"{name}.png"))
    print(f"{name}: {window.width()} x {window.height()}")

capture("desktop", 1450, 940)
capture("compact")
window.show_library()
window.operation_library.list.setCurrentRow(4)
capture("options-library")
window.show_options(window.graph_options_section)
capture("options-graph")
window.options_button.setChecked(False)
window.next_step()
capture("steps-compact")
window.steps_section.setExpanded(False)
window.show_library()
window.max_height.setValue(2)
capture("height-error-compact")
window.max_height.setValue(6)
window.expression.setText("2*x+1")
window.build_expression()
window.load_csv_path(Path(__file__).resolve().parents[1] / "datos_demo.csv")
capture("csv-desktop", 1450, 940)
capture("csv-compact")
window.add_current_formula()
window.expression.setText("x+1")
window.build_expression()
window.add_current_formula()
capture("formulas-compact")
window.navigation.setCurrentIndex(2)
capture("evolution-empty", 1100, 780)
evo = window.evolution_panel
evo.config_scroll.verticalScrollBar().setValue(evo.config_scroll.verticalScrollBar().maximum())
capture("evolution-operations")
evo.config_scroll.verticalScrollBar().setValue(0)
x = np.linspace(-3, 3, 61)
window.adopt_dataset(Dataset.create(x, 2*x+1, "Prueba lineal sintética"))
window.navigation.setCurrentIndex(2)
evo.population.setValue(45)
evo.generations.setValue(8)
evo.start()
deadline = time.monotonic() + 20
while evo.worker is not None and time.monotonic() < deadline:
    app.processEvents()
    QTest.qWait(20)
assert evo.worker is None
capture("evolution-desktop", 1450, 940)
evo.tree_section.setExpanded(True)
capture("evolution-tree", 1450, 940)
evo.tree_section.setExpanded(False)
evo.tabs.setCurrentIndex(1)
capture("evolution-population")
evo.tabs.setCurrentIndex(2)
capture("evolution-history")
capture("evolution-minimum", 980, 640)
evo.tree_section.setExpanded(True)
capture("evolution-minimum-tree", 980, 640)
app.processEvents()
evo.workspace_scroll.verticalScrollBar().setValue(evo.workspace_scroll.verticalScrollBar().maximum())
app.processEvents()
capture("evolution-minimum-tree-bottom", 980, 640)
evo.tree_section.setExpanded(False)
window.navigation.setCurrentIndex(1)
capture("data-minimum", 980, 640)
window.close()
window.deleteLater()
QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
app.processEvents()
