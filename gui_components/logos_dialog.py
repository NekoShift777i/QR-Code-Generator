"""Диалоговое окно управления логотипами."""

from pathlib import Path

from PySide6.QtCore import QFile, QIODevice
from PySide6.QtUiTools import QUiLoader
from PySide6.QtWidgets import (
    QDialog,
    QListWidget,
    QMessageBox,
    QPushButton,
    QWidget,
)

import logos


class LogosDialog:
    """Управляет диалоговым окном логотипов."""

    def __init__(self, parent: QWidget) -> None:
        ui_path = (
            Path(__file__).resolve().parent.parent
            / "ui"
            / "logos_dialog.ui"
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
                f"Не удалось загрузить окно логотипов: {loader.errorString()}"
            )

        self._dialog = dialog

        self._populate_logo_list()
        self._connect_dialog_buttons()

    def _find_widget(self, widget_type, name: str):
        """Находит элемент управления по имени."""
        widget = self._dialog.findChild(widget_type, name)

        if widget is None:
            raise RuntimeError(
                f"Не найден элемент окна логотипов: {name}"
            )

        return widget

    def _populate_logo_list(self) -> None:
        """Заполняет список доступных логотипов."""
        logo_list = self._find_widget(
            QListWidget, "logosListWidget"
        )

        logo_list.clear()

        try:
            logo_list.addItems(logos.get_logo_files())
        except OSError as error:
            QMessageBox.warning(
                self._dialog,
                "Ошибка загрузки логотипов",
                f"Не удалось загрузить список логотипов.\n\n{error}",
            )

    def _connect_dialog_buttons(self) -> None:
        """Подключает основные кнопки диалогового окна."""
        close_button = self._find_widget(
            QPushButton, "closeButton"
        )

        close_button.clicked.connect(self._dialog.reject)

    def exec(self) -> int:
        """Открывает модальное диалоговое окно."""
        try:
            return self._dialog.exec()
        finally:
            self._dialog.deleteLater()