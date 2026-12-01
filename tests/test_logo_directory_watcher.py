"""Тесты отслеживания каталога логотипов."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PySide6.QtCore import QCoreApplication
from PySide6.QtTest import QSignalSpy, QTest

from gui_components.logo_directory_watcher import LogoDirectoryWatcher


class TestLogoDirectoryWatcher(unittest.TestCase):
    """Проверка отслеживания изменений каталога."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QCoreApplication.instance() or QCoreApplication([])

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        self.logos_dir = Path(self.temp_dir.name)

        self.config_patch = patch(
            "gui_components.logo_directory_watcher.config.LOGOS_DIR",
            self.logos_dir,
        )
        self.config_patch.start()
        self.addCleanup(self.config_patch.stop)

        self.ensure_dirs_patch = patch(
            "gui_components.logo_directory_watcher.config.ensure_data_dirs"
        )
        self.ensure_dirs_patch.start()
        self.addCleanup(self.ensure_dirs_patch.stop)

        self.watcher = LogoDirectoryWatcher()
        self.addCleanup(self._cleanup_watcher)

        self.spy = QSignalSpy(self.watcher.changed)

    def _cleanup_watcher(self) -> None:
        """Освобождает ресурсы компонента."""
        self.watcher._timer.stop()

        directories = self.watcher._watcher.directories()

        if directories:
            self.watcher._watcher.removePaths(directories)

        self.watcher.deleteLater()

    def test_directory_is_watched(self) -> None:
        """Каталог успешно добавляется для отслеживания."""
        self.assertIn(
            str(self.logos_dir.resolve()),
            self.watcher._watcher.directories(),
        )

    def test_file_creation(self) -> None:
        """Добавление файла вызывает уведомление."""
        (self.logos_dir / "logo.png").touch()

        self.assertTrue(self.spy.wait(3000))

    def test_file_deletion(self) -> None:
        """Удаление файла вызывает уведомление."""
        logo_path = self.logos_dir / "logo.png"
        logo_path.touch()

        self.assertTrue(self.spy.wait(3000))

        previous_count = self.spy.count()
        logo_path.unlink()

        self.assertTrue(self.spy.wait(3000))
        self.assertGreater(self.spy.count(), previous_count)

    def test_file_rename(self) -> None:
        """Переименование файла вызывает уведомление."""
        logo_path = self.logos_dir / "logo.png"
        logo_path.touch()

        self.assertTrue(self.spy.wait(3000))

        previous_count = self.spy.count()
        logo_path.rename(self.logos_dir / "renamed.png")

        self.assertTrue(self.spy.wait(3000))
        self.assertGreater(self.spy.count(), previous_count)

    def test_notification_debounce(self) -> None:
        """Последовательные уведомления объединяются в одно."""
        for _ in range(5):
            self.watcher._on_directory_changed(
                str(self.logos_dir)
            )
            QTest.qWait(30)

        self.assertEqual(self.spy.count(), 0)
        self.assertTrue(self.spy.wait(3000))

        QTest.qWait(500)

        self.assertEqual(self.spy.count(), 1)


if __name__ == "__main__":
    unittest.main()