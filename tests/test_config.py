import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import config


class TestConfig(unittest.TestCase):
    """Автоматические тесты модуля настроек."""

    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        self.script_dir = Path(self.temp_dir.name)
        self.assets_dir = self.script_dir / "assets"
        self.data_dir = self.script_dir / "data"
        self.logos_dir = self.data_dir / "logos"
        self.output_dir = self.data_dir / "output"
        self.config_path = self.data_dir / "config.json"

        patcher = patch.multiple(
            config,
            SCRIPT_DIR=str(self.script_dir),
            ASSETS_DIR=str(self.assets_dir),
            DATA_DIR=str(self.data_dir),
            LOGOS_DIR=str(self.logos_dir),
            OUTPUT_DIR=str(self.output_dir),
            CONFIG_PATH=str(self.config_path),
        )

        patcher.start()
        self.addCleanup(patcher.stop)

    def test_create_data_dirs(self):
        """Проверка создания каталогов данных."""
        config.ensure_data_dirs()

        self.assertTrue(self.data_dir.is_dir())
        self.assertTrue(self.logos_dir.is_dir())
        self.assertTrue(self.output_dir.is_dir())

    def test_load_default_settings(self):
        """Проверка загрузки настроек по умолчанию."""
        settings = config.load_settings()

        self.assertEqual(settings, config.DEFAULT_SETTINGS)
        self.assertIsNot(settings, config.DEFAULT_SETTINGS)

    def test_save_and_load_settings(self):
        """Проверка сохранения и последующей загрузки настроек."""
        settings = config.DEFAULT_SETTINGS.copy()
        settings["box_size"] = 20
        settings["fill_color"] = "#123456"

        config.save_settings(settings)

        self.assertTrue(self.config_path.is_file())
        self.assertEqual(config.load_settings(), settings)

    def test_merge_partial_settings(self):
        """Проверка дополнения отсутствующих настроек."""
        config.save_settings({"box_size": 20})

        expected = config.DEFAULT_SETTINGS.copy()
        expected["box_size"] = 20

        self.assertEqual(config.load_settings(), expected)
        self.assertIsNone(
            config.load_settings()["selected_logo"]
        )

    def test_invalid_json(self):
        """Проверка обработки повреждённого файла настроек."""
        config.ensure_data_dirs()
        self.config_path.write_text("{invalid", encoding="utf-8")

        with self.assertRaises(json.JSONDecodeError):
            config.load_settings()

    def test_invalid_settings_structure(self):
        """Проверка недопустимой структуры настроек."""
        config.ensure_data_dirs()
        self.config_path.write_text("[]", encoding="utf-8")

        with self.assertRaises(ValueError):
            config.load_settings()

    def test_migrate_old_config(self):
        """Проверка переноса старого файла настроек."""
        old_config = self.script_dir / "config.json"
        old_config.write_text(
            json.dumps({"box_size": 24}),
            encoding="utf-8",
        )

        settings = config.load_settings()

        self.assertEqual(settings["box_size"], 24)
        self.assertTrue(self.config_path.is_file())
        self.assertFalse(old_config.exists())

    def test_migrate_old_logos(self):
        """Проверка переноса старых пользовательских логотипов."""
        old_logos_dir = self.assets_dir / "logos"
        old_logos_dir.mkdir(parents=True)

        old_logo = old_logos_dir / "test.png"
        old_logo.write_bytes(b"test_logo")

        config.ensure_data_dirs()

        new_logo = self.logos_dir / "test.png"

        self.assertTrue(new_logo.is_file())
        self.assertEqual(new_logo.read_bytes(), b"test_logo")
        self.assertFalse(old_logo.exists())

    def test_apply_preset(self):
        """Проверка применения и сохранения набора настроек."""
        settings = config.DEFAULT_SETTINGS.copy()
        expected = settings.copy()
        expected.update(config.PRESETS["Компактный"])

        config.apply_preset(settings, "Компактный")

        self.assertEqual(settings, expected)
        self.assertEqual(config.load_settings(), expected)

    def test_invalid_preset(self):
        """Проверка обработки несуществующего набора настроек."""
        settings = config.DEFAULT_SETTINGS.copy()

        with self.assertRaises(ValueError):
            config.apply_preset(settings, "Несуществующий")

        self.assertEqual(settings, config.DEFAULT_SETTINGS)
        self.assertFalse(self.config_path.exists())

    def test_selected_logo_default(self):
        """Проверка отсутствия выбранного логотипа по умолчанию."""
        settings = config.load_settings()

        self.assertIn("selected_logo", settings)
        self.assertIsNone(settings["selected_logo"])

    def test_selected_logo_save_and_load(self):
        """Проверка сохранения и загрузки выбранного логотипа."""
        settings = config.load_settings()
        settings["selected_logo"] = "Юна.png"

        config.save_settings(settings)

        loaded_settings = config.load_settings()

        self.assertEqual(
            loaded_settings["selected_logo"],
            "Юна.png",
        )

    def test_selected_logo_clear(self):
        """Проверка сохранения отсутствия выбранного логотипа."""
        settings = config.load_settings()
        settings["selected_logo"] = "Юна.png"

        config.save_settings(settings)

        settings = config.load_settings()
        settings["selected_logo"] = None

        config.save_settings(settings)

        self.assertIsNone(
            config.load_settings()["selected_logo"]
        )

    def test_selected_logo_preserved_after_preset(self):
        """Проверка сохранения выбора при применении набора настроек."""
        settings = config.load_settings()
        settings["selected_logo"] = "Юна.png"

        for preset_name in config.PRESETS:
            with self.subTest(preset=preset_name):
                config.apply_preset(settings, preset_name)

                self.assertEqual(
                    settings["selected_logo"],
                    "Юна.png",
                )
                self.assertEqual(
                    config.load_settings()["selected_logo"],
                    "Юна.png",
                )


if __name__ == "__main__":
    unittest.main()