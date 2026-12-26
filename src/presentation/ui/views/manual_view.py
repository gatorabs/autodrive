from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QPushButton, QScrollArea, QVBoxLayout, QWidget

from src.application.runtime.state import control_keys as keys
from src.domain.constants.calibration_ranges import MANUAL_DIRECTION_RANGE, MANUAL_SPEED_RANGE
from src.infrastructure.constants.path_constants import DEFAULT_UI_PATH
from src.infrastructure.vision.camera_discovery import detect_camera_indices
from src.infrastructure.vision.video_files import get_video_files_from_folder
from src.presentation.ui.theme.tokens import Size, Space
from src.presentation.ui.widgets.card import Card
from src.presentation.ui.widgets.combo_box import ComboBox
from src.presentation.ui.widgets.slider_card import SliderCard
from src.presentation.ui.widgets.slider_control import SliderSpec
from src.presentation.ui.widgets.steering_wheel import SteeringWheel
from src.presentation.ui.widgets.video_tile import VideoTile


class ManualView(QWidget):
    def __init__(self, controller, parent: QWidget | None = None):
        super().__init__(parent)
        self.controller = controller

        outer = QHBoxLayout(self)
        outer.setContentsMargins(Space.MD, Space.SM, Space.MD, Space.SM)
        outer.setSpacing(Size.ROW_GAP)

        self.video = VideoTile("Driver view", "Waiting for the camera", "lane")
        outer.addWidget(self.video, 1)

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFixedWidth(Size.TUNING_PANEL_WIDTH)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        outer.addWidget(scroll)
        side = QWidget()
        scroll.setWidget(side)
        column = QVBoxLayout(side)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(Size.ROW_GAP)

        self.wheel_card = Card("Steering")
        self.wheel = SteeringWheel(controller.tk_controls.get(keys.MANUAL_DIRECTION, 90))
        self.wheel.angleChanged.connect(self._wheel_drag)
        self.wheel_card.body_layout.addWidget(self.wheel, 0, Qt.AlignmentFlag.AlignHCenter)
        column.addWidget(self.wheel_card)

        self.control_card = SliderCard(
            "Controls",
            [
                SliderSpec(keys.MANUAL_DIRECTION, "Direction (90 is straight)", *MANUAL_DIRECTION_RANGE),
                SliderSpec(keys.MANUAL_SPEED, "Speed", *MANUAL_SPEED_RANGE),
            ],
            controller.tk_controls,
            controller.calibration_data,
            self._manual_slider_changed,
            accent="secondary",
        )
        self.control_card.setProperty("accent", "")
        stop_btn = QPushButton("STOP CAR")
        stop_btn.setProperty("variant", "danger")
        stop_btn.setMinimumHeight(48)
        stop_btn.clicked.connect(lambda: self.control_card.controls[keys.MANUAL_SPEED].set(0))
        self.control_card.body_layout.addWidget(stop_btn)
        column.addWidget(self.control_card)

        source_card = Card("Camera")
        sources = [f"Camera {c}" for c in controller.tk_controls.get(keys.DETECTED_CAMERAS, [])] + get_video_files_from_folder()
        default = self._display_source(controller.init_data.get(keys.LANE_SOURCE_TAB2, ""))
        self.source_combo = ComboBox()
        self.source_combo.setEditable(True)
        self.source_combo.setSizeAdjustPolicy(ComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.source_combo.addItems(sources)
        self.source_combo.setCurrentText(default)
        source_card.body_layout.addWidget(self.source_combo)

        row = QHBoxLayout()
        apply_btn = QPushButton("Use this camera")
        apply_btn.setProperty("variant", "primary")
        apply_btn.clicked.connect(self.apply_source)
        refresh_btn = QPushButton("Search again")
        refresh_btn.clicked.connect(self.refresh_sources)
        row.addWidget(apply_btn)
        row.addWidget(refresh_btn)
        source_card.body_layout.addLayout(row)
        column.addWidget(source_card)
        column.addStretch(1)

    def apply_source(self) -> None:
        selected = self._clean_source(self.source_combo.currentText())
        self.controller.tk_controls.lane_source_tab2 = selected
        self.controller.shared_controls[keys.LANE_SOURCE_TAB2] = selected
        self.controller.settings_store.update({keys.LANE_SOURCE_TAB2: selected}, DEFAULT_UI_PATH)
        self.controller.show_status("Manual source applied", "success")

    def refresh_sources(self) -> None:
        current = self.source_combo.currentText()
        exclude = []
        if current.startswith("Camera "):
            try:
                exclude.append(int(current.replace("Camera ", "")))
            except ValueError:
                pass
        sources = [f"Camera {i}" for i in detect_camera_indices(exclude_indices=exclude)] + get_video_files_from_folder()
        if not sources:
            self.controller.show_status("No manual sources found", "warning")
            return
        self.source_combo.blockSignals(True)
        self.source_combo.clear()
        self.source_combo.addItems(sources)
        self.source_combo.setCurrentText(current)
        self.source_combo.blockSignals(False)

    def sync_car_info(self) -> None:
        data = self.controller.shared_controls.car_info
        direction = data.get(keys.CAR_DIRECTION_DATA)
        speed = data.get(keys.CAR_SPEED_DATA)
        if direction is not None:
            self.control_card.set_value(keys.MANUAL_DIRECTION, direction)
            self.wheel.set_angle(direction)
        if speed is not None:
            self.control_card.set_value(keys.MANUAL_SPEED, speed)

    def _manual_slider_changed(self, key: str, value: float) -> None:
        self.controller.tk_controls[key] = value
        lane_data = {
            keys.CAR_SPEED_DATA: self.controller.tk_controls.get(keys.MANUAL_SPEED, 0),
            keys.CAR_DIRECTION_DATA: self.controller.tk_controls.get(keys.MANUAL_DIRECTION, 0),
        }
        self.controller.shared_controls.car_info = lane_data
        if key == keys.MANUAL_DIRECTION:
            self.wheel.set_angle(value)

    def _wheel_drag(self, angle: int) -> None:
        self.control_card.controls[keys.MANUAL_DIRECTION].set(angle)

    @staticmethod
    def _clean_source(value: str) -> str:
        return value.replace("Camera ", "") if value.startswith("Camera ") else value

    @staticmethod
    def _display_source(value) -> str:
        return f"Camera {value}" if str(value).isdigit() else value
