import cv2
import numpy as np

ACCENT = (255, 150, 80)
PERSON = (60, 180, 255)
SIGN = (255, 200, 120)
TEXT = (255, 255, 255)
FONT = cv2.FONT_HERSHEY_SIMPLEX

_area_cache = {}


def _area_layers(height, width, color):
    key = (height, width, color)
    if key not in _area_cache:
        ramp = np.linspace(0.04, 0.30, height, dtype=np.float32)[:, None]
        alpha = np.repeat(ramp, width, axis=1)
        keep = cv2.merge([np.rint((1.0 - alpha) * 255).astype(np.uint8)] * 3)
        tint = cv2.merge([np.rint(alpha * channel).astype(np.uint8) for channel in color])
        if len(_area_cache) >= 4:
            _area_cache.clear()
        _area_cache[key] = keep, tint
    return _area_cache[key]


def _corners(frame, x1, y1, x2, y2, color, length, thickness=2):
    length = max(1, min(length, (x2 - x1) // 3, (y2 - y1) // 3))
    for x, step_x in ((x1, length), (x2, -length)):
        for y, step_y in ((y1, length), (y2, -length)):
            cv2.line(frame, (x, y), (x + step_x, y), color, thickness, cv2.LINE_AA)
            cv2.line(frame, (x, y), (x, y + step_y), color, thickness, cv2.LINE_AA)


def draw_detection_area(frame, left, right, person_detected):
    height, width = frame.shape[:2]
    color = PERSON if person_detected else ACCENT
    area = frame[:, left:right + 1]
    if area.size:
        keep, tint = _area_layers(area.shape[0], area.shape[1], color)
        area[:] = cv2.add(cv2.multiply(area, keep, scale=1 / 255), tint)
    for x in (left, right):
        cv2.line(frame, (x, 0), (x, height - 1), color, 1, cv2.LINE_AA)
    _corners(frame, max(left, 4), 4, min(right, width - 5), height - 5, TEXT, 14)


def draw_detection_box(frame, box, label, color):
    x1, y1, x2, y2 = box
    height, width = frame.shape[:2]
    cv2.rectangle(frame, (x1, y1), (x2, y2), color, 1, cv2.LINE_AA)
    _corners(frame, x1, y1, x2, y2, color, 12, 3)

    (text_width, text_height), _ = cv2.getTextSize(label, FONT, 0.4, 1)
    chip_width, chip_height = text_width + 18, text_height + 10
    left = max(0, min(x1, width - chip_width))
    top = y1 - chip_height - 4
    if top < 0:
        top = max(0, min(y1 + 4, height - chip_height))
    chip = frame[top:top + chip_height, left:left + chip_width]
    chip[:] = (chip * 0.3).astype(np.uint8)
    chip[:, :3] = color
    cv2.putText(frame, label, (left + 10, top + text_height + 5), FONT, 0.4, TEXT, 1, cv2.LINE_AA)
