from PySide6.QtGui import QImage
from PySide6.QtQuick import QQuickImageProvider


class FrameProvider(QQuickImageProvider):
    def __init__(self):
        super().__init__(QQuickImageProvider.ImageType.Image)
        self.images: dict[str, QImage] = {}
        self._empty = QImage(1, 1, QImage.Format.Format_RGB888)
        self._empty.fill(0)

    def requestImage(self, image_id, size, requested_size):
        return self.images.get(image_id.split("/")[0], self._empty)
