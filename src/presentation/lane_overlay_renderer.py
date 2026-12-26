import cv2 as cv
import numpy as np

from src.infrastructure.vision.perspective_transform import bird_eye_full


ACCENT = (255, 150, 80)
EDGE = (255, 225, 170)
LINE = (255, 255, 255)
CORNER = 14
_region_cache = {}


def _region(shape, warp_points):
    key = (shape[:2], tuple(warp_points))
    if key not in _region_cache:
        tl_x, tl_y, tr_x, tr_y, bl_x, bl_y, br_x, br_y = warp_points
        pts = np.array([[tl_x, tl_y], [tr_x, tr_y], [br_x, br_y], [bl_x, bl_y]], np.int32)
        x, y, w, h = cv.boundingRect(pts)
        x0, y0 = max(x, 0), max(y, 0)
        x1, y1 = max(min(x + w, shape[1]), x0), max(min(y + h, shape[0]), y0)
        region = None
        if x1 > x0 and y1 > y0:
            mask = np.zeros((y1 - y0, x1 - x0), np.uint8)
            cv.fillConvexPoly(mask, pts - (x0, y0), 255, cv.LINE_AA)
            ramp = np.linspace(0.08, 0.48, y1 - y0, dtype=np.float32)[:, None]
            alpha = mask.astype(np.float32) / 255.0 * ramp
            keep = cv.merge([1.0 - alpha] * 3)
            tint = cv.merge([alpha * channel for channel in ACCENT])
            region = (slice(y0, y1), slice(x0, x1)), mask, keep, tint
        _region_cache.clear()
        _region_cache[key] = [tuple(map(int, point)) for point in pts], region
    return _region_cache[key]


def _draw_area(frame, warp_points, edges):
    (tl, tr, br, bl), region = _region(frame.shape, warp_points)
    if region is not None:
        area, mask, keep, tint = region
        roi = frame[area]
        roi[:] = cv.add(cv.multiply(roi, keep, dtype=cv.CV_32F), tint, dtype=cv.CV_8U)
        roi[cv.bitwise_and(edges[area], mask) > 0] = EDGE

    cv.line(frame, tl, bl, ACCENT, 2, cv.LINE_AA)
    cv.line(frame, tr, br, ACCENT, 2, cv.LINE_AA)
    for corner, first, second in ((tl, tr, bl), (tr, tl, br), (br, bl, tr), (bl, br, tl)):
        for other in (first, second):
            step = np.subtract(other, corner).astype(float)
            end = np.add(corner, step / max(np.linalg.norm(step), 1) * CORNER).astype(int)
            cv.line(frame, corner, tuple(map(int, end)), LINE, 2, cv.LINE_AA)
    return tl, tr


def _draw_distance(frame, value, x, y, align_right):
    if not np.isfinite(value):
        return
    text = f"{value:.0f}"
    (width, height), _ = cv.getTextSize(text, cv.FONT_HERSHEY_SIMPLEX, 0.4, 1)
    left = max(x - (width + 12 if align_right else 0), 0)
    top = max(y - height - 14, 0)
    box = frame[top:top + height + 8, left:left + width + 12]
    box[:] = (box * 0.4).astype(np.uint8)
    cv.putText(frame, text, (left + 6, top + height + 4), cv.FONT_HERSHEY_SIMPLEX, 0.4, LINE, 1, cv.LINE_AA)


def draw_overlays(frame, distances, warp_points=None, edges=None,
                  has_ref=False, show_info=None, fps=0, ms=0, mapped_direction=90,
                  roi=None, left_lines=None, right_lines=None, show_roi_lines=False,
                  distance_value=None):
    if not hasattr(draw_overlays, "font_props"):
        draw_overlays.font_props = {
            "font": cv.QT_FONT_NORMAL,
            "scale": 0.5,
            "color": (0, 255, 255),
            "thickness": 1,
            "wheel-thickness": 4
        }

    font = draw_overlays.font_props["font"]
    font_scale = draw_overlays.font_props["scale"]
    font_color = draw_overlays.font_props["color"]
    thickness = draw_overlays.font_props["thickness"]

    if warp_points and edges is not None:
        top_left, top_right = _draw_area(frame, warp_points, edges)

        if has_ref:
            avg_left, avg_right = distances
            _draw_distance(frame, avg_left, top_left[0], top_left[1], False)
            _draw_distance(frame, avg_right, top_right[0], top_left[1], True)

        if roi is not None and show_roi_lines:
            _, _, inv_M = bird_eye_full(frame, warp_points, draw_on=None, inv_matrix=True)

            def draw_line_set(lines, color):
                for start, end in lines:
                    pts = np.array([start, end], dtype=np.float32).reshape(-1, 1, 2)
                    transformed = cv.perspectiveTransform(pts, inv_M).reshape(-1, 2)
                    start_t = tuple(np.int32(transformed[0]))
                    end_t = tuple(np.int32(transformed[1]))
                    cv.line(frame, start_t, end_t, color, 1)

            if left_lines:
                draw_line_set(left_lines, (255, 0, 0))
            if right_lines:
                draw_line_set(right_lines, (0, 255, 0))

        if show_info:
            debug_lines = [
                f"Mapped Dir: {mapped_direction}",
                f"FPS: {fps:.1f}",
                f"MS: {ms:.1f}",
                f"Distance: {distance_value:.1f}" if isinstance(distance_value, (int, float))
                else f"Distance: {distance_value if distance_value is not None else 'N/A'}"
            ]

            x, y = 10, 10
            line_height = 20
            padding = 5
            box_width = 200
            box_height = line_height * len(debug_lines) + padding * 2

            overlay_debug = frame.copy()
            cv.rectangle(overlay_debug,
                         (x, y),
                         (x + box_width, y + box_height),
                         (50, 50, 50),
                         cv.FILLED)
            frame = cv.addWeighted(overlay_debug, 0.5, frame, 0.5, 0)

            for i, text in enumerate(debug_lines):
                text_y = y + padding + (i + 1) * line_height - 5
                cv.putText(frame,
                           text,
                           (x + padding, text_y),
                           font, font_scale, font_color, thickness)

    return frame
