from __future__ import annotations

import os
import threading
import time

from PySide6.QtCore import Property, QObject, Qt, QThread, QTimer, Signal, Slot
from PySide6.QtGui import QImage

from src.application.runtime.state import control_keys as keys
from src.bootstrap import (
    build_process_manager,
    create_initializer,
    create_runtime_state,
    terminate_runtime_processes,
)
from src.infrastructure.adapters.serial.serial_communicator import SerialCommunicator
from src.infrastructure.constants.path_constants import CALIBRATION_FILE, DEFAULTS_FILE, DEFAULT_UI_PATH
from src.infrastructure.data.repository.calibration_repository import default_settings_store
from src.infrastructure.hardware.process_monitor import get_active_python_processes
from src.infrastructure.vision.camera_discovery import detect_camera_indices
from src.infrastructure.vision.video_files import get_video_files_from_folder
from src.presentation.ui.settings_schema import GROUPS, OPTIONS

_FEEDS = {
    "road": keys.NORMAL_FRAME,
    "objects": keys.OBJECT_FRAME,
    "edges": keys.EDGES_FRAME,
    "top": keys.WARPED_ROI_FRAME,
    "manual": keys.TAB2_FRAME,
}
_PAGE_FEEDS = {"drive": ("road", "objects", "edges"), "manual": ("manual",), "settings": ("road", "top")}
_SIGNS = {"PLACA_PARE": "Placa de pare", "PLACA_DESVIO": "Placa de desvio", "PLACA_LOMBADA": "Lombada"}


class BootWorker(QObject):
    progress = Signal(int)
    finished = Signal(dict)
    failed = Signal(str)

    def __init__(self, initializer):
        super().__init__()
        self.initializer = initializer

    def run(self) -> None:
        try:
            flags = self.initializer.prepare_initial_flags(progress_callback=self.progress.emit)
        except Exception as exc:
            self.failed.emit(str(exc))
            return
        self.finished.emit(flags)


class Backend(QObject):
    frame = Signal(str, int)
    toast = Signal(str, str)
    bootChanged = Signal()
    telemetryChanged = Signal()
    settingsChanged = Signal()
    devicesChanged = Signal()
    manualChanged = Signal()
    processesChanged = Signal()
    _processesRead = Signal(list)

    def __init__(self, manager, provider, settings_store=default_settings_store):
        super().__init__()
        self.manager = manager
        self.provider = provider
        self.settings_store = settings_store
        self.shared_controls = None
        self.tk_controls = None
        self.shared_frames = None
        self.process_manager = None
        self.processes_running = []
        self.init_data: dict = {}
        self.calibration_data: dict = {}
        self._ready = False
        self._boot_progress = 0
        self._boot_error = ""
        self._gpu = ""
        self._page = "drive"
        self._manual = False
        self._last_manual = None
        self._telemetry: dict = {}
        self._devices: dict = {"sources": [], "ports": []}
        self._processes: list = []
        self._reading_processes = False
        self._last_frames: dict = {}
        self._frame_count: dict = {}
        self._max_lines = 0
        self._object_fps = 0.0
        self._rate_mark = (time.monotonic(), 0)
        self._pending: dict = {}
        self._cleaned_up = False
        self._boot_thread = None
        self._boot_worker = None

        self.process_timer = QTimer(self)
        self.process_timer.timeout.connect(self._tick_processes)
        self.frame_timer = QTimer(self)
        self.frame_timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.frame_timer.timeout.connect(self._tick_frames)
        self.persist_timer = QTimer(self)
        self.persist_timer.setSingleShot(True)
        self.persist_timer.timeout.connect(self._persist)
        self.system_timer = QTimer(self)
        self.system_timer.timeout.connect(self._read_processes)
        self._processesRead.connect(self._on_processes)

    def start(self) -> None:
        initializer, _, _ = create_initializer()
        self._boot_thread = QThread()
        self._boot_worker = BootWorker(initializer)
        self._boot_worker.moveToThread(self._boot_thread)
        self._boot_thread.started.connect(self._boot_worker.run)
        self._boot_worker.progress.connect(self._on_boot_progress)
        self._boot_worker.finished.connect(self._finish_boot)
        self._boot_worker.failed.connect(self._on_boot_failed)
        self._boot_thread.start()

    @Slot(int)
    def _on_boot_progress(self, value: int) -> None:
        self._boot_progress = value
        self.bootChanged.emit()

    @Slot(str)
    def _on_boot_failed(self, message: str) -> None:
        self._boot_error = message
        self.bootChanged.emit()

    @Slot(dict)
    def _finish_boot(self, user_flags: dict) -> None:
        self._boot_thread.quit()
        self._boot_thread.wait()
        controls, tk_controls, frames, flags = create_runtime_state(self.manager, user_flags)
        manager = build_process_manager(controls, frames, tk_controls, flags)
        manager.create_backend_processes()
        self.attach(controls, tk_controls, frames, manager, flags)

    def attach(self, controls, tk_controls, frames, process_manager, flags: dict) -> None:
        self.shared_controls, self.tk_controls, self.shared_frames = controls, tk_controls, frames
        self.process_manager = process_manager
        self.processes_running = process_manager.processes
        self.calibration_data = self.settings_store.load(CALIBRATION_FILE)
        self.init_data = self.settings_store.load(DEFAULT_UI_PATH) or {}
        self.init_data.update({k: flags[k] for k in (keys.LANE_SOURCE, keys.OBJECT_SOURCE, keys.LANE_SOURCE_TAB2) if k in flags})
        for groups in GROUPS.values():
            for _title, items in groups:
                for item in items:
                    key = item["key"]
                    if key in self.calibration_data:
                        self.tk_controls[key] = self.calibration_data[key]
        self._gpu = flags.get(keys.CUDA_DEVICE_NAME, "") if flags.get(keys.CUDA_AVAILABLE) else ""
        self._manual = bool(controls.manual_mode)
        self._scan_devices(flags.get(keys.DETECTED_CAMERAS, []))
        self._ready = True
        self.bootChanged.emit()
        self.settingsChanged.emit()
        self.manualChanged.emit()
        self.process_timer.start(250)
        self.frame_timer.start(33)

    def _tick_processes(self) -> None:
        if not self.shared_controls.is_running():
            self.cleanup()
            return
        manual = self.shared_controls.manual_mode
        _, self._last_manual = self.process_manager.handle_lane_object_processes(manual, self._last_manual)
        height = self.shared_controls.get(keys.MAX_HEIGHT)
        if isinstance(height, (int, float)) and height > 0 and height != self._max_lines:
            self._max_lines = height
            self.settingsChanged.emit()
        self._update_telemetry()

    def _update_telemetry(self) -> None:
        shared = self.shared_controls
        car = shared.car_info or {}
        detection = {} if self._manual else (self.shared_frames.get("DETECTION") or {})
        person = detection.get(keys.OBJECT_PERSON_DATA, 0) == 1
        light = detection.get(keys.TRAFFIC_LIGHT_DATA, 2)
        speed = int(car.get(keys.CAR_SPEED_DATA, 0) or 0)
        direction = int(car.get(keys.CAR_DIRECTION_DATA, 90) or 0)
        button = shared.emergency_stop == 1
        stopped = shared.ui_stop

        status, reason = "Autônomo", ""
        if self._manual:
            status = "Manual"
        if button:
            status, reason = "Parado", "Botão de segurança do carro"
        elif stopped:
            status, reason = "Parado", "Parada pela tela"
        elif shared.safe_stop:
            status, reason = "Parado", "Problema na câmera da pista"
        elif shared.object_safe_stop and not self._manual:
            status, reason = "Parado", "Problema na câmera de objetos"
        elif person:
            status, reason = "Parado", "Pessoa à frente"
        elif light == 0:
            reason = "Semáforo vermelho"
        elif light == 1:
            reason = "Semáforo amarelo"
        if status == "Parado":
            speed = 0

        timing = shared.get(keys.TIME_INFO) or {}
        now, count = time.monotonic(), self._frame_count.get("objects", 0)
        if now - self._rate_mark[0] >= 1.0:
            self._object_fps = (count - self._rate_mark[1]) / (now - self._rate_mark[0])
            self._rate_mark = (now, count)
        target = self.tk_controls.get(keys.DISTANCE)
        telemetry = {
            "status": status,
            "reason": reason,
            "stopped": stopped,
            "halted": button or stopped,
            "speed": speed,
            "direction": direction,
            "offset": 0.0 if self._manual else float(shared.get("LANE_OFFSET", 0.0) or 0.0),
            "person": person,
            "target": None if target is None else int(target),
            "light": int(light),
            "sign": _SIGNS.get(detection.get(keys.CUSTOM_OBJECT_LABEL, ""), ""),
            "laneMs": float(timing.get("total_processing_time", 0) or 0),
            "objectFps": int(round(self._object_fps)),
            "port": str(shared.sender_com or "") if shared.send_data else "",
            "gpu": self._gpu,
        }
        if telemetry != self._telemetry:
            self._telemetry = telemetry
            self.telemetryChanged.emit()

    def _tick_frames(self) -> None:
        for name in _PAGE_FEEDS.get(self._page, ()):
            data = self.shared_frames.get(_FEEDS[name])
            if data is None or data == self._last_frames.get(name):
                continue
            image = QImage.fromData(data)
            if image.isNull():
                continue
            self._last_frames[name] = data
            self.provider.images[name] = image
            self._frame_count[name] = self._frame_count.get(name, 0) + 1
            self.frame.emit(name, self._frame_count[name])

    @Property(bool, notify=bootChanged)
    def ready(self):
        return self._ready

    @Property(int, notify=bootChanged)
    def bootProgress(self):
        return self._boot_progress

    @Property(str, notify=bootChanged)
    def bootError(self):
        return self._boot_error

    @Property("QVariantMap", notify=telemetryChanged)
    def telemetry(self):
        return self._telemetry

    @Property(bool, notify=manualChanged)
    def manual(self):
        return self._manual

    @Property("QVariantMap", notify=devicesChanged)
    def devices(self):
        return self._devices

    @Property("QVariantList", notify=processesChanged)
    def processes(self):
        return self._processes

    @Property("QVariantMap", notify=settingsChanged)
    def settings(self):
        if not self.tk_controls:
            return {}
        result = {}
        for name, groups in GROUPS.items():
            result[name] = [{"title": title, "items": [self._describe(item) for item in items]} for title, items in groups]
        return result

    @Property("QVariantList", notify=settingsChanged)
    def options(self):
        if not self.tk_controls:
            return []
        return [{"key": key, "label": label, "value": bool(self.tk_controls.get(key, False))} for key, label in OPTIONS]

    def _describe(self, item: dict) -> dict:
        low, high, step = item["range"]
        if item["key"] == keys.LINES and self._max_lines:
            high = self._max_lines
        value = self.tk_controls.get(item["key"], low)
        return {
            "key": item["key"],
            "label": item["label"],
            "hint": item["hint"],
            "min": low,
            "max": high,
            "step": step,
            "value": float(value if value is not None else low),
        }

    @Slot(str)
    def setPage(self, page: str) -> None:
        self._page = page
        self._last_frames.clear()
        if page == "system":
            self._read_processes()
            self.system_timer.start(2000)
        else:
            self.system_timer.stop()

    @Slot(str, float)
    def setValue(self, key: str, value: float) -> None:
        step = next(
            (item["range"].step for groups in GROUPS.values() for _t, items in groups for item in items if item["key"] == key),
            1.0,
        )
        value = int(round(value)) if step >= 1 else round(value, 3)
        self.tk_controls[key] = value
        if key != keys.SIDE:
            self._pending[key] = value
            self.persist_timer.start(250)

    def _persist(self) -> None:
        if self._pending:
            self.settings_store.update(dict(self._pending), CALIBRATION_FILE)
            self._pending.clear()

    @Slot(str, bool)
    def setOption(self, key: str, value: bool) -> None:
        self.tk_controls[key] = value
        self.shared_controls[key] = value
        self.settingsChanged.emit()

    @Slot()
    def reloadSettings(self) -> None:
        self.settingsChanged.emit()

    @Slot()
    def saveDefaults(self) -> None:
        self.settings_store.update(self.tk_controls, DEFAULTS_FILE, only_existing_keys=True)
        self.toast.emit("Padrão salvo", "success")

    @Slot()
    def restoreDefaults(self) -> None:
        self.settings_store.load(DEFAULTS_FILE, update_target_if_exists=self.tk_controls)
        self.settings_store.update(self.tk_controls, CALIBRATION_FILE, only_existing_keys=True)
        self.settingsChanged.emit()
        self.toast.emit("Padrão restaurado", "success")

    @Slot(bool)
    def setManual(self, active: bool) -> None:
        if active:
            self._write_drive(self.shared_controls.car_info.get(keys.CAR_DIRECTION_DATA, 90), 0)
        self.tk_controls.manual_mode = active
        self.shared_controls.manual_mode = active
        self.shared_frames["DETECTION"] = {}
        self.settings_store.update({keys.MANUAL_MODE: active}, DEFAULT_UI_PATH)
        self._manual = active
        self.manualChanged.emit()

    def _write_drive(self, direction, speed) -> None:
        direction = max(0, min(int(round(direction)), 180))
        speed = max(0, min(int(round(speed)), 255))
        self.tk_controls[keys.MANUAL_DIRECTION] = direction
        self.tk_controls[keys.MANUAL_SPEED] = speed
        self.shared_controls.car_info = {keys.CAR_SPEED_DATA: speed, keys.CAR_DIRECTION_DATA: direction}

    def _halted(self) -> bool:
        return self.shared_controls.ui_stop or self.shared_controls.emergency_stop == 1

    @Slot(float, float)
    def drive(self, direction: float, speed: float) -> None:
        if self._manual:
            self._write_drive(direction, 0 if self._halted() else speed)
            self._update_telemetry()

    @Slot(bool)
    def setStopped(self, stopped: bool) -> None:
        self.shared_controls.ui_stop = stopped
        if self._manual:
            self._write_drive(self.shared_controls.car_info.get(keys.CAR_DIRECTION_DATA, 90), 0)
        self._update_telemetry()

    def _scan_devices(self, cameras) -> None:
        sources = [{"text": f"Câmera {c}", "value": str(c)} for c in cameras]
        sources += [{"text": os.path.basename(path), "value": path} for path in get_video_files_from_folder()]
        ports = SerialCommunicator.list_available_ports()
        self._devices = {
            "sources": sources,
            "ports": list(ports),
            "lane": str(self.init_data.get(keys.LANE_SOURCE, "")),
            "object": str(self.init_data.get(keys.OBJECT_SOURCE, "")),
            "manual": str(self.init_data.get(keys.LANE_SOURCE_TAB2, "")),
            "safety": str(self.shared_controls.security_com or ""),
            "sender": str(self.shared_controls.sender_com or ""),
        }
        self.devicesChanged.emit()

    @Slot()
    def refreshDevices(self) -> None:
        in_use = [int(v) for v in (self._devices.get(k, "") for k in ("lane", "object", "manual")) if v.isdigit()]
        found = detect_camera_indices(exclude_indices=in_use)
        self._scan_devices(sorted(set(found) | set(in_use)))
        self.toast.emit("Dispositivos atualizados", "success")

    @Slot(str, str)
    def applySources(self, lane: str, objects: str) -> None:
        self.tk_controls.lane_source = lane
        self.tk_controls.object_source = objects
        self.settings_store.update({keys.LANE_SOURCE: lane, keys.OBJECT_SOURCE: objects}, DEFAULT_UI_PATH)
        self.init_data.update({keys.LANE_SOURCE: lane, keys.OBJECT_SOURCE: objects})
        self._devices = {**self._devices, "lane": lane, "object": objects}
        self.devicesChanged.emit()
        self.toast.emit("Fontes aplicadas", "success")

    @Slot(str)
    def applyManualSource(self, source: str) -> None:
        self.tk_controls.lane_source_tab2 = source
        self.shared_controls[keys.LANE_SOURCE_TAB2] = source
        self.settings_store.update({keys.LANE_SOURCE_TAB2: source}, DEFAULT_UI_PATH)
        self.init_data[keys.LANE_SOURCE_TAB2] = source
        self._devices = {**self._devices, "manual": source}
        self.devicesChanged.emit()
        self.toast.emit("Câmera aplicada", "success")

    @Slot(str, str)
    def applyPorts(self, safety: str, sender: str) -> None:
        self.shared_controls.send_data = bool(sender) and sender in self._devices["ports"]
        self.shared_controls.sender_com = sender
        self.shared_controls.security_com = safety
        self.settings_store.update({keys.SENDER_COM: sender, keys.SECURITY_COM: safety}, DEFAULT_UI_PATH)
        self._devices = {**self._devices, "safety": safety, "sender": sender}
        self.devicesChanged.emit()
        self.toast.emit("Portas aplicadas", "success")

    def _read_processes(self) -> None:
        if self._reading_processes:
            return
        self._reading_processes = True
        threading.Thread(target=self._process_worker, daemon=True).start()

    def _process_worker(self) -> None:
        try:
            found = get_active_python_processes()["processes"]
        except Exception:
            found = []
        self._processesRead.emit(found)

    @Slot(list)
    def _on_processes(self, found: list) -> None:
        self._reading_processes = False
        self._processes = sorted(found, key=lambda p: -p["memory_mb"])
        self.processesChanged.emit()

    def cleanup(self) -> None:
        if self._cleaned_up:
            return
        self._cleaned_up = True
        for timer in (self.process_timer, self.frame_timer, self.system_timer, self.persist_timer):
            timer.stop()
        if self.shared_controls:
            self._persist()
            self.shared_controls.manual_mode = False
            self.shared_controls.request_shutdown()
        if self.process_manager:
            terminate_runtime_processes(self.processes_running, self.process_manager)
