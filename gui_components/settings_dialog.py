"""Диалоговое окно параметров генерации."""

from pathlib import Path

from PySide6.QtCore import QFile, QIODevice
from PySide6.QtUiTools import QUiLoader
from PySide6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDialog,
    QFileDialog,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QWidget,
)
from PySide6.QtGui import QColor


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
        self._connect_color_buttons()
        self._connect_output_directory_button()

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

        self._set_color_button(
            self._find_widget(QPushButton, "fillColorButton"),
            self._settings["fill_color"],
        )

        self._set_color_button(
            self._find_widget(QPushButton, "backColorButton"),
            self._settings["back_color"],
        )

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

    def _set_color_button(
        self, button: QPushButton, color_value: str
    ) -> None:
        """Устанавливает цвет и оформление кнопки."""
        color = QColor(color_value)

        if not color.isValid():
            raise RuntimeError(
                f"Недопустимое значение цвета: {color_value}"
            )

        color_name = color.name().upper()

        brightness = (
            color.red() * 299
            + color.green() * 587
            + color.blue() * 114
        ) / 1000

        text_color = "#000000" if brightness >= 128 else "#FFFFFF"

        button.setText(color_name)
        button.setStyleSheet(
            f"QPushButton {{"
            f"background-color: {color_name};"
            f"color: {text_color};"
            f"}}"
        )

    def _select_color(self, button: QPushButton, title: str) -> None:
        """Открывает окно выбора цвета."""
        color = QColorDialog.getColor(
            QColor(button.text()),
            self._dialog,
            title,
        )

        if color.isValid():
            self._set_color_button(button, color.name())

    def _connect_color_buttons(self) -> None:
        """Подключает кнопки выбора цветов."""
        fill_button = self._find_widget(
            QPushButton, "fillColorButton"
        )
        back_button = self._find_widget(
            QPushButton, "backColorButton"
        )

        fill_button.clicked.connect(
            lambda: self._select_color(
                fill_button, "Цвет элементов QR-кода"
            )
        )

        back_button.clicked.connect(
            lambda: self._select_color(
                back_button, "Цвет фона QR-кода"
            )
        )

    def _select_output_directory(self) -> None:
        """Открывает окно выбора каталога сохранения."""
        directory_edit = self._find_widget(
            QLineEdit, "outputDirLineEdit"
        )

        directory = QFileDialog.getExistingDirectory(
            self._dialog,
            "Выбор каталога сохранения изображений",
            directory_edit.text().strip(),
        )

        if directory:
            directory_edit.setText(
                str(Path(directory))
            )

    def _connect_output_directory_button(self) -> None:
        """Подключает кнопку выбора каталога сохранения."""
        browse_button = self._find_widget(
            QPushButton, "browseOutputDirButton"
        )

        browse_button.clicked.connect(
            self._select_output_directory
        )

    def _collect_settings(self) -> dict:
        """Собирает текущие значения полей окна настроек."""
        settings = self._settings.copy()

        settings.update({
            "error_correction": self._find_widget(
                QComboBox, "errorCorrectionComboBox"
            ).currentData(),
            "box_size": self._find_widget(
                QSpinBox, "boxSizeSpinBox"
            ).value(),
            "border": self._find_widget(
                QSpinBox, "borderSizeSpinBox"
            ).value(),
            "fill_color": self._find_widget(
                QPushButton, "fillColorButton"
            ).text(),
            "back_color": self._find_widget(
                QPushButton, "backColorButton"
            ).text(),
            "logo_percent": self._find_widget(
                QSpinBox, "logoSizeSpinBox"
            ).value(),
            "logo_padding": self._find_widget(
                QSpinBox, "logoPaddingSpinBox"
            ).value(),
            "show_password_by_default": self._find_widget(
                QCheckBox, "showWifiPasswordCheckBox"
            ).isChecked(),
            "default_output_dir": self._find_widget(
                QLineEdit, "outputDirLineEdit"
            ).text().strip(),
        })

        return settings

    def exec(self) -> int:
        """Открывает модальное диалоговое окно."""
        try:
            return self._dialog.exec()
        finally:
            self._dialog.deleteLater()