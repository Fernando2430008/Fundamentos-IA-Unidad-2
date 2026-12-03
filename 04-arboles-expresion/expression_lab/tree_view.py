"""Lienzo Qt nativo para explorar árboles jerárquicos y radiales."""
from __future__ import annotations

import math
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QBrush
from PySide6.QtWidgets import QGraphicsView, QGraphicsScene, QGraphicsEllipseItem, QGraphicsItem

from .engine import Node, infix, traversal, tree_height


COLORS = {
    "operator": ("#e6edff", "#2445a5"),
    "function": ("#fff1d8", "#87510a"),
    "variable": ("#d9f1eb", "#146452"),
    "number": ("#ffffff", "#314252"),
    "constant": ("#f0e8fa", "#694099"),
}


class TreeNodeItem(QGraphicsEllipseItem):
    def __init__(self, node: Node, callback):
        super().__init__(-28, -28, 56, 56)
        self.node = node
        self.callback = callback
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsFocusable)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAcceptHoverEvents(True)
        self.setToolTip(f"Nodo {node.id}\n{infix(node)}\nHaz clic para inspeccionar")
        self.active = False
        self.visited = False
        self.setZValue(2)
        self.refresh()

    def refresh(self):
        background, foreground = COLORS[self.node.kind]
        self.setBrush(QBrush(QColor("#2445a5" if self.active else background)))
        self.setPen(QPen(QColor("#2445a5" if self.active or self.visited else "#c2ccd6"), 3 if self.active else 1.5))
        self.foreground = QColor("white" if self.active else foreground)
        self.update()

    def paint(self, painter, option, widget=None):
        super().paint(painter, option, widget)
        painter.setPen(self.foreground)
        label = self.node.label
        painter.setFont(QFont("Segoe UI", 12 if len(label) <= 4 else 9, QFont.Weight.DemiBold))
        painter.drawText(QRectF(-27, -24, 54, 48), Qt.AlignmentFlag.AlignCenter, label if len(label) < 9 else label[:6] + "…")
        if self.hasFocus():
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor("#2445a5"), 1.5, Qt.PenStyle.DashLine))
            painter.drawEllipse(QRectF(-32, -32, 64, 64))

    def mousePressEvent(self, event):
        self.callback(self.node)
        super().mousePressEvent(event)


class TreeView(QGraphicsView):
    node_clicked = Signal(object)

    def __init__(self):
        super().__init__()
        self.setScene(QGraphicsScene(self))
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setBackgroundBrush(QColor("#f8fafc"))
        self.setFrameShape(QGraphicsView.Shape.NoFrame)
        self.setMinimumSize(240, 200)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName("Árbol de expresión")
        self.setAccessibleDescription("Usa las flechas para recorrer los nodos en preorden. Inicio y Fin van al primero y último. Enter inspecciona el nodo.")
        self.items_by_id: dict[int, TreeNodeItem] = {}
        self.root = None
        self.radial = False

    def draw_tree(self, root: Node, radial: bool = False):
        self.root, self.radial = root, radial
        self.scene().clear()
        self.items_by_id.clear()
        positions: dict[int, tuple[float, float]] = {}
        widths: dict[int, int] = {}

        def measure(node):
            widths[node.id] = max(1, sum(measure(child) for child in node.children))
            return widths[node.id]

        measure(root)
        total = widths[root.id]
        if radial:
            # Más radio para muchos nodos: etiquetas separadas incluso en árboles anchos.
            radius_step = max(110, total * 68 / (2 * math.pi))
            def place(node, start, end, depth):
                angle = (start + end) / 2 - math.pi / 2
                positions[node.id] = (math.cos(angle) * depth * radius_step, math.sin(angle) * depth * radius_step)
                cursor = start
                for child in node.children:
                    span = (end - start) * widths[child.id] / widths[node.id]
                    place(child, cursor, cursor + span, depth + 1)
                    cursor += span
            place(root, 0, math.tau, 0)
        else:
            def place(node, left, depth):
                width = widths[node.id] * 84
                positions[node.id] = (left + width / 2, depth * 103)
                cursor = left
                for child in node.children:
                    place(child, cursor, depth + 1)
                    cursor += widths[child.id] * 84
            place(root, 0, 0)
        for node in traversal(root):
            x, y = positions[node.id]
            for child in node.children:
                cx, cy = positions[child.id]
                line = self.scene().addLine(x, y, cx, cy, QPen(QColor("#a4b3c3"), 1.7))
                line.setZValue(0)
            item = TreeNodeItem(node, self.node_clicked.emit)
            item.setPos(x, y)
            self.scene().addItem(item)
            self.items_by_id[node.id] = item
        self.scene().setSceneRect(self.scene().itemsBoundingRect().adjusted(-55, -55, 55, 55))
        self.fit_tree()

    def highlight(self, node_id: int | None, visited=()):
        seen = set(visited)
        for identifier, item in self.items_by_id.items():
            item.active = identifier == node_id
            item.visited = identifier in seen
            item.refresh()
        if node_id in self.items_by_id:
            self.ensureVisible(self.items_by_id[node_id], 35, 35)

    def fit_tree(self):
        if self.scene().items():
            self.fitInView(self.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)
            if self.transform().m11() > 1.25:
                self.resetTransform()
                self.scale(1.25, 1.25)

    def zoom(self, factor):
        current = self.transform().m11()
        if 0.08 < current * factor < 4:
            self.scale(factor, factor)

    def wheelEvent(self, event):
        self.zoom(1.15 if event.angleDelta().y() > 0 else 1 / 1.15)
        event.accept()

    def focusInEvent(self, event):
        super().focusInEvent(event)
        if self.root and not self.scene().focusItem():
            self.items_by_id[self.root.id].setFocus()
            if event.reason() != Qt.FocusReason.MouseFocusReason:
                self.node_clicked.emit(self.root)

    def keyPressEvent(self, event):
        keys = (Qt.Key.Key_Left, Qt.Key.Key_Right, Qt.Key.Key_Up, Qt.Key.Key_Down, Qt.Key.Key_Home, Qt.Key.Key_End, Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space)
        if self.root and event.key() in keys:
            nodes = traversal(self.root, "preorder")
            focused = self.scene().focusItem()
            current = next((i for i, n in enumerate(nodes) if focused and n.id == focused.node.id), 0)
            if event.key() in (Qt.Key.Key_Right, Qt.Key.Key_Down): current = min(current + 1, len(nodes) - 1)
            elif event.key() in (Qt.Key.Key_Left, Qt.Key.Key_Up): current = max(current - 1, 0)
            elif event.key() == Qt.Key.Key_Home: current = 0
            elif event.key() == Qt.Key.Key_End: current = len(nodes) - 1
            node = nodes[current]
            self.items_by_id[node.id].setFocus()
            self.node_clicked.emit(node)
            event.accept()
            return
        super().keyPressEvent(event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fit_tree()

    def export_png(self, path: str):
        from PySide6.QtGui import QImage
        rect = self.sceneRect()
        scale = min(2.0, 4096 / max(rect.width(), rect.height()))
        result = QImage(int(rect.width() * scale), int(rect.height() * scale), QImage.Format.Format_ARGB32)
        result.fill(QColor("#f8fafc"))
        painter = QPainter(result)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.scene().render(painter)
        painter.end()
        if not result.save(path):
            raise OSError("No se pudo guardar la imagen del árbol.")
