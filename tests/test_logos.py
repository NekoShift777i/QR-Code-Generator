import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import config
from PIL import Image

from logos import add_logo_file, get_logo_files


class TestLogos(unittest.TestCase):
    """Автоматические тесты модуля логотипов."""

    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        self.logos_dir = Path(self.temp_dir.name)

        self.source_temp_dir = TemporaryDirectory()
        self.addCleanup(self.source_temp_dir.cleanup)

        self.source_dir = Path(self.source_temp_dir.name)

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

    def test_add_logo_file(self):
        """Проверка успешного добавления логотипа."""
        source = self.source_dir / "logo.png"

        Image.new("RGBA", (64, 64), "red").save(source)

        destination = add_logo_file(source)

        self.assertEqual(destination, self.logos_dir / source.name)
        self.assertTrue(destination.is_file())
        self.assertTrue(source.is_file())
        self.assertEqual(destination.read_bytes(), source.read_bytes())
        self.assertEqual(get_logo_files(), ["logo.png"])

    def test_add_logo_supported_formats(self):
        """Проверка добавления всех поддерживаемых форматов."""
        for extension in (".png", ".jpg", ".jpeg", ".webp"):
            with self.subTest(extension=extension):
                source = self.source_dir / f"logo{extension}"

                Image.new("RGB", (64, 64), "blue").save(source)

                destination = add_logo_file(source)

                self.assertTrue(destination.is_file())
                self.assertEqual(
                    destination.read_bytes(),
                    source.read_bytes(),
                )

    def test_add_logo_unsupported_extension(self):
        """Проверка отклонения неподдерживаемого формата."""
        source = self.source_dir / "logo.gif"

        Image.new("RGB", (64, 64), "red").save(source)

        with self.assertRaises(ValueError):
            add_logo_file(source)

        self.assertEqual(get_logo_files(), [])

    def test_add_logo_missing_file(self):
        """Проверка обработки отсутствующего файла."""
        source = self.source_dir / "missing.png"

        with self.assertRaises(FileNotFoundError):
            add_logo_file(source)

        self.assertEqual(get_logo_files(), [])

    def test_add_logo_invalid_image(self):
        """Проверка отклонения повреждённого изображения."""
        source = self.source_dir / "invalid.png"
        source.write_bytes(b"Invalid image data")

        with self.assertRaises(ValueError):
            add_logo_file(source)

        self.assertEqual(get_logo_files(), [])

    def test_add_logo_duplicate_file(self):
        """Проверка защиты существующего логотипа от перезаписи."""
        source = self.source_dir / "logo.png"
        destination = self.logos_dir / "logo.png"

        Image.new("RGB", (64, 64), "red").save(source)
        Image.new("RGB", (64, 64), "blue").save(destination)

        original_content = destination.read_bytes()

        with self.assertRaises(FileExistsError):
            add_logo_file(source)

        self.assertEqual(
            destination.read_bytes(),
            original_content,
        )


if __name__ == "__main__":
    unittest.main()