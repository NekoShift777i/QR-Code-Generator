"""Диалоговое окно параметров генерации."""

from pathlib import Path

from PySide6.QtCore import QFile, QIODevice
from PySide6.QtUiTools import QUiLoader
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QWidget,
)


class SettingsDialog:
    """Управляет диалоговым окном параметров генерации."""

    def __init__(self, parent: QWidget, settings: dict) -> None:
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

        self._settings = settings.copy()
        self._populate_fields()

    def _find_widget(self, widget_type, name: str):
        """Находит элемент управления по имени."""
        widget = self._dialog.findChild(widget_type, name)

        if widget is None:
            raise RuntimeError(
                f"Не найден элемент окна настроек: {name}"
            )

        return widget

    def _populate_fields(self) -> None:
        """Заполняет поля текущими значениями настроек."""
        error_correction = self._find_widget(
            QComboBox, "errorCorrectionComboBox"
        )

        for index, level in enumerate(("L", "M", "Q", "H")):
            error_correction.setItemData(index, level)

        index = error_correction.findData(
            self._settings["error_correction"]
        )
        error_correction.setCurrentIndex(index)

        self._find_widget(
            QSpinBox, "boxSizeSpinBox"
        ).setValue(self._settings["box_size"])

        self._find_widget(
            QSpinBox, "borderSizeSpinBox"
        ).setValue(self._settings["border"])

        self._find_widget(
            QPushButton, "fillColorButton"
        ).setText(self._settings["fill_color"])

        self._find_widget(
            QPushButton, "backColorButton"
        ).setText(self._settings["back_color"])

        self._find_widget(
            QSpinBox, "logoSizeSpinBox"
        ).setValue(self._settings["logo_percent"])

        self._find_widget(
            QSpinBox, "logoPaddingSpinBox"
        ).setValue(self._settings["logo_padding"])

        self._find_widget(
            QCheckBox, "showWifiPasswordCheckBox"
        ).setChecked(self._settings["show_password_by_default"])

        self._find_widget(
            QLineEdit, "outputDirLineEdit"
        ).setText(self._settings["default_output_dir"])

    def exec(self) -> int:
        """Открывает модальное диалоговое окно."""
        try:
            return self._dialog.exec()
        finally:
            self._dialog.deleteLater()