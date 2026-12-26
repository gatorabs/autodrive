from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle

from src.presentation.ui.backend import Backend
from src.presentation.ui.frames import FrameProvider

QML_DIR = Path(__file__).resolve().parent / "qml"


def create_engine(manager):
    provider = FrameProvider()
    backend = Backend(manager, provider)
    engine = QQmlApplicationEngine()
    engine.addImageProvider("frames", provider)
    engine.rootContext().setContextProperty("backend", backend)
    engine.load(QUrl.fromLocalFile(str(QML_DIR / "Main.qml")))
    if not engine.rootObjects():
        raise RuntimeError("Não foi possível carregar a interface.")
    return engine, backend


def launch_application(manager) -> None:
    app = QGuiApplication.instance() or QGuiApplication(sys.argv)
    QQuickStyle.setStyle("Basic")
    engine, backend = create_engine(manager)
    app.aboutToQuit.connect(backend.cleanup)
    backend.start()
    app.exec()
    backend.cleanup()
    del engine
