from __future__ import annotations

from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget

from src.presentation.ui.theme.tokens import Color, Space, Type


class Metric(QFrame):

    def __init__(self, caption: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("Card")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(Space.MD, Space.SM, Space.MD, Space.SM)
        layout.setSpacing(0)

        title = QLabel(caption.upper(), self)
        title.setObjectName("SectionLabel")
        self._value = QLabel("-", self)
        self._detail = QLabel("", self)
        self._detail.setStyleSheet(f"color: {Color.MUTED};")
        for label in (title, self._value, self._detail):
            layout.addWidget(label)
        self._state: tuple | None = None
        self.set("-", "")

    def set(self, value: str, detail: str, color: str = Color.TEXT) -> None:
        state = (value, detail, color)
        if state == self._state:
            return
        self._state = state
        self._value.setText(value)
        self._value.setStyleSheet(f"font-size: {Type.DISPLAY}px; font-weight: 700; color: {color};")
        self._detail.setText(detail)
