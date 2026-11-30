import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import config
from utils import (
    InvalidOutputPathError,
    normalize_path,
    sanitize_filename,
    resolve_output_path,
)


class TestNormalizePath(unittest.TestCase):
    """Проверка нормализации путей."""

    def test_empty_path(self):
        for path in ("", "   ", "\t"):
            with self.subTest(path=path):
                self.assertEqual(normalize_path(path), "")

    def test_strip_whitespace(self):
        path = os.path.join("folder", "output")
        self.assertEqual(normalize_path(f"  {path}  "), path)

    def test_double_quotes(self):
        path = os.path.join("folder", "output")
        self.assertEqual(normalize_path(f'"{path}"'), path)

    def test_single_quotes(self):
        path = os.path.join("folder", "output")
        self.assertEqual(normalize_path(f"'{path}'"), path)

    def test_normalize_parent_directory(self):
        path = os.path.join("folder", "temp", "..", "output")
        expected = os.path.join("folder", "output")
        self.assertEqual(normalize_path(path), expected)

    @unittest.skipUnless(os.name == "nt", "Только для Windows")
    def test_windows_drive_root(self):
        self.assertEqual(normalize_path("D:"), "D:\\")

    @unittest.skipUnless(os.name == "nt", "Только для Windows")
    def test_windows_absolute_path(self):
        self.assertEqual(normalize_path("D:/QR"), r"D:\QR")

    @unittest.skipUnless(os.name == "nt", "Только для Windows")
    def test_windows_drive_relative_path(self):
        with self.assertRaises(InvalidOutputPathError):
            normalize_path("D:QR")


class TestSanitizeFilename(unittest.TestCase):
    """Проверка очистки имён файлов."""

    def test_valid_filename(self):
        self.assertEqual(
            sanitize_filename("qr_code.png"),
            "qr_code.png",
        )

    def test_invalid_characters(self):
        for char in '<>:"/\\|?*':
            with self.subTest(char=char):
                self.assertEqual(
                    sanitize_filename(f"qr{char}code.png"),
                    "qr_code.png",
                )

    def test_strip_whitespace(self):
        self.assertEqual(
            sanitize_filename("  qr_code.png  "),
            "qr_code.png",
        )

    def test_unicode_filename(self):
        self.assertEqual(
            sanitize_filename("Домашняя сеть.png"),
            "Домашняя сеть.png",
        )

    def test_empty_filename(self):
        self.assertEqual(sanitize_filename(""), "")


class TestResolveOutputPath(unittest.TestCase):
    """Проверка определения пути сохранения."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        self.root = Path(self.temp_dir.name)
        self.output_dir = self.root / "output"
        self.output_dir.mkdir()

        patcher = patch.object(
            config,
            "OUTPUT_DIR",
            str(self.output_dir),
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_default_output_path(self):
        result = resolve_output_path({}, "qr.png")
        self.assertEqual(
            result,
            str(self.output_dir / "qr.png"),
        )

    def test_empty_custom_output_path(self):
        settings = {"default_output_dir": "   "}
        result = resolve_output_path(settings, "qr.png")
        self.assertEqual(
            result,
            str(self.output_dir / "qr.png"),
        )

    def test_custom_output_path(self):
        custom_dir = self.root / "custom"
        settings = {"default_output_dir": str(custom_dir)}

        result = resolve_output_path(settings, "qr.png")

        self.assertEqual(result, str(custom_dir / "qr.png"))
        self.assertTrue(custom_dir.is_dir())

    def test_nested_output_directory(self):
        custom_dir = self.root / "custom" / "nested"
        settings = {"default_output_dir": str(custom_dir)}

        result = resolve_output_path(settings, "qr.png")

        self.assertEqual(result, str(custom_dir / "qr.png"))
        self.assertTrue(custom_dir.is_dir())

    def test_existing_output_directory(self):
        custom_dir = self.root / "existing"
        custom_dir.mkdir()

        settings = {"default_output_dir": str(custom_dir)}
        result = resolve_output_path(settings, "qr.png")

        self.assertEqual(result, str(custom_dir / "qr.png"))

    def test_output_directory_is_file(self):
        custom_path = self.root / "file.txt"
        custom_path.touch()

        settings = {"default_output_dir": str(custom_path)}

        with self.assertRaises(OSError):
            resolve_output_path(settings, "qr.png")


if __name__ == "__main__":
    unittest.main()