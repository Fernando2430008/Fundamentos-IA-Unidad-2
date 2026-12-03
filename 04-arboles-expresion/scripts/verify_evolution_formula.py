"""Capturas de función como fuente de puntos objetivo y de una búsqueda real."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_SCALE_FACTOR", "1.25")
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QFontDatabase, QFont
from PySide6.QtCore import QCoreApplication, QEvent
from PySide6.QtTest import QTest
from expression_lab.window import MainWindow

app = QApplication([])
app.setStyle("Fusion")
for filename in ("segoeui.ttf", "seguisb.ttf", "segoeuib.ttf", "consola.ttf"):
    QFontDatabase.addApplicationFont("C:/Windows/Fonts/" + filename)
app.setFont(QFont("Segoe UI", 10))
window = MainWindow()
window.navigation.setCurrentIndex(2)
panel = window.evolution_panel
directory = Path(__file__).resolve().parents[1] / ".impeccable/review"
directory.mkdir(parents=True, exist_ok=True)

def capture(name, width=980, height=640):
    window.resize(width, height)
    window.show()
    app.processEvents()
    panel.plot.canvas.draw()
    app.processEvents()
    window.grab().save(str(directory / (name + ".png")))
    print(name, window.width(), window.height(), "DPR", window.devicePixelRatioF())

panel.set_formula("y = x^2 + 1")
panel.target_xmin.setValue(-2)
panel.target_xmax.setValue(2)
panel.target_step.setValue(.1)
assert panel.generate_points()
capture("evolution-target-points", 1450, 760)
capture("evolution-target-compact")
panel.target_step.setValue(.000001)
assert not panel.generate_points()
capture("evolution-target-error")
panel.target_step.setValue(.1)
panel.set_formula("f(x) = 2*x+1")
assert panel.generate_points()
panel.population.setValue(45)
panel.generations.setValue(8)
panel.start()
assert panel.worker.initial is None
end = time.monotonic() + 15
while panel.worker is not None and time.monotonic() < end:
    app.processEvents()
    QTest.qWait(20)
assert panel.worker is None
assert all(item.origin != "Semilla explícita" for item in panel.history[0].population)
capture("evolution-target-result", 1450, 760)
panel.tabs.setCurrentIndex(1)
capture("evolution-target-population")
window.close()
window.deleteLater()
QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
app.processEvents()
