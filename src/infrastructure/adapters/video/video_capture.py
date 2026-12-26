import os
import time
import cv2
from src.infrastructure.constants.runtime import (
    CAMERA_CAPTURE_HEIGHT,
    CAMERA_CAPTURE_WIDTH,
    DISPLAY_FRAME_HEIGHT,
    DISPLAY_FRAME_WIDTH,
)

class VideoCapture:
    def __init__(self, video_source, frame_width=DISPLAY_FRAME_WIDTH, frame_height=DISPLAY_FRAME_HEIGHT):
        self.video_source = video_source
        self.output_width = frame_width
        self.output_height = frame_height
        self.internal_width = CAMERA_CAPTURE_WIDTH
        self.internal_height = CAMERA_CAPTURE_HEIGHT

        self.is_cam = False
        self.cam_index = None

        try:
            self.cam_index = int(video_source)
            self.is_cam = True
        except (TypeError, ValueError):
            self.is_cam = False

        self.is_file = not self.is_cam

        if self.is_cam:
            api = cv2.CAP_DSHOW if os.name == "nt" else cv2.CAP_ANY
            self.cap = cv2.VideoCapture(self.cam_index, api)
            if self.cap.isOpened():
                if os.name == "nt":
                    self.cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
                self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.internal_width)
                self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.internal_height)
                self.cap.set(cv2.CAP_PROP_FPS, 30)
                self.cap.set(cv2.CAP_PROP_AUTOFOCUS, 1)
                self.cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.75)
        else:
            self.cap = cv2.VideoCapture(video_source)

        if not self.cap.isOpened():
            raise RuntimeError(f"Não foi possível abrir a fonte de vídeo: {video_source}")

        file_fps = self.cap.get(cv2.CAP_PROP_FPS) if self.is_file else 0
        self.frame_interval = 1.0 / file_fps if file_fps > 0 else 0.0
        self._next_frame_at = 0.0

        actual_width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        actual_height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

        self.resize_needed = (
            actual_width != self.output_width or actual_height != self.output_height
        )

    def _wait_for_file_frame(self):
        now = time.monotonic()
        if self._next_frame_at > now:
            time.sleep(self._next_frame_at - now)
        self._next_frame_at = max(self._next_frame_at, now) + self.frame_interval

    def get_frame(self):
        if self.frame_interval:
            self._wait_for_file_frame()
        ret, frame = self.cap.read()

        if not ret:
            if self.is_file:
                self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                ret, frame = self.cap.read()
                if not ret:
                    raise RuntimeError("Erro ao reiniciar o vídeo")
            else:
                raise RuntimeError("Erro ao capturar frame da câmera")

        if self.resize_needed:
            frame = cv2.resize(frame, (self.output_width, self.output_height), interpolation=cv2.INTER_AREA)

        return frame

    def is_frame_open(self):
        try:
            return self.cap is not None and self.cap.isOpened()
        except Exception:
            return False

    def release(self):
        self.cap.release()
