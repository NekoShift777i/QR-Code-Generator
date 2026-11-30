import sys
from pathlib import Path

from PySide6.QtCore import QFile, QIODevice
from PySide6.QtUiTools import QUiLoader
from PySide6.QtWidgets import (
    QApplication,
    QMessageBox,
    QComboBox,
    QLineEdit,
    QLabel,
)
import config
import logos
from gui_components.image_preview import ImagePreview


def populate_logo_combo_box(combo_box: QComboBox) -> None:
    """Заполняет список доступных логотипов."""
    logo_files = logos.get_logo_files()

    combo_box.clear()
    combo_box.addItem("Без логотипа", None)

    for filename in logo_files:
        combo_box.addItem(filename, filename)

    combo_box.setCurrentIndex(0)


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("QR Code Generator")

    ui_path = Path(__file__).resolve().parent / "ui" / "main_window.ui"
    ui_file = QFile(str(ui_path))

    if not ui_file.open(QIODevice.OpenModeFlag.ReadOnly):
        raise RuntimeError(f"Не удалось открыть файл интерфейса: {ui_path}")

    loader = QUiLoader()

    try:
        window = loader.load(ui_file)
    finally:
        ui_file.close()

    if window is None:
        raise RuntimeError(
            f"Не удалось загрузить интерфейс: {loader.errorString()}"
        )

    try:
        settings = config.load_settings()
    except (OSError, ValueError) as error:
        QMessageBox.critical(
            window,
            "Ошибка загрузки настроек",
            f"Не удалось загрузить настройки приложения.\n\n{error}",
        )
        return 1

    logo_combo_box = window.findChild(QComboBox, "logoComboBox")

    if logo_combo_box is None:
        raise RuntimeError("Не найден элемент интерфейса logoComboBox.")

    try:
        populate_logo_combo_box(logo_combo_box)
    except OSError as error:
        QMessageBox.warning(
            window,
            "Ошибка загрузки логотипов",
            f"Не удалось загрузить список логотипов.\n\n{error}",
        )
        logo_combo_box.clear()
        logo_combo_box.addItem("Без логотипа", None)

    wifi_security_combo_box = window.findChild(
        QComboBox, "wifiSecurityComboBox"
    )
    wifi_password_line_edit = window.findChild(
        QLineEdit, "wifiPasswordLineEdit"
    )

    if wifi_security_combo_box is None or wifi_password_line_edit is None:
        raise RuntimeError(
            "Не найдены элементы интерфейса параметров защиты сети."
        )

    def update_wifi_password_state() -> None:
        is_open_network = (
            wifi_security_combo_box.currentText() == "Открытая сеть"
        )
        wifi_password_line_edit.setEnabled(not is_open_network)

    wifi_security_combo_box.currentIndexChanged.connect(
        update_wifi_password_state
    )

    update_wifi_password_state()

    preview_label = window.findChild(QLabel, "qrPreviewLabel")

    if preview_label is None:
        raise RuntimeError("Не найдена область предварительного просмотра.")

    image_preview = ImagePreview(preview_label)

    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())