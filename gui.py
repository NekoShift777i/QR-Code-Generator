import sys
from pathlib import Path
from PIL import Image
from qrcode.exceptions import DataOverflowError

from PySide6.QtCore import QFile, QIODevice, QSignalBlocker
from PySide6.QtUiTools import QUiLoader
from PySide6.QtWidgets import (
    QApplication,
    QMessageBox,
    QComboBox,
    QLineEdit,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QCheckBox,
    QFileDialog,
)
from PySide6.QtGui import QAction

import config
import logos

from gui_components.image_preview import ImagePreview
from gui_components.settings_dialog import SettingsDialog
from gui_components.logos_dialog import LogosDialog
from gui_components.logo_directory_watcher import LogoDirectoryWatcher

from qr_generator import generate_qr_card_image
from wifi import build_wifi_string
from utils import resolve_output_path


def populate_logo_combo_box(combo_box: QComboBox) -> None:
    """Обновляет список логотипов с сохранением текущего выбора."""
    selected_logo = combo_box.currentData()
    logo_files = logos.get_logo_files()

    with QSignalBlocker(combo_box):
        combo_box.clear()
        combo_box.addItem("Без логотипа", None)

        for filename in logo_files:
            combo_box.addItem(filename, filename)

        selected_index = combo_box.findData(selected_logo)

        combo_box.setCurrentIndex(
            selected_index if selected_index >= 0 else 0
        )

    if combo_box.currentData() != selected_logo:
        combo_box.currentIndexChanged.emit(
            combo_box.currentIndex()
        )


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
        selected_logo = settings.get("selected_logo")
        logo_selection_loaded = True

        selected_index = logo_combo_box.findData(
            selected_logo
        )

        with QSignalBlocker(logo_combo_box):
            logo_combo_box.setCurrentIndex(
                selected_index if selected_index >= 0 else 0
            )
    except OSError as error:
        logo_selection_loaded = False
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
    show_wifi_password_check_box = window.findChild(
        QCheckBox, "showWifiPasswordOnCardCheckBox"
    )

    if any(
        widget is None
        for widget in (
            wifi_security_combo_box,
            wifi_password_line_edit,
            show_wifi_password_check_box,
        )
    ):
        raise RuntimeError(
            "Не найдены элементы интерфейса параметров защиты сети."
        )

    wifi_password_line_edit.setEchoMode(
        QLineEdit.EchoMode.Password
    )

    def update_wifi_password_state() -> None:
        """Обновляет доступность параметров пароля."""
        is_open_network = (
            wifi_security_combo_box.currentText() == "Открытая сеть"
        )

        wifi_password_line_edit.setEnabled(not is_open_network)
        show_wifi_password_check_box.setEnabled(not is_open_network)

    def update_wifi_password_default() -> None:
        """Применяет настройку показа пароля на карточке."""
        show_wifi_password_check_box.setChecked(
            settings["show_password_by_default"]
        )

    wifi_security_combo_box.currentIndexChanged.connect(
        update_wifi_password_state
    )

    update_wifi_password_state()
    update_wifi_password_default()

    preview_label = window.findChild(QLabel, "qrPreviewLabel")

    if preview_label is None:
        raise RuntimeError("Не найдена область предварительного просмотра.")

    image_preview = ImagePreview(preview_label)

    qr_type_combo_box = window.findChild(QComboBox, "qrTypeComboBox")
    qr_content_edit = window.findChild(
        QPlainTextEdit, "qrContentPlainTextEdit"
    )
    card_title_edit = window.findChild(QLineEdit, "cardTitleLineEdit")
    card_subtitle_edit = window.findChild(
        QPlainTextEdit, "cardSubtitlePlainTextEdit"
    )
    generate_button = window.findChild(QPushButton, "generateButton")

    if any(
        widget is None
        for widget in (
            qr_type_combo_box,
            qr_content_edit,
            card_title_edit,
            card_subtitle_edit,
            generate_button,
        )
    ):
        raise RuntimeError("Не найдены элементы интерфейса генерации QR-кода.")

    wifi_ssid_edit = window.findChild(QLineEdit, "wifiSsidLineEdit")
    wifi_hidden_check_box = window.findChild(
        QCheckBox, "wifiHiddenCheckBox"
    )

    if wifi_ssid_edit is None or wifi_hidden_check_box is None:
        raise RuntimeError(
            "Не найдены элементы интерфейса параметров беспроводной сети."
        )

    save_button = window.findChild(QPushButton, "saveButton")
    save_action = window.findChild(QAction, "actionSave")

    if save_button is None or save_action is None:
        raise RuntimeError(
            "Не найдены элементы интерфейса сохранения изображения."
        )

    save_button.setEnabled(False)
    save_action.setEnabled(False)

    generated_image: Image.Image | None = None

    def generate_image() -> None:
        nonlocal generated_image

        try:
            if qr_type_combo_box.currentIndex() == 0:
                data = qr_content_edit.toPlainText()

                if not data.strip():
                    raise ValueError("Введите содержимое QR-кода.")
            else:
                data = build_wifi_string(
                    ssid=wifi_ssid_edit.text(),
                    password=wifi_password_line_edit.text(),
                    security=wifi_security_combo_box.currentText(),
                    hidden=wifi_hidden_check_box.isChecked(),
                )

        except ValueError as error:
            QMessageBox.warning(
                window,
                "Некорректные данные",
                str(error),
            )
            return

        title = card_title_edit.text().strip()
        subtitle_lines = card_subtitle_edit.toPlainText().strip().splitlines()

        if qr_type_combo_box.currentIndex() == 1:
            ssid = wifi_ssid_edit.text()
            password = wifi_password_line_edit.text()
            security = wifi_security_combo_box.currentText()
            hidden = wifi_hidden_check_box.isChecked()
            show_password = show_wifi_password_check_box.isChecked()

            wifi_subtitle_lines = [f"SSID: {ssid}"]

            if security == "Открытая сеть":
                wifi_subtitle_lines.append("Без пароля")
            elif show_password:
                wifi_subtitle_lines.append(f"Пароль: {password}")
            else:
                wifi_subtitle_lines.append("Пароль: ******")

            if hidden:
                wifi_subtitle_lines.append("Скрытая сеть: да")

            subtitle_lines = wifi_subtitle_lines + subtitle_lines

        logo_filename = logo_combo_box.currentData()
        logo_path = None

        if logo_filename:
            logo_path = str(Path(config.LOGOS_DIR) / logo_filename)

        try:
            if logo_path and not Path(logo_path).is_file():
                raise FileNotFoundError(f"Логотип не найден: {logo_path}")

            image = generate_qr_card_image(
                data=data,
                settings=settings,
                title=title,
                subtitle_lines=subtitle_lines,
                logo_path=logo_path,
            )

            image_preview.set_image(image)
            generated_image = image
            save_button.setEnabled(True)
            save_action.setEnabled(True)

        except (OSError, ValueError, DataOverflowError) as error:
            QMessageBox.critical(
                window,
                "Ошибка генерации",
                f"Не удалось создать QR-код.\n\n{error}",
            )

    generate_button.clicked.connect(generate_image)

    def save_image() -> None:
        if generated_image is None:
            return

        try:
            default_path = resolve_output_path(settings, "qr_code.png")

            filename, _ = QFileDialog.getSaveFileName(
                window,
                "Сохранить изображение",
                default_path,
                "Изображения PNG (*.png)",
            )

            if not filename:
                return

            if not filename.lower().endswith(".png"):
                filename += ".png"

                if Path(filename).exists():
                    answer = QMessageBox.question(
                        window,
                        "Подтверждение замены",
                        "Файл уже существует. Заменить его?",
                        QMessageBox.StandardButton.Yes
                        | QMessageBox.StandardButton.No,
                        QMessageBox.StandardButton.No,
                    )

                    if answer != QMessageBox.StandardButton.Yes:
                        return

            generated_image.save(filename, format="PNG")

            window.statusBar().showMessage(
                f"Изображение сохранено: {filename}",
                5000,
            )

        except (OSError, ValueError) as error:
            QMessageBox.critical(
                window,
                "Ошибка сохранения",
                f"Не удалось сохранить изображение.\n\n{error}",
            )

    save_button.clicked.connect(save_image)
    save_action.triggered.connect(save_image)

    exit_action = window.findChild(QAction, "actionExit")

    if exit_action is None:
        raise RuntimeError("Не найдено действие выхода из приложения.")

    exit_action.triggered.connect(window.close)

    settings_action = window.findChild(QAction, "actionSettings")

    if settings_action is None:
        raise RuntimeError("Не найдено действие открытия настроек.")

    def open_settings() -> None:
        try:
            dialog = SettingsDialog(window, settings)

            if dialog.exec() == 1:
                update_wifi_password_default()

        except RuntimeError as error:
            QMessageBox.critical(
                window,
                "Ошибка открытия настроек",
                str(error),
            )

    settings_action.triggered.connect(open_settings)

    manage_logos_action = window.findChild(
        QAction, "actionManageLogos"
    )

    if manage_logos_action is None:
        raise RuntimeError(
            "Не найдено действие управления логотипами."
        )

    def open_logos_dialog() -> None:
        """Открывает окно управления логотипами."""
        try:
            dialog = LogosDialog(window)
            dialog.exec()

        except RuntimeError as error:
            QMessageBox.critical(
                window,
                "Ошибка открытия окна логотипов",
                str(error),
            )
            return

        try:
            populate_logo_combo_box(logo_combo_box)

        except OSError as error:
            QMessageBox.warning(
                window,
                "Ошибка обновления логотипов",
                f"Не удалось обновить список логотипов.\n\n{error}",
            )

    manage_logos_action.triggered.connect(open_logos_dialog)

    def save_selected_logo() -> None:
        """Сохраняет выбранный логотип в настройках приложения."""
        selected_logo = logo_combo_box.currentData()

        if settings.get("selected_logo") == selected_logo:
            return

        updated_settings = settings.copy()
        updated_settings["selected_logo"] = selected_logo

        try:
            config.save_settings(updated_settings)

        except (OSError, ValueError) as error:
            QMessageBox.warning(
                window,
                "Ошибка сохранения настроек",
                f"Не удалось сохранить выбранный логотип.\n\n{error}",
            )
            return

        settings.update(updated_settings)

    logo_combo_box.currentIndexChanged.connect(
        save_selected_logo
    )

    def refresh_logo_list() -> None:
        """Обновляет список логотипов при изменении каталога."""
        try:
            populate_logo_combo_box(logo_combo_box)

        except OSError as error:
            QMessageBox.warning(
                window,
                "Ошибка обновления логотипов",
                f"Не удалось обновить список логотипов.\n\n{error}",
            )

    try:
        logo_directory_watcher = LogoDirectoryWatcher(window)
        logo_directory_watcher.changed.connect(refresh_logo_list)

    except OSError as error:
        QMessageBox.warning(
            window,
            "Ошибка отслеживания логотипов",
            str(error),
        )

    if logo_selection_loaded:
        save_selected_logo()

    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())