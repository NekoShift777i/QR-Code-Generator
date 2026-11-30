import unittest

from wifi import build_wifi_string


class TestWiFi(unittest.TestCase):
    """Автоматические тесты формирования данных подключения к Wi-Fi."""

    def test_default_security(self):
        """Проверка типа защиты по умолчанию."""
        self.assertEqual(
            build_wifi_string("Home", "password123"),
            "WIFI:T:WPA;S:Home;P:password123;H:false;;",
        )

    def test_wpa2_personal(self):
        """Проверка сети с защитой WPA2-Personal."""
        self.assertEqual(
            build_wifi_string("Home", "password123", "WPA2-Personal"),
            "WIFI:T:WPA;S:Home;P:password123;H:false;;",
        )

    def test_wpa3_personal(self):
        """Проверка сети с защитой WPA3-Personal."""
        self.assertEqual(
            build_wifi_string("Home", "password123", "WPA3-Personal"),
            "WIFI:T:WPA;S:Home;P:password123;H:false;;",
        )

    def test_open_network(self):
        """Проверка открытой сети без пароля."""
        self.assertEqual(
            build_wifi_string("Guest", "", "Открытая сеть"),
            "WIFI:T:nopass;S:Guest;H:false;;",
        )

    def test_open_network_ignores_password(self):
        """Проверка исключения пароля для открытой сети."""
        self.assertEqual(
            build_wifi_string("Guest", "password123", "open"),
            "WIFI:T:nopass;S:Guest;H:false;;",
        )

    def test_hidden_network(self):
        """Проверка скрытой защищённой сети."""
        self.assertEqual(
            build_wifi_string("Hidden", "password123", hidden=True),
            "WIFI:T:WPA;S:Hidden;P:password123;H:True;;",
        )

    def test_hidden_open_network(self):
        """Проверка скрытой открытой сети."""
        self.assertEqual(
            build_wifi_string("Hidden", "", "open", hidden=True),
            "WIFI:T:nopass;S:Hidden;H:True;;",
        )

    def test_security_normalization(self):
        """Проверка нормализации названия типа защиты."""
        for security in (
            "wpa",
            "WPA2",
            "WPA3",
            "  WPA2-Personal  ",
            "wPa3-PeRsOnAl",
        ):
            with self.subTest(security=security):
                self.assertEqual(
                    build_wifi_string("Home", "password123", security),
                    "WIFI:T:WPA;S:Home;P:password123;H:false;;",
                )

    def test_open_security_aliases(self):
        """Проверка допустимых обозначений открытой сети."""
        for security in (
            "nopass",
            "none",
            "open",
            "открытая",
            "открытая сеть",
        ):
            with self.subTest(security=security):
                self.assertEqual(
                    build_wifi_string("Guest", "", security),
                    "WIFI:T:nopass;S:Guest;H:false;;",
                )

    def test_escape_special_characters(self):
        """Проверка экранирования специальных символов."""
        self.assertEqual(
            build_wifi_string('Home;,:\\\"', 'Pass;,:\\\"'),
            r'WIFI:T:WPA;S:Home\;\,\:\\\";P:Pass\;\,\:\\\";H:false;;',
        )

    def test_unicode_characters(self):
        """Проверка поддержки символов Юникода."""
        self.assertEqual(
            build_wifi_string("Домашняя сеть", "МойПароль123"),
            "WIFI:T:WPA;S:Домашняя сеть;P:МойПароль123;H:false;;",
        )

    def test_empty_ssid(self):
        """Проверка недопустимого пустого названия сети."""
        for ssid in ("", "   ", "\t"):
            with self.subTest(ssid=ssid):
                with self.assertRaises(ValueError):
                    build_wifi_string(ssid, "password123")

    def test_empty_password(self):
        """Проверка отсутствующего пароля защищённой сети."""
        with self.assertRaises(ValueError):
            build_wifi_string("Home", "")

    def test_unsupported_security(self):
        """Проверка неподдерживаемых типов защиты."""
        for security in ("WEP", "WPA2-Enterprise", "unknown", ""):
            with self.subTest(security=security):
                with self.assertRaises(ValueError):
                    build_wifi_string("Home", "password123", security)


if __name__ == "__main__":
    unittest.main()