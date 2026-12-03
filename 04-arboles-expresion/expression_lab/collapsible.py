"""Sección desplegable nativa, utilizable con ratón y teclado."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QWidget, QVBoxLayout, QToolButton, QSizePolicy


class CollapsibleSection(QWidget):
    expandedChanged = Signal(bool)

    def __init__(self, title: str, expanded: bool = False):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.toggle = QToolButton()
        self.toggle.setObjectName("sectionToggle")
        self.toggle.setText(title)
        self.toggle.setAccessibleName(title)
        self.toggle.setCheckable(True)
        self.toggle.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.toggle.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.toggle.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        layout.addWidget(self.toggle)
        self.content = QWidget()
        self.content.setAccessibleName(title)
        self.content_layout = QVBoxLayout(self.content)
        self.content_layout.setContentsMargins(8, 10, 8, 12)
        self.content_layout.setSpacing(10)
        layout.addWidget(self.content)
        self.toggle.toggled.connect(self._update)
        self.setExpanded(expanded)

    def isExpanded(self):
        return self.toggle.isChecked()

    def setExpanded(self, expanded: bool):
        if self.toggle.isChecked() != expanded:
            self.toggle.setChecked(expanded)
        else:
            self._update(expanded)

    def _update(self, expanded):
        self.toggle.setArrowType(Qt.ArrowType.DownArrow if expanded else Qt.ArrowType.RightArrow)
        self.content.setVisible(expanded)
        self.content.updateGeometry()
        self.updateGeometry()
        self.expandedChanged.emit(expanded)
