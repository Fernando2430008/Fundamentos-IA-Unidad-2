"""Regresión visual: Windows oscuro, nube densa y textos con escala 125 %."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_SCALE_FACTOR", "1.25")
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QFontDatabase, QFont, QPalette, QColor
from PySide6.QtCore import QCoreApplication, QEvent
from expression_lab.window import MainWindow
from expression_lab.csv_data import board_dataset
from expression_lab.engine import parse_expression
from expression_lab.evolution import EvolutionConfig, SymbolicRegressor, Generation

app = QApplication([])
app.setStyle("Fusion")
for name in ("segoeui.ttf", "seguisb.ttf", "segoeuib.ttf", "consola.ttf"):
    QFontDatabase.addApplicationFont("C:/Windows/Fonts/" + name)
app.setFont(QFont("Segoe UI", 10))
dark = QPalette()
for role in (QPalette.ColorRole.Window, QPalette.ColorRole.Base, QPalette.ColorRole.Button):
    dark.setColor(role, QColor("#202020"))
for role in (QPalette.ColorRole.Text, QPalette.ColorRole.WindowText, QPalette.ColorRole.HighlightedText):
    dark.setColor(role, QColor("#ffffff"))
app.setPalette(dark)
window = MainWindow()
window.adopt_dataset(board_dataset())
window.navigation.setCurrentIndex(2)
panel = window.evolution_panel
panel.config = EvolutionConfig()
# Expresión transcrita de la captura del usuario, solo para probar su dibujo.
source = "7.1776218 + cos(x)^3 + cos(sin(x^3))^1.1052853"
engine = SymbolicRegressor(panel.dataset, panel.config)
item = engine.evaluate(engine.individual(parse_expression(source, max_height=6), "Referencia visual"))
panel.on_generation(Generation(0, (item,), 1))
panel.state.setText("Comprobación visual con la expresión de la captura")
panel.generations.lineEdit().selectAll()
directory = Path(__file__).resolve().parents[1] / ".impeccable/review"
directory.mkdir(parents=True, exist_ok=True)

def capture(name, width, height):
    window.resize(width, height)
    window.show()
    app.processEvents()
    panel.plot.canvas.draw()
    app.processEvents()
    window.grab().save(str(directory / (name + ".png")))
    print(name, window.width(), window.height(), "DPR", window.devicePixelRatioF())

capture("text-points-user-125", 1450, 760)
capture("text-points-compact-125", 980, 640)
panel.plot.axes.set_xlim(-.8, .8)
capture("text-points-zoom-125", 1100, 780)
panel.tree_section.setExpanded(True)
app.processEvents()
panel.workspace_scroll.verticalScrollBar().setValue(panel.workspace_scroll.verticalScrollBar().maximum())
capture("text-points-tree-125", 980, 640)
window.close()
window.deleteLater()
QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
app.processEvents()
