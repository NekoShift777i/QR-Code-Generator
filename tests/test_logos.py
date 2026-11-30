import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import config
from logos import get_logo_files


class TestLogos(unittest.TestCase):
    """Автоматические тесты модуля логотипов."""

    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        self.logos_dir = Path(self.temp_dir.name)

        patcher = patch.multiple(
            config,
            LOGOS_DIR=str(self.logos_dir),
            ensure_data_dirs=lambda: None,
        )

        patcher.start()
        self.addCleanup(patcher.stop)

    def test_empty_logos_directory(self):
        """Проверка пустого каталога логотипов."""
        self.assertEqual(get_logo_files(), [])

    def test_supported_extensions(self):
        """Проверка поддерживаемых расширений файлов."""
        filenames = [
            "logo.png",
            "logo.jpg",
            "logo.jpeg",
            "logo.webp",
        ]

        for filename in filenames:
            (self.logos_dir / filename).touch()

        self.assertEqual(get_logo_files(), sorted(filenames))

    def test_unsupported_extensions(self):
        """Проверка исключения неподдерживаемых файлов."""
        filenames = [
            "logo.gif",
            "logo.bmp",
            "logo.svg",
            "readme.txt",
            "logo",
        ]

        for filename in filenames:
            (self.logos_dir / filename).touch()

        self.assertEqual(get_logo_files(), [])

    def test_case_insensitive_extensions(self):
        """Проверка расширений без учёта регистра."""
        filenames = [
            "logo.PNG",
            "logo.JPG",
            "logo.JPEG",
            "logo.WEBP",
        ]

        for filename in filenames:
            (self.logos_dir / filename).touch()

        self.assertEqual(get_logo_files(), sorted(filenames))

    def test_sorted_logo_files(self):
        """Проверка сортировки списка логотипов."""
        filenames = [
            "c.png",
            "a.png",
            "b.png",
        ]

        for filename in filenames:
            (self.logos_dir / filename).touch()

        self.assertEqual(
            get_logo_files(),
            ["a.png", "b.png", "c.png"],
        )

    def test_ignore_directories(self):
        """Проверка исключения вложенных каталогов."""
        (self.logos_dir / "folder.png").mkdir()
        (self.logos_dir / "logo.png").touch()

        self.assertEqual(get_logo_files(), ["logo.png"])


if __name__ == "__main__":
    unittest.main()