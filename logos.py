import os
import shutil

from typing import Callable, Optional
from pathlib import Path
from PIL import Image

import config




def get_logo_files() -> list[str]:
    """Возвращает отсортированный список доступных файлов логотипов."""
    config.ensure_data_dirs()

    allowed_ext = {".png", ".jpg", ".jpeg", ".webp"}
    files = []

    for name in os.listdir(config.LOGOS_DIR):
        path = os.path.join(config.LOGOS_DIR, name)
        if os.path.isfile(path):
            ext = os.path.splitext(name)[1].lower()
            if ext in allowed_ext:
                files.append(name)

    files.sort()
    return files


def add_logo_file(source_path: str | Path) -> Path:
    """Проверяет и копирует изображение в каталог логотипов."""
    source = Path(source_path)

    allowed_ext = {".png", ".jpg", ".jpeg", ".webp"}

    if source.suffix.lower() not in allowed_ext:
        raise ValueError("Неподдерживаемый формат изображения.")

    if not source.is_file():
        raise FileNotFoundError("Файл изображения не найден.")

    try:
        with Image.open(source) as image:
            image.verify()
    except (OSError, ValueError, SyntaxError) as error:
        raise ValueError(
            "Файл не является корректным изображением."
        ) from error

    config.ensure_data_dirs()

    destination = Path(config.LOGOS_DIR) / source.name

    if destination.exists():
        raise FileExistsError(
            f"Логотип «{source.name}» уже существует."
        )

    shutil.copy2(source, destination)

    return destination


def delete_logo_file(filename: str) -> None:
    """Удаляет указанный файл из каталога логотипов."""
    allowed_ext = {".png", ".jpg", ".jpeg", ".webp"}

    if not filename or "/" in filename or "\\" in filename:
        raise ValueError("Недопустимое имя файла логотипа.")

    if Path(filename).name != filename:
        raise ValueError("Недопустимое имя файла логотипа.")

    if Path(filename).suffix.lower() not in allowed_ext:
        raise ValueError("Неподдерживаемый формат изображения.")

    logos_dir = Path(config.LOGOS_DIR).resolve()
    logo_path = logos_dir / filename

    if logo_path.is_symlink():
        raise ValueError("Удаление символических ссылок запрещено.")

    if logo_path.resolve().parent != logos_dir:
        raise ValueError(
            "Файл находится за пределами каталога логотипов."
        )

    if not logo_path.is_file():
        raise FileNotFoundError(
            f"Логотип «{filename}» не найден."
        )

    logo_path.unlink()


def choose_logo_file(clear: Callable[[], None], pause: Callable[[], None]) -> Optional[str]:
    logos = get_logo_files()

    if not logos:
        print("\n[!] В папке assets/logos нет подходящих логотипов.")
        print(f"Папка: {config.LOGOS_DIR}")
        print("Поддерживаются: .png, .jpg, .jpeg, .webp")
        pause()
        return None

    while True:
        clear()
        print("=== Выбор логотипа ===\n")
        print("0. Без логотипа\n")

        for i, logo_name in enumerate(logos, start=1):
            print(f"{i}. {logo_name}")

        choice = input("\nВыбор: ").strip()

        if choice == "0":
            return None

        if choice.isdigit():
            idx = int(choice)
            if 1 <= idx <= len(logos):
                return os.path.join(config.LOGOS_DIR, logos[idx - 1])

        print("\nНеверный выбор.")
        pause()


def logos_menu(clear: Callable[[], None], pause: Callable[[], None]) -> None:
    while True:
        clear()
        logos = get_logo_files()

        print("=== Логотипы ===\n")
        print(f"Папка логотипов: {config.LOGOS_DIR}\n")

        if logos:
            print("Найденные логотипы:")
            for i, logo_name in enumerate(logos, start=1):
                print(f"{i}. {logo_name}")
        else:
            print("Логотипов пока нет.")

        print("\n1. Открыть папку logos")
        print("2. Обновить список")
        print("3. Назад\n")

        choice = input("Выбор: ").strip()

        if choice == "1":
            try:
                os.startfile(config.LOGOS_DIR)  # Windows
            except AttributeError:
                print("\n[!] Автооткрытие папки поддерживается только в Windows.")
                pause()
            except Exception as e:
                print(f"\n[!] Не удалось открыть папку: {e}")
                pause()

        elif choice == "2":
            continue

        elif choice == "3":
            break
