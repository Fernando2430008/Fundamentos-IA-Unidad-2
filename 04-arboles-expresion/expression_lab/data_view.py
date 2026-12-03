"""Controles CSV que aparecen únicamente al desplegar su sección."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFormLayout, QListWidget, QComboBox, QTabWidget

from .collapsible import CollapsibleSection
from .engine import format_number


class DataPanel(QWidget):
    import_requested = Signal()
    clear_requested = Signal()
    add_requested = Signal()
    remove_requested = Signal(int)
    load_requested = Signal(int)
    export_requested = Signal()
    normalization_changed = Signal()

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        row = QHBoxLayout()
        load = QPushButton("Importar CSV")
        load.clicked.connect(self.import_requested.emit)
        row.addWidget(load)
        self.clear_button = QPushButton("Quitar datos")
        self.clear_button.clicked.connect(self.clear_requested.emit)
        row.addWidget(self.clear_button)
        layout.addLayout(row)
        self.dataset_info = QLabel("Primera columna: x. Segunda: y.")
        self.dataset_info.setObjectName("muted")
        self.dataset_info.setWordWrap(True)
        layout.addWidget(self.dataset_info)
        self.tabs = QTabWidget()
        self.tabs.setAccessibleName("Datos: métricas o fórmulas guardadas")
        layout.addWidget(self.tabs)
        self.metrics = QWidget()
        form = QFormLayout(self.metrics)
        form.setContentsMargins(0, 0, 0, 0)
        self.values = {}
        for metric in ("MSE", "NMSE", "RMSE", "R²"):
            value = QLabel("—")
            value.setAccessibleName(metric)
            value.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            form.addRow(metric, value)
            self.values[metric] = value
        self.normalization = QComboBox()
        self.normalization.addItem("Energía (pizarrón)", "energy")
        self.normalization.addItem("Varianza", "variance")
        self.normalization.setAccessibleName("Normalización de NMSE")
        self.normalization.currentIndexChanged.connect(self.normalization_changed.emit)
        form.addRow("NMSE", self.normalization)
        self.metric_note = QLabel("NMSE = Σ(error²) / Σ(y²)")
        self.metric_note.setWordWrap(True)
        self.metric_note.setObjectName("muted")
        form.addRow(self.metric_note)
        self.tabs.addTab(self.metrics, "Métricas")
        self.formulas_section = CollapsibleSection("Fórmulas guardadas")
        self.formula_list = QListWidget()
        self.formula_list.setAccessibleName("Fórmulas guardadas; Enter carga la seleccionada")
        self.formula_list.setMinimumHeight(75)
        self.formula_list.setMaximumHeight(150)
        self.formula_list.itemActivated.connect(lambda item: self.load_requested.emit(self.formula_list.row(item)))
        self.formulas_section.content_layout.addWidget(self.formula_list)
        actions = QHBoxLayout()
        add = QPushButton("Agregar actual")
        add.clicked.connect(self.add_requested.emit)
        actions.addWidget(add)
        remove = QPushButton("Quitar")
        remove.clicked.connect(lambda: self.remove_requested.emit(self.formula_list.currentRow()))
        actions.addWidget(remove)
        self.formulas_section.content_layout.addLayout(actions)
        export = QPushButton("Exportar fórmulas CSV")
        export.clicked.connect(self.export_requested.emit)
        self.formulas_section.content_layout.addWidget(export)
        self.formulas_section.setExpanded(True)
        self.formulas_section.toggle.hide()
        self.tabs.addTab(self.formulas_section, "Fórmulas")
        self.set_dataset(None)

    def set_dataset(self, dataset):
        self.clear_button.setVisible(dataset is not None)
        self.metrics.setVisible(dataset is not None)
        self.dataset_info.setText(f"{dataset.name}\n{dataset.x.size:,} puntos" if dataset is not None else "Primera columna: x. Segunda: y.")

    def set_comparison(self, score=None, error="", variable="x"):
        if score is None:
            for value in self.values.values(): value.setText("—")
        else:
            self.values["MSE"].setText(format_number(score.mse))
            self.values["RMSE"].setText(format_number(score.rmse))
            self.values["NMSE"].setText("No definida" if score.nmse is None else format_number(score.nmse))
            self.values["R²"].setText("No definido" if score.r2 is None else format_number(score.r2))
        detail = error or (score.note if score else "")
        norm = "Σ(error²) / Σ(y²)" if self.normalization.currentData() == "energy" else "MSE / varianza(y)"
        self.metric_note.setText(f"Diferencia: f({variable}) − y\nNMSE = {norm}" + ("\n" + detail if detail else ""))
        self.metric_note.setStyleSheet("color: #9b371c;" if error else "")

    def set_formulas(self, records):
        self.formula_list.clear()
        for record in records:
            self.formula_list.addItem(f"{record.name}: {record.expression}")
            item = self.formula_list.item(self.formula_list.count() - 1)
            item.setToolTip(f"{record.expression}\nParámetros: {record.environment}\nRaíces: {'absoluto' if record.protected else 'estricto'}")
        if records: self.formula_list.setCurrentRow(len(records) - 1)
