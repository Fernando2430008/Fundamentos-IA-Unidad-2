"""Biblioteca nativa y selección de operaciones del generador."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QPushButton

from .operations import OPERATIONS, BY_KEY, DEFAULT_OPERATIONS
from .collapsible import CollapsibleSection


class OperationLibrary(QWidget):
    insert_requested = Signal(object)

    def __init__(self):
        super().__init__()
        self.setStyleSheet("background: white;")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(9)
        instruction = QLabel("Operaciones del generador")
        instruction.setObjectName("muted")
        instruction.setWordWrap(True)
        layout.addWidget(instruction)
        actions = QHBoxLayout()
        for title, enabled in [("Todas", True), ("Ninguna", False)]:
            action = QPushButton(title)
            action.clicked.connect(lambda checked=False, enable=enabled: self.set_selected([op.key for op in OPERATIONS] if enable else []))
            actions.addWidget(action)
        layout.addLayout(actions)
        self.list = QListWidget()
        self.list.setAccessibleName("Biblioteca de operaciones; usa Espacio para marcar y Enter para insertar")
        self.list.setMinimumHeight(110)
        self.list.setMaximumHeight(220)
        for operation in OPERATIONS:
            item = QListWidgetItem(operation.name)
            item.setData(Qt.ItemDataRole.UserRole, operation.key)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if operation.key in DEFAULT_OPERATIONS else Qt.CheckState.Unchecked)
            item.setToolTip(f"{operation.syntax}\nEjemplo: {operation.example}\n{operation.description}")
            self.list.addItem(item)
        self.list.currentItemChanged.connect(self.describe)
        self.list.itemActivated.connect(lambda item: self.insert_requested.emit(BY_KEY[item.data(Qt.ItemDataRole.UserRole)]))
        self.list.itemChanged.connect(self.update_count)
        layout.addWidget(self.list, 1)
        self.count = QLabel()
        self.count.setObjectName("muted")
        layout.addWidget(self.count)
        self.detail = QLabel()
        self.detail.setObjectName("muted")
        self.detail.setWordWrap(True)
        self.syntax_section = CollapsibleSection("Sintaxis y ejemplo")
        self.syntax_section.content_layout.addWidget(self.detail)
        layout.addWidget(self.syntax_section)
        insert = QPushButton("Insertar en la expresión")
        insert.clicked.connect(self.insert_current)
        layout.addWidget(insert)
        self.list.setCurrentRow(0)
        self.update_count()

    def selected_keys(self):
        return [self.list.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.list.count()) if self.list.item(i).checkState() == Qt.CheckState.Checked]

    def set_selected(self, keys):
        selected = set(keys)
        self.list.blockSignals(True)
        for index in range(self.list.count()):
            item = self.list.item(index)
            item.setCheckState(Qt.CheckState.Checked if item.data(Qt.ItemDataRole.UserRole) in selected else Qt.CheckState.Unchecked)
        self.list.blockSignals(False)
        self.update_count()

    def describe(self, item, previous=None):
        if item is None: return
        operation = BY_KEY[item.data(Qt.ItemDataRole.UserRole)]
        self.detail.setText(f"{operation.syntax}\nEjemplo: {operation.example}\n\n{operation.description}")

    def update_count(self, *args):
        self.count.setText(f"{len(self.selected_keys())} de {len(OPERATIONS)} para generar")

    def insert_current(self):
        item = self.list.currentItem()
        if item: self.insert_requested.emit(BY_KEY[item.data(Qt.ItemDataRole.UserRole)])
