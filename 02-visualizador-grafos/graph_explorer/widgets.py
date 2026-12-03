"""Small native widgets for restrained, interruptible interface transitions."""
from __future__ import annotations

import math
from pathlib import Path

from PySide6.QtCore import QEasingCurve, QPoint, QRect, QSize, Qt, QVariantAnimation
from PySide6.QtGui import QIcon, QPainter, QValidator
from PySide6.QtWidgets import (QDoubleSpinBox, QGraphicsOpacityEffect, QLabel, QSizePolicy,
                              QStackedWidget, QTabWidget)


def icon(name: str) -> QIcon:
    return QIcon(str(Path(__file__).parent / "assets" / f"{name}.svg"))


def system_reduces_motion() -> bool:
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop\WindowMetrics") as key:
            return str(winreg.QueryValueEx(key, "MinAnimate")[0]) == "0"
    except (ImportError, OSError):
        return False


class NumberSpinBox(QDoubleSpinBox):
    def textFromValue(self, value):
        return self.locale().toString(value, "g", 15)

    def validate(self, text, position):
        value, ok = self.locale().toDouble(text)
        if ok and math.isfinite(value) and self.minimum() <= value <= self.maximum():
            state = QValidator.State.Acceptable
        elif text.strip() in ("", "-", "+", ".", ",") or text.lower().endswith(("e", "e-", "e+")):
            state = QValidator.State.Intermediate
        else:
            state = QValidator.State.Invalid
        return state, text, position

    def valueFromText(self, text):
        value, ok = self.locale().toDouble(text)
        return value if ok and math.isfinite(value) else self.value()


class ElidedLabel(QLabel):
    """Keep the full, accessible text without expanding the window to fit it."""
    def __init__(self, text="", parent=None):
        super().__init__(text, parent)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.setMinimumWidth(0)
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setText(text)

    def setText(self, text):
        super().setText(text)
        self.setToolTip(text)
        self.setAccessibleName(text)

    def minimumSizeHint(self):
        return QSize(0, super().minimumSizeHint().height())

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setPen(self.palette().color(self.foregroundRole()))
        text = self.fontMetrics().elidedText(self.text(), Qt.TextElideMode.ElideRight, self.width())
        painter.drawText(self.rect(), Qt.AlignmentFlag.AlignVCenter, text)


class FadeMixin:
    motion_enabled = True
    _overlay = None
    _fade = None

    def stop_transition(self):
        if self._fade is not None:
            self._fade.stop()
            self._fade.deleteLater()
            self._fade = None
        if self._overlay is not None:
            self._overlay.hide()
            self._overlay.deleteLater()
            self._overlay = None

    def fade_snapshot(self, pixmap, rect):
        self.stop_transition()
        if not self.motion_enabled or not self.isVisible() or pixmap.isNull():
            return
        overlay = QLabel(self)
        overlay.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        overlay.setPixmap(pixmap)
        overlay.setGeometry(rect)
        effect = QGraphicsOpacityEffect(overlay)
        overlay.setGraphicsEffect(effect)
        overlay.show()
        overlay.raise_()
        animation = QVariantAnimation(self)
        animation.setDuration(180)
        animation.setStartValue(1.0)
        animation.setEndValue(0.0)
        animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        animation.valueChanged.connect(effect.setOpacity)
        animation.finished.connect(self.stop_transition)
        self._overlay, self._fade = overlay, animation
        animation.start()


class AnimatedStack(FadeMixin, QStackedWidget):
    def setCurrentIndex(self, index):
        if index == self.currentIndex():
            return
        snapshot = self.grab() if self.isVisible() and self.motion_enabled else None
        super().setCurrentIndex(index)
        if snapshot is not None:
            self.fade_snapshot(snapshot, self.rect())


class AnimatedTabs(FadeMixin, QTabWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._previous = -1
        self.currentChanged.connect(self._changed)

    def _changed(self, index):
        previous = self.widget(self._previous) if self._previous >= 0 else None
        current = self.widget(index)
        if previous is not None and current is not None and self.isVisible() and self.motion_enabled:
            snapshot = previous.grab()
            rect = QRect(current.mapTo(self, QPoint(0, 0)), current.size())
            self.fade_snapshot(snapshot, rect)
        self._previous = index
