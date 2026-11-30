"""Диалоговое окно параметров генерации."""

from pathlib import Path

from PySide6.QtCore import QFile, QIODevice
from PySide6.QtUiTools import QUiLoader
from PySide6.QtWidgets import QDialog, QWidget


class SettingsDialog:
    """Управляет диалоговым окном параметров генерации."""

    def __init__(self, parent: QWidget) -> None:
        ui_path = (
            Path(__file__).resolve().parent.parent
            / "ui"
            / "settings_dialog.ui"
        )

        ui_file = QFile(str(ui_path))

        if not ui_file.open(QIODevice.OpenModeFlag.ReadOnly):
            raise RuntimeError(
                f"Не удалось открыть файл интерфейса: {ui_path}"
            )

        loader = QUiLoader()

        try:
            dialog = loader.load(ui_file, parent)
        finally:
            ui_file.close()

        if not isinstance(dialog, QDialog):
            raise RuntimeError(
                f"Не удалось загрузить окно настроек: {loader.errorString()}"
            )

        self._dialog = dialog

    def exec(self) -> int:
        """Открывает модальное диалоговое окно."""
        try:
            return self._dialog.exec()
        finally:
            self._dialog.deleteLater()