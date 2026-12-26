from __future__ import annotations

import cv2
import numpy as np
from PySide6.QtCore import QRect, QSize, Qt, Signal
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import QLabel, QSizePolicy, QWidget

from src.presentation.ui.theme.tokens import Color, Radius, Size
from src.presentation.ui.widgets.card import Card


class _FrameSurface(QWidget):

    def __init__(self, text: str, parent: QWidget | None = None):
        super().__init__(parent)
        self._pixmap: QPixmap | None = None
        self._text = text
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self.setMinimumHeight(Size.VIDEO_MIN_HEIGHT)

    def sizeHint(self) -> QSize:
        return QSize(480, 270)

    def show_frame(self, pixmap: QPixmap) -> None:
        self._pixmap = pixmap
        self.update()

    def show_text(self, text: str) -> None:
        self._pixmap = None
        self._text = text
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        clip = QPainterPath()
        clip.addRoundedRect(self.rect(), Radius.SM, Radius.SM)
        painter.setClipPath(clip)
        painter.fillRect(self.rect(), QColor(Color.VIDEO_BG))
        if self._pixmap is None:
            painter.setPen(QColor(Color.MUTED))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, self._text)
            return
        size = self._pixmap.size().scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatio)
        target = QRect(0, 0, size.width(), size.height())
        target.moveCenter(self.rect().center())
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.drawPixmap(target, self._pixmap)


class VideoTile(Card):
    clicked = Signal()

    def __init__(self, title: str, placeholder: str, error_key: str, parent: QWidget | None = None):
        super().__init__(title, parent=parent)
        self.placeholder = placeholder
        self.error_key = error_key
        self._last_state: tuple | None = None
        self._dot_color = ""

        self.body_layout.setContentsMargins(6, 0, 6, 6)

        self.status_dot = QLabel(self.header)
        self.status_dot.setFixedSize(10, 10)
        self._set_dot(Color.SUBTLE)
        self.set_accessory(self.status_dot)

        self.surface = _FrameSurface(placeholder, self)
        self.body_layout.addWidget(self.surface, 1)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.position().toPoint()):
            self.clicked.emit()
        super().mouseReleaseEvent(event)

    def update_state(self, frame, *, webview: bool = False, safe_stop: bool = False, object_safe_stop: bool = False):
        state = (frame, webview, safe_stop, object_safe_stop)
        if not isinstance(frame, np.ndarray):
            if state == self._last_state:
                return
            self._last_state = state

        if webview:
            self._show_message("Showing in the browser (web view is on)", Color.WARNING)
        elif (self.error_key == "lane" and safe_stop) or (self.error_key == "object" and object_safe_stop):
            self._show_message("Video unavailable. Check the source in the Sources tab.", Color.DANGER)
        elif frame is None:
            self._show_message(self.placeholder, Color.SUBTLE)
        else:
            pixmap = self._to_pixmap(frame)
            if pixmap is None:
                self._show_message(self.placeholder, Color.DANGER)
                return
            self.surface.show_frame(pixmap)
            self._set_dot(Color.SUCCESS)

    def _show_message(self, text: str, dot: str) -> None:
        self.surface.show_text(text)
        self._set_dot(dot)

    def _set_dot(self, color: str) -> None:
        if color != self._dot_color:
            self._dot_color = color
            self.status_dot.setStyleSheet(f"background-color: {color}; border-radius: 5px;")

    @staticmethod
    def _to_pixmap(frame) -> QPixmap | None:
        try:
            if isinstance(frame, (bytes, bytearray)):
                image = QImage.fromData(frame)
                return None if image.isNull() else QPixmap.fromImage(image)
            if isinstance(frame, np.ndarray):
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                height, width, _ = rgb.shape
                stride = rgb.strides[0]
                image = QImage(rgb.data, width, height, stride, QImage.Format.Format_RGB888).copy()
                return QPixmap.fromImage(image)
        except (cv2.error, ValueError):
            return None
        return None
