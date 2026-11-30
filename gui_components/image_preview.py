"""Компонент предварительного просмотра изображений."""

from PIL import Image
from PIL.ImageQt import ImageQt

from PySide6.QtCore import QObject, QEvent, Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QLabel, QSizePolicy


class ImagePreview(QObject):
    """Отображает изображение с сохранением его пропорций."""

    def __init__(self, label: QLabel) -> None:
        super().__init__(label)

        self._label = label
        self._pixmap = QPixmap()
        self._placeholder = label.text()

        self._label.setSizePolicy(
            QSizePolicy.Policy.Ignored,
            QSizePolicy.Policy.Ignored,
        )

        size_policy = self._label.sizePolicy()
        size_policy.setVerticalStretch(1)
        self._label.setSizePolicy(size_policy)
        self._label.setScaledContents(False)
        self._label.installEventFilter(self)

    def set_image(self, image: Image.Image) -> None:
        """Устанавливает изображение для предварительного просмотра."""
        self._pixmap = QPixmap.fromImage(
            ImageQt(image.convert("RGBA"))
        )
        self._update_preview()

    def clear(self) -> None:
        """Очищает область предварительного просмотра."""
        self._pixmap = QPixmap()
        self._label.clear()
        self._label.setText(self._placeholder)

    def _update_preview(self) -> None:
        """Обновляет размеры отображаемого изображения."""
        if self._pixmap.isNull():
            return

        available_size = self._label.contentsRect().size()

        if available_size.isEmpty():
            return

        scaled_pixmap = self._pixmap.scaled(
            available_size,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )

        self._label.setPixmap(scaled_pixmap)

    def eventFilter(self, watched, event) -> bool:
        if (
            watched is self._label
            and event.type() == QEvent.Type.Resize
        ):
            self._update_preview()

        return super().eventFilter(watched, event)