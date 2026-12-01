"""Отслеживание изменений каталога логотипов."""

from pathlib import Path

from PySide6.QtCore import (
    QFileSystemWatcher,
    QObject,
    QTimer,
    Signal,
)

import config


class LogoDirectoryWatcher(QObject):
    """Отслеживает изменения содержимого каталога логотипов."""

    changed = Signal()

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)

        config.ensure_data_dirs()

        self._directory = str(Path(config.LOGOS_DIR).resolve())

        self._watcher = QFileSystemWatcher(self)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(300)

        self._watcher.directoryChanged.connect(
            self._on_directory_changed
        )

        self._timer.timeout.connect(self.changed.emit)

        if not self._watcher.addPath(self._directory):
            raise OSError(
                "Не удалось начать отслеживание каталога логотипов."
            )

    def _on_directory_changed(self, path: str) -> None:
        """Запускает отложенное уведомление об изменении каталога."""
        self._timer.start()