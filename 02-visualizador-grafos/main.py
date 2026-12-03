"""Punto de entrada de la aplicación nativa."""
import sys

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QFont

from graph_explorer.window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setApplicationName("Graph Explorer")
    app.setOrganizationName("Graph Explorer")
    app.setFont(QFont("Segoe UI", 10))
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
