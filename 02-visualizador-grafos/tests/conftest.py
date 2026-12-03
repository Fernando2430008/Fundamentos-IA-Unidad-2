import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(scope="session")
def qt_app():
    from PySide6.QtGui import QFont, QFontDatabase
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    for name in ("segoeui.ttf", "segoeuib.ttf", "segoeuii.ttf", "segoeuiz.ttf"):
        path = Path("C:/Windows/Fonts") / name
        if path.exists():
            QFontDatabase.addApplicationFont(str(path))
    app.setStyle("Fusion")
    app.setFont(QFont("Segoe UI", 10))
    yield app
    app.processEvents()


@pytest.fixture
def qt_environment(qt_app, tmp_path, monkeypatch):
    from PySide6.QtCore import QCoreApplication, QEvent, QSettings
    from graph_explorer import window
    monkeypatch.setattr(window, "QSettings", lambda: QSettings(str(tmp_path / "settings.ini"), QSettings.Format.IniFormat))
    yield qt_app
    # Destroy GUI objects in the GUI thread, before a later worker allocates
    # enough objects to trigger Python collection of old widget cycles.
    for widget in qt_app.topLevelWidgets():
        if isinstance(widget, window.MainWindow):
            widget.dirty = False
            widget.close()
            widget.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    qt_app.processEvents()
