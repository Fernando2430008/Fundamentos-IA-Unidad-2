from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import QGraphicsItem, QGraphicsObject, QGraphicsScene, QGraphicsView

from .algorithms import Run, Step, number
from .geometry import RADIUS, bounds, edge_points
from .model import Edge, Graph, Node

BACKGROUND = "#fcfbfd"
EDGE_COLOR = "#847486"


class NodeItem(QGraphicsObject):
    def __init__(self, node: Node, view: GraphView):
        super().__init__()
        self.node, self.view = node, view
        self.color, self.outline = "#ffffff", "#8b768b"
        self._press_position = None
        self.annotation = ""
        self.setFlags(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable |
                      QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges)
        self.setPos(node.x, node.y)
        self.setZValue(10)
        self.setToolTip(f"Nodo {node.id}\nSeleccionar · arrastrar en el editor")

    def boundingRect(self):
        return QRectF(-43, -25, 86, 68)

    def shape(self):
        path = QPainterPath()
        path.addEllipse(QRectF(-RADIUS, -RADIUS, 2 * RADIUS, 2 * RADIUS))
        return path

    def paint(self, painter, option, widget=None):
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor(self.outline), 2.0))
        painter.setBrush(QColor(self.color))
        painter.drawEllipse(QRectF(-RADIUS, -RADIUS, 2 * RADIUS, 2 * RADIUS))
        painter.setPen(QColor("#332430"))
        font = QFont("Segoe UI", 10)
        font.setBold(True)
        if len(self.node.id) > 3:
            font.setPointSize(7)
        painter.setFont(font)
        painter.drawText(QRectF(-37, -12, 74, 27), Qt.AlignmentFlag.AlignCenter, self.node.id)
        if self.isSelected():
            painter.setPen(QPen(QColor("#387c91"), 2, Qt.PenStyle.DashLine))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(QRectF(-24, -24, 48, 48))
        if self.annotation:
            painter.setFont(QFont("Segoe UI", 8))
            painter.setPen(QColor("#596574"))
            painter.drawText(QRectF(-42, 20, 84, 21), Qt.AlignmentFlag.AlignCenter, self.annotation)

    def itemChange(self, change, value):
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged:
            self.node.x, self.node.y = self.pos().x(), self.pos().y()
            self.view.refresh_edges()
        return super().itemChange(change, value)

    def mousePressEvent(self, event):
        self._press_position = self.pos()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        super().mouseReleaseEvent(event)
        if self.view.editable and self._press_position is not None and self.pos() != self._press_position:
            self.view.node_moved.emit(self.node.id)
        self._press_position = None


class EdgeItem(QGraphicsObject):
    def __init__(self, edge: Edge, view: GraphView):
        super().__init__()
        self.edge, self.view = edge, view
        self.color, self.width = EDGE_COLOR, 2.0
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable)
        self.setZValue(1)
        self.path = QPainterPath()
        self.refresh()
        self.setToolTip(f"{edge.source} → {edge.target}\nPeso mostrado: {number(self.displayed_weight)}")

    @property
    def displayed_weight(self):
        return abs(self.edge.weight) if self.view.positive else self.edge.weight

    def refresh(self):
        self.prepareGeometryChange()
        start, controls, end, label, arrow = edge_points(self.view.graph, self.edge)
        self.path = QPainterPath(QPointF(*start))
        self.path.cubicTo(QPointF(*controls[0]), QPointF(*controls[1]), QPointF(*end))
        self.label, self.arrow = QPointF(*label), QPolygonF([QPointF(*p) for p in arrow])
        self.update()

    def boundingRect(self):
        width = max(24, len(number(self.edge.weight)) * 9 + 10)
        return self.path.boundingRect().united(QRectF(self.label.x() - width / 2, self.label.y() - 12, width, 24)).adjusted(-5, -5, 5, 5)

    def shape(self):
        from PySide6.QtGui import QPainterPathStroker
        stroker = QPainterPathStroker()
        stroker.setWidth(15)
        result = stroker.createStroke(self.path)
        width = max(24, len(number(self.edge.weight)) * 9 + 10)
        result.addRect(QRectF(self.label.x() - width / 2, self.label.y() - 12, width, 24))
        return result

    def paint(self, painter, option, widget=None):
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        color = QColor("#387c91" if self.isSelected() else self.color)
        painter.setPen(QPen(color, self.width + (1 if self.isSelected() else 0)))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(self.path)
        painter.setBrush(color)
        painter.drawPolygon(self.arrow)
        weight = self.displayed_weight
        text = number(weight).replace("-", "−", 1) if weight < 0 else number(weight)
        font = QFont("Segoe UI", 11 if weight < 0 else 10)
        font.setBold(weight < 0)
        painter.setFont(font)
        width = max(24, painter.fontMetrics().horizontalAdvance(text) + 10)
        rect = QRectF(self.label.x() - width / 2, self.label.y() - 12, width, 24)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(BACKGROUND))
        painter.drawRoundedRect(rect, 4, 4)
        painter.setPen(QColor("#a32343" if weight < 0 else "#442c3b"))
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, text)


class GraphView(QGraphicsView):
    selection = Signal(str, str)
    node_moved = Signal(str)
    add_requested = Signal(float, float)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.graph = Graph([], [])
        self.editable = self.positive = False
        self.nodes, self.edges = {}, {}
        self.auto_fit = True
        scene = QGraphicsScene(self)
        self.setScene(scene)
        scene.selectionChanged.connect(self._selection)
        self.setBackgroundBrush(QColor(BACKGROUND))
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setFrameShape(QGraphicsView.Shape.NoFrame)
        self.setMinimumSize(400, 300)

    def set_graph(self, graph: Graph, editable=False, positive=False, preserve_view=False):
        transform = self.transform()
        center = self.mapToScene(self.viewport().rect().center())
        auto_fit = self.auto_fit
        self.nodes.clear()
        self.edges.clear()
        self.scene().clear()
        self.graph, self.editable, self.positive = graph, editable, positive
        for edge in graph.edges:
            item = EdgeItem(edge, self)
            self.scene().addItem(item)
            self.edges[edge.id] = item
        for node in graph.nodes:
            item = NodeItem(node, self)
            item.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, editable)
            self.scene().addItem(item)
            self.nodes[node.id] = item
        self.fit_graph()
        if preserve_view and not auto_fit:
            self.setTransform(transform)
            self.centerOn(center)
            self.auto_fit = False

    def fit_graph(self):
        self.auto_fit = True
        left, top, right, bottom = bounds(self.graph)
        rect = QRectF(left, top, right - left, bottom - top)
        self.setSceneRect(rect)
        self.fitInView(rect, Qt.AspectRatioMode.KeepAspectRatio)

    def refresh_edges(self):
        for item in self.edges.values():
            item.refresh()

    def _selection(self):
        selected = self.scene().selectedItems()
        if selected:
            item = selected[0]
            if isinstance(item, NodeItem):
                self.selection.emit("node", item.node.id)
            elif isinstance(item, EdgeItem):
                self.selection.emit("edge", item.edge.id)
        else:
            self.selection.emit("", "")

    def highlight(self, step: Step | None, run: Run | None = None, source=None, target=None):
        final = step and step.kind == "result" and run
        path_edges = set(run.path_edges) if final else set()
        path_nodes = set(run.path) if final else set()
        for edge_id, item in self.edges.items():
            item.color, item.width = EDGE_COLOR, 2.0
            if edge_id in path_edges:
                item.color, item.width = "#23876c", 5.0
            elif step and edge_id == step.edge_id:
                item.color, item.width = "#dc9235", 5.0
            item.update()
        for node_id, item in self.nodes.items():
            item.color, item.outline = "#ffffff", "#8b768b"
            if step and node_id in step.visited:
                item.color, item.outline = "#c4d8d1", "#6b9c88"
            if step and node_id in step.frontier:
                item.color, item.outline = "#b9d7ea", "#6e9cb7"
            if node_id in path_nodes or node_id == source:
                item.color, item.outline = "#8acbb4", "#23876c"
            if node_id == target:
                item.color, item.outline = "#b5b1e4", "#786ab2"
            if step and node_id in step.updated:
                item.color, item.outline = "#f3d68e", "#d5a23d"
            if step and node_id == step.current:
                item.color, item.outline = "#edb872", "#c78229"
            item.annotation = number(step.distances.get(node_id)) if step and not step.matrix else ""
            item.update()

    def wheelEvent(self, event):
        factor = 1.16 if event.angleDelta().y() > 0 else 1 / 1.16
        scale = self.transform().m11() * factor
        if 0.08 < scale < 5:
            self.auto_fit = False
            self.scale(factor, factor)
        event.accept()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.auto_fit:
            self.fit_graph()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and not self.itemAt(event.position().toPoint()):
            self.auto_fit = False
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event):
        if self.editable and not self.itemAt(event.position().toPoint()):
            point = self.mapToScene(event.position().toPoint())
            self.add_requested.emit(point.x(), point.y())
            event.accept()
        else:
            super().mouseDoubleClickEvent(event)
