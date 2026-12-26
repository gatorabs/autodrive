from __future__ import annotations

from dataclasses import replace

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QGridLayout,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from src.application.runtime.state import control_keys as keys
from src.domain.constants.calibration_ranges import (
    CANNY_RANGE,
    DISTANCE_RANGE,
    KD_RANGE,
    KI_RANGE,
    KP_RANGE,
    LINES_RANGE,
    PEOPLE_REGION_RANGE,
    PERSON_RANGE,
    SIDE_RANGE,
    SIGN_RANGE,
    SPEED_RANGE,
    TRAFFIC_LIGHT_RANGE,
    WARP_X_RANGE,
    WARP_Y_RANGE,
)
from src.infrastructure.adapters.serial.serial_communicator import SerialCommunicator
from src.infrastructure.constants.path_constants import DEFAULT_UI_PATH
from src.infrastructure.vision.camera_discovery import detect_camera_indices
from src.infrastructure.vision.video_files import get_video_files_from_folder
from src.presentation.ui.theme.tokens import Color, Size, Space
from src.presentation.ui.widgets.combo_box import ComboBox
from src.presentation.ui.widgets.elegant_splitter import ElegantSplitter
from src.presentation.ui.widgets.metric import Metric
from src.presentation.ui.widgets.slider_card import SettingsPanel
from src.presentation.ui.widgets.slider_control import SliderSpec
from src.presentation.ui.widgets.video_tile import VideoTile
from src.presentation.ui.widgets.warp_preview import WarpPointsPreview


class HomeView(QWidget):
    def __init__(self, controller, parent: QWidget | None = None):
        super().__init__(parent)
        self.controller = controller
        self.sources: list[str] = []
        self.com_ports: list[str] = []
        self._focused: VideoTile | None = None

        outer = QHBoxLayout(self)
        outer.setContentsMargins(Space.MD, Space.SM, Space.MD, Space.SM)
        splitter = ElegantSplitter(Qt.Orientation.Horizontal, self)
        splitter.setChildrenCollapsible(False)
        outer.addWidget(splitter)

        splitter.addWidget(self._build_stage())
        splitter.addWidget(self._build_tuning_panel())
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 0)
        splitter.setSizes([1100, Size.TUNING_PANEL_WIDTH])

    def _build_stage(self) -> QWidget:
        stage = QWidget()
        layout = QVBoxLayout(stage)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(Size.ROW_GAP)

        self.normal_video = VideoTile("Road", "Waiting for the lane camera", "lane")
        self.object_video = VideoTile("Objects", "Loading the object detector", "object")
        self.edges_video = VideoTile("Edges", "Waiting for the lane camera", "lane")
        self.warped_roi_tile = VideoTile("Top-down view", "Waiting for the lane camera", "lane")
        self.tiles = (self.normal_video, self.object_video, self.edges_video, self.warped_roi_tile)
        for tile in self.tiles:
            tile.setCursor(Qt.CursorShape.PointingHandCursor)
            tile.setToolTip("Click to enlarge. Click again to show all four.")
            tile.clicked.connect(lambda t=tile: self._toggle_focus(t))

        self.video_grid = QGridLayout()
        self.video_grid.setSpacing(Size.ROW_GAP)
        layout.addLayout(self.video_grid, 1)
        self._arrange_videos()

        self.status_metric = Metric("Vehicle")
        self.speed_metric = Metric("Speed")
        self.steering_metric = Metric("Steering")
        self.timing_metric = Metric("Lane processing")
        metrics = QHBoxLayout()
        metrics.setSpacing(Size.ROW_GAP)
        for metric in (self.status_metric, self.speed_metric, self.steering_metric, self.timing_metric):
            metrics.addWidget(metric, 1)
        layout.addLayout(metrics)
        return stage

    def _toggle_focus(self, tile: VideoTile) -> None:
        self._focused = None if self._focused is tile else tile
        self._arrange_videos()

    def _arrange_videos(self) -> None:
        grid = self.video_grid
        for tile in self.tiles:
            grid.removeWidget(tile)
        for index in range(3):
            grid.setRowStretch(index, 0)
            grid.setColumnStretch(index, 0)

        if self._focused is None:
            for index, tile in enumerate(self.tiles):
                grid.addWidget(tile, index // 2, index % 2)
            for index in range(2):
                grid.setRowStretch(index, 1)
                grid.setColumnStretch(index, 1)
            return

        grid.addWidget(self._focused, 0, 0, 1, 3)
        for column, tile in enumerate(t for t in self.tiles if t is not self._focused):
            grid.addWidget(tile, 1, column)
            grid.setColumnStretch(column, 1)
        grid.setRowStretch(0, 3)
        grid.setRowStretch(1, 1)

    def sync_telemetry(self) -> None:
        shared = self.controller.shared_controls
        car = shared.car_info or {}
        speed = int(car.get(keys.CAR_SPEED_DATA, 0) or 0)
        direction = int(car.get(keys.CAR_DIRECTION_DATA, 90) or 0)

        if shared.emergency_stop:
            self.status_metric.set("Stopped", "Emergency stop pressed", Color.DANGER)
        elif shared.safe_stop:
            self.status_metric.set("Stopped", "Lane camera problem", Color.DANGER)
        elif shared.object_safe_stop:
            self.status_metric.set("Stopped", "Object camera problem", Color.DANGER)
        elif speed == 0:
            self.status_metric.set("Stopped", "Speed is zero", Color.WARNING)
        else:
            self.status_metric.set("Driving", "Autonomous", Color.SUCCESS)

        self.speed_metric.set(str(speed), "motor power, 0 to 255")
        heading = "Turning right" if direction > 90 else "Turning left" if direction < 90 else "Straight"
        self.steering_metric.set(f"{direction}\u00b0", heading)

        timing = shared.get(keys.TIME_INFO) or {}
        self.timing_metric.set(f"{timing.get('total_processing_time', 0):.1f} ms", "average per frame")

    def _build_tuning_panel(self) -> QWidget:
        sources = SettingsPanel(None)
        sources.add_section("Video Sources")
        sources.add_content(self._build_video_sources_content)
        sources.add_section("Serial Ports")
        sources.add_content(self._build_serial_ports_content)

        self.camera_panel = self._build_camera_panel()
        self.detection_panel = self._build_detection_panel()
        self.object_panel = self._build_object_panel()

        tabs = QTabWidget()
        tabs.setMinimumWidth(Size.TUNING_PANEL_MIN_WIDTH)
        for title, panel in (
            ("Sources", sources),
            ("Perspective", self.camera_panel),
            ("Lane", self.detection_panel),
            ("Objects", self.object_panel),
        ):
            panel.body_layout.addStretch(1)
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            scroll.setWidget(panel)
            tabs.addTab(scroll, title)
        return tabs

    def _sliders(self, panel: SettingsPanel, specs: list[SliderSpec]) -> None:
        panel.add_sliders(
            specs, self.controller.tk_controls, self.controller.calibration_data, self.controller.on_slider_value
        )

    @staticmethod
    def _help(panel: SettingsPanel, text: str) -> None:
        label = QLabel(text)
        label.setWordWrap(True)
        label.setStyleSheet(f"color: {Color.MUTED};")
        panel.body_layout.addWidget(label)

    def _build_camera_panel(self) -> SettingsPanel:
        panel = SettingsPanel(None, accent="primary")
        panel.add_section("Road area")
        self._help(panel, "Drag the four corners so the shape covers the lane ahead. Check the result in Top-down view.")
        warp_preview = WarpPointsPreview()
        warp_preview.setMinimumHeight(230)
        panel.body_layout.addWidget(warp_preview)
        panel.add_section("Fine adjustment")
        corners = (
            (keys.WARP_TL_X, keys.WARP_TL_Y, "Top left"),
            (keys.WARP_TR_X, keys.WARP_TR_Y, "Top right"),
            (keys.WARP_BL_X, keys.WARP_BL_Y, "Bottom left"),
            (keys.WARP_BR_X, keys.WARP_BR_Y, "Bottom right"),
        )
        specs = []
        for x_key, y_key, name in corners:
            specs.append(SliderSpec(x_key, f"{name}, horizontal", *WARP_X_RANGE))
            specs.append(SliderSpec(y_key, f"{name}, vertical", *WARP_Y_RANGE))
        self._sliders(panel, specs)
        self._wire_warp_preview(panel, warp_preview)
        return panel

    def _build_detection_panel(self) -> SettingsPanel:
        panel = SettingsPanel(None, accent="secondary")
        panel.add_section("Driving")
        self._sliders(panel, [
            SliderSpec(keys.SPEED, "Speed", *SPEED_RANGE, hint="Motor power while following the lane."),
            SliderSpec(keys.DISTANCE, "Distance to keep from the line", *DISTANCE_RANGE),
            SliderSpec(keys.SIDE, "Line to follow (1 right, 2 left)", *SIDE_RANGE),
        ])
        panel.add_section("Line detection")
        self._sliders(panel, [
            SliderSpec(keys.FIRST_CANNY, "Edge sensitivity, low", *CANNY_RANGE, hint="Canny low threshold."),
            SliderSpec(keys.SECOND_CANNY, "Edge sensitivity, high", *CANNY_RANGE, hint="Canny high threshold."),
            SliderSpec(keys.LINES, "Scan lines", *LINES_RANGE, hint="Rows sampled to find the lane."),
        ])
        panel.add_section("Steering response (PID)")
        self._sliders(panel, [
            SliderSpec(keys.PID_KP, "Proportional", *KP_RANGE, hint="Higher turns harder toward the target."),
            SliderSpec(keys.PID_KI, "Integral", *KI_RANGE, hint="Corrects a steady offset."),
            SliderSpec(keys.PID_KD, "Derivative", *KD_RANGE, hint="Damps oscillation."),
        ])
        return panel

    def _build_object_panel(self) -> SettingsPanel:
        panel = SettingsPanel(None, accent="success")
        self._help(panel, "Sizes are the minimum size on screen, in pixels, before the car reacts.")
        panel.add_section("People")
        self._sliders(panel, [
            SliderSpec(keys.PERSON_THRESHOLD, "Person size", *PERSON_RANGE),
            SliderSpec(keys.PEOPLE_REGION, "Stop zone width (%)", *PEOPLE_REGION_RANGE),
        ])
        panel.add_section("Signs and lights")
        self._sliders(panel, [
            SliderSpec(keys.SEMAFORO_THRESHOLD, "Traffic light size", *TRAFFIC_LIGHT_RANGE),
            SliderSpec(keys.SIGN_STOP, "Stop sign size", *SIGN_RANGE),
            SliderSpec(keys.SIGN_DETOUR, "Detour sign size", *SIGN_RANGE),
            SliderSpec(keys.SIGN_SPEED_BUMP, "Speed bump sign size", *SIGN_RANGE),
        ])
        return panel

    @staticmethod
    def _wire_warp_preview(panel: SettingsPanel, preview: WarpPointsPreview) -> None:
        warp_keys = (
            keys.WARP_TL_X,
            keys.WARP_TL_Y,
            keys.WARP_TR_X,
            keys.WARP_TR_Y,
            keys.WARP_BL_X,
            keys.WARP_BL_Y,
            keys.WARP_BR_X,
            keys.WARP_BR_Y,
        )

        def refresh() -> None:
            c = panel.controls
            preview.set_points(
                (c[keys.WARP_TL_X].get(), c[keys.WARP_TL_Y].get()),
                (c[keys.WARP_TR_X].get(), c[keys.WARP_TR_Y].get()),
                (c[keys.WARP_BL_X].get(), c[keys.WARP_BL_Y].get()),
                (c[keys.WARP_BR_X].get(), c[keys.WARP_BR_Y].get()),
            )

        for key in warp_keys:
            control = panel.controls[key]
            original = control.on_change
            control.on_change = lambda k, v, _orig=original: (_orig(k, v), refresh())

        _corner_keys = {
            "tl": (keys.WARP_TL_X, keys.WARP_TL_Y),
            "tr": (keys.WARP_TR_X, keys.WARP_TR_Y),
            "bl": (keys.WARP_BL_X, keys.WARP_BL_Y),
            "br": (keys.WARP_BR_X, keys.WARP_BR_Y),
        }

        def on_corner_dragged(corner: str, x: float, y: float) -> None:
            x_key, y_key = _corner_keys[corner]
            panel.controls[x_key].set(x, notify=True)
            panel.controls[y_key].set(y, notify=True)

        preview.cornerChanged.connect(on_corner_dragged)
        panel.valuesRestored.connect(refresh)
        refresh()

    def _build_video_sources_content(self, frame: QWidget) -> None:
        self.refresh_source_options()
        init_data = self.controller.init_data
        lane = self._display_source(init_data.get(keys.LANE_SOURCE, ""))
        obj = self._display_source(init_data.get(keys.OBJECT_SOURCE, ""))

        layout = frame.layout()
        self.lane_combo = self._combo_row(layout, "Lane camera (road)", self.sources, lane)
        self.object_combo = self._combo_row(layout, "Object camera (people and signs)", self.sources, obj)

        row = QHBoxLayout()
        apply_sources_btn = QPushButton("Use these sources")
        apply_sources_btn.setProperty("variant", "primary")
        apply_sources_btn.clicked.connect(self.apply_sources)
        refresh_sources_btn = QPushButton("Search again")
        refresh_sources_btn.clicked.connect(self.update_sources)
        row.addWidget(apply_sources_btn)
        row.addWidget(refresh_sources_btn)
        layout.addLayout(row)

    def _build_serial_ports_content(self, frame: QWidget) -> None:
        self.refresh_com_options()

        layout = frame.layout()
        self.security_combo = self._combo_row(
            layout, "Safety stop port", self.com_ports, self.controller.shared_controls.security_com or ""
        )
        self.sender_combo = self._combo_row(
            layout, "Car control port", self.com_ports, self.controller.shared_controls.sender_com or ""
        )

        row = QHBoxLayout()
        apply_coms_btn = QPushButton("Connect")
        apply_coms_btn.setProperty("variant", "primary")
        apply_coms_btn.clicked.connect(self.apply_coms)
        refresh_ports_btn = QPushButton("Search again")
        refresh_ports_btn.clicked.connect(self.update_coms)
        row.addWidget(apply_coms_btn)
        row.addWidget(refresh_ports_btn)
        layout.addLayout(row)

    @staticmethod
    def _combo_row(layout, label: str, values: list[str], current: str) -> ComboBox:
        row = QVBoxLayout()
        row.setSpacing(2)
        lbl = QLabel(label)
        lbl.setStyleSheet(f"color: {Color.MUTED};")
        combo = ComboBox()
        combo.setEditable(True)
        combo.setSizeAdjustPolicy(ComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        combo.addItems(values)
        combo.setCurrentText(str(current))
        row.addWidget(lbl)
        row.addWidget(combo)
        layout.addLayout(row)
        return combo

    def refresh_source_options(self) -> None:
        cameras = self.controller.tk_controls.get(keys.DETECTED_CAMERAS, [])
        self.sources = [f"Camera {c}" for c in cameras] + get_video_files_from_folder()

    def refresh_com_options(self) -> None:
        self.com_ports = SerialCommunicator.list_available_ports()

    def update_sources(self) -> None:
        current_lane = self.lane_combo.currentText()
        current_object = self.object_combo.currentText()
        exclude = []
        for current in (current_lane, current_object):
            if current.startswith("Camera "):
                try:
                    exclude.append(int(current.replace("Camera ", "")))
                except ValueError:
                    pass
        cameras = detect_camera_indices(exclude_indices=exclude)
        videos = get_video_files_from_folder()
        self.sources = [f"Camera {i}" for i in cameras] + videos
        if not self.sources:
            self.controller.show_status("No sources found", "warning")
            return
        self._set_combo_items(self.lane_combo, self.sources)
        self._set_combo_items(self.object_combo, self.sources)

    def update_coms(self) -> None:
        self.refresh_com_options()
        self._set_combo_items(self.security_combo, self.com_ports)
        self._set_combo_items(self.sender_combo, self.com_ports)
        if not self.com_ports:
            self.controller.show_status("No COM ports found", "warning")

    @staticmethod
    def _set_combo_items(combo: ComboBox, values: list[str]) -> None:
        current = combo.currentText()
        combo.blockSignals(True)
        combo.clear()
        combo.addItems(values)
        combo.setCurrentText(current)
        combo.blockSignals(False)

    def apply_sources(self) -> None:
        lane = self._clean_source(self.lane_combo.currentText())
        obj = self._clean_source(self.object_combo.currentText())
        self.controller.tk_controls.lane_source = lane
        self.controller.tk_controls.object_source = obj
        self.controller.settings_store.update(
            {keys.LANE_SOURCE: lane, keys.OBJECT_SOURCE: obj}, DEFAULT_UI_PATH
        )
        self.controller.show_status("Sources applied", "success")

    def apply_coms(self) -> None:
        sender = self.sender_combo.currentText()
        security = self.security_combo.currentText()
        self.controller.shared_controls.send_data = bool(sender) and sender in self.com_ports
        self.controller.shared_controls.sender_com = sender
        self.controller.shared_controls.security_com = security
        self.controller.settings_store.update(
            {keys.SENDER_COM: sender, keys.SECURITY_COM: security}, DEFAULT_UI_PATH
        )
        self.controller.show_status("COM ports applied", "success")

    def sync_dynamic_ranges(self) -> None:
        max_height = self.controller.shared_controls.get(keys.MAX_HEIGHT)
        if isinstance(max_height, (int, float)) and max_height > 0:
            control = self.detection_panel.controls.get(keys.LINES)
            if control and control.spec.max_value != max_height:
                control.spec = replace(control.spec, max_value=max_height)
                control.set(control.get(), notify=False)

    @staticmethod
    def _clean_source(value: str) -> str:
        return value.replace("Camera ", "") if value.startswith("Camera ") else value

    @staticmethod
    def _display_source(value) -> str:
        return f"Camera {value}" if str(value).isdigit() else value
