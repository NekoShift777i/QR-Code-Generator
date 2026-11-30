import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

from qr_generator import generate_qr_card_image, generate_qr_card


class TestQRGenerator(unittest.TestCase):
    """Автоматические тесты генератора QR-кодов."""

    def setUp(self):
        self.settings = {
            "error_correction": "H",
            "box_size": 10,
            "border": 4,
            "fill_color": "black",
            "back_color": "white",
            "logo_percent": 20,
            "logo_padding": 5,
        }
        self.data = "https://example.com"
        self.title = "Проверка генерации"
        self.subtitle_lines = ["QR Code Generator 2.0.0"]

    def test_generate_card_image(self):
        """Проверка создания изображения карточки."""
        image = generate_qr_card_image(
            data=self.data,
            settings=self.settings,
            title=self.title,
            subtitle_lines=self.subtitle_lines,
        )

        self.assertIsInstance(image, Image.Image)
        self.assertGreater(image.width, 0)
        self.assertGreater(image.height, 0)

    def test_save_card(self):
        """Проверка сохранения карточки в формате PNG."""
        with TemporaryDirectory() as directory:
            output_path = Path(directory) / "test_qr.png"

            generate_qr_card(
                data=self.data,
                output_path=str(output_path),
                settings=self.settings,
                title=self.title,
                subtitle_lines=self.subtitle_lines,
            )

            self.assertTrue(output_path.is_file())

            with Image.open(output_path) as image:
                self.assertEqual(image.format, "PNG")
                image.load()

    def test_generated_and_saved_images_match(self):
        """Проверка совпадения созданного и сохранённого изображений."""
        image = generate_qr_card_image(
            data=self.data,
            settings=self.settings,
            title=self.title,
            subtitle_lines=self.subtitle_lines,
        )

        with TemporaryDirectory() as directory:
            output_path = Path(directory) / "test_qr.png"

            generate_qr_card(
                data=self.data,
                output_path=str(output_path),
                settings=self.settings,
                title=self.title,
                subtitle_lines=self.subtitle_lines,
            )

            with Image.open(output_path) as saved_image:
                self.assertEqual(saved_image.mode, image.mode)
                self.assertEqual(saved_image.size, image.size)
                self.assertEqual(saved_image.tobytes(), image.tobytes())


if __name__ == "__main__":
    unittest.main()