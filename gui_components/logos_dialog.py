"""Диалоговое окно управления логотипами."""

from pathlib import Path
from PIL import Image

from PySide6.QtCore import QFile, QIODevice, Qt, QUrl
from PySide6.QtUiTools import QUiLoader
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QDialog,
    QListWidget,
    QMessageBox,
    QPushButton,
    QWidget,
    QLabel,
    QListWidgetItem,
    QFileDialog,
)

import config
import logos

from gui_components.image_preview import ImagePreview
from gui_components.logo_directory_watcher import LogoDirectoryWatcher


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

        self._logo_list = self._find_widget(
            QListWidget, "logosListWidget"
        )

        self._preview_label = self._find_widget(
            QLabel, "previewLabel"
        )

        self._delete_button = self._find_widget(
            QPushButton, "deleteLogoButton"
        )

        self._preview = ImagePreview(self._preview_label)
        self._delete_button.setEnabled(False)

        self._populate_logo_list()
        self._connect_dialog_buttons()

        try:
            self._directory_watcher = LogoDirectoryWatcher(
                self._dialog
            )

            self._directory_watcher.changed.connect(
                self._refresh_logo_list
            )

        except OSError as error:
            QMessageBox.warning(
                self._dialog,
                "Ошибка отслеживания логотипов",
                str(error),
            )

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
        self._logo_list.clear()
        self._preview.clear()
        self._delete_button.setEnabled(False)

        try:
            self._logo_list.addItems(logos.get_logo_files())
        except OSError as error:
            QMessageBox.warning(
                self._dialog,
                "Ошибка загрузки логотипов",
                f"Не удалось загрузить список логотипов.\n\n{error}",
            )

    def _on_logo_selected(self) -> None:
        """Обновляет предварительный просмотр выбранного логотипа."""
        selected_items = self._logo_list.selectedItems()

        self._preview.clear()
        self._delete_button.setEnabled(bool(selected_items))

        if not selected_items:
            self._preview_label.setText("Логотип не выбран")
            return

        logo_path = Path(config.LOGOS_DIR) / selected_items[0].text()

        try:
            with Image.open(logo_path) as image:
                self._preview.set_image(image)
        except (OSError, ValueError):
            self._preview_label.setText(
                "Не удалось загрузить изображение"
            )

    def _add_logo(self) -> None:
        """Открывает диалог выбора и добавляет новый логотип."""
        file_path, _ = QFileDialog.getOpenFileName(
            self._dialog,
            "Добавление логотипа",
            str(Path.home()),
            "Изображения (*.png *.jpg *.jpeg *.webp)",
        )

        if not file_path:
            return

        try:
            destination = logos.add_logo_file(file_path)

        except FileExistsError as error:
            QMessageBox.warning(
                self._dialog,
                "Логотип уже существует",
                str(error),
            )
            return

        except (OSError, ValueError) as error:
            QMessageBox.warning(
                self._dialog,
                "Ошибка добавления логотипа",
                f"Не удалось добавить логотип.\n\n{error}",
            )
            return

        self._populate_logo_list()

        items = self._logo_list.findItems(
            destination.name,
            Qt.MatchFlag.MatchExactly,
        )

        if items:
            self._logo_list.setCurrentItem(items[0])
            self._logo_list.scrollToItem(items[0])

    def _delete_logo(self) -> None:
        """Удаляет выбранный логотип после подтверждения."""
        selected_items = self._logo_list.selectedItems()

        if not selected_items:
            return

        filename = selected_items[0].text()

        answer = QMessageBox.question(
            self._dialog,
            "Удаление логотипа",
            f"Удалить логотип «{filename}»?\n\n"
            "Это действие нельзя отменить.",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        try:
            logos.delete_logo_file(filename)

        except (OSError, ValueError) as error:
            QMessageBox.warning(
                self._dialog,
                "Ошибка удаления логотипа",
                f"Не удалось удалить логотип.\n\n{error}",
            )
            return

        self._populate_logo_list()
        self._preview_label.setText("Логотип не выбран")

    def _open_logos_folder(self) -> None:
        """Открывает каталог логотипов в файловом менеджере."""
        try:
            config.ensure_data_dirs()

            logos_dir = Path(config.LOGOS_DIR).resolve()

            if not QDesktopServices.openUrl(
                QUrl.fromLocalFile(str(logos_dir))
            ):
                raise OSError("Не удалось открыть каталог логотипов.")

        except OSError as error:
            QMessageBox.warning(
                self._dialog,
                "Ошибка открытия папки",
                str(error),
            )

    def _refresh_logo_list(self) -> None:
        """Обновляет список логотипов с сохранением выделения."""
        selected_items = self._logo_list.selectedItems()

        selected_logo = (
            selected_items[0].text()
            if selected_items
            else None
        )

        self._populate_logo_list()

        if selected_logo is not None:
            matching_items = self._logo_list.findItems(
                selected_logo,
                Qt.MatchFlag.MatchExactly,
            )

            if matching_items:
                self._logo_list.setCurrentItem(matching_items[0])
                self._logo_list.scrollToItem(matching_items[0])

    def _connect_dialog_buttons(self) -> None:
        """Подключает основные кнопки диалогового окна."""
        close_button = self._find_widget(
            QPushButton, "closeButton"
        )

        close_button.clicked.connect(self._dialog.reject)

        self._logo_list.itemSelectionChanged.connect(
            self._on_logo_selected
        )

        add_button = self._find_widget(
            QPushButton, "addLogoButton"
        )

        add_button.clicked.connect(self._add_logo)
        self._delete_button.clicked.connect(self._delete_logo)

        open_folder_button = self._find_widget(
            QPushButton, "openFolderButton"
        )

        open_folder_button.clicked.connect(
            self._open_logos_folder
        )

    def exec(self) -> int:
        """Открывает модальное диалоговое окно."""
        try:
            return self._dialog.exec()
        finally:
            self._dialog.deleteLater()