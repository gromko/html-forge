import os
from io import BytesIO
from modules.utilities import list_files


def load_icons(directory, file_list):
    """
    Створює словник іконок:
    'назва_файлу' -> 'шлях/до/файлу'
    """
    return {file: os.path.join(directory, file) for file in file_list}


# Автоматично завантажуємо всі PNG з папки icons/
icons = load_icons('icons/', list_files('icons/', '.png'))


def icon(name, dataset=icons):
    """
    Повертає BytesIO з файла іконки.
    Використовується у кнопках/панелях.
    """
    path = dataset[name]
    with open(path, 'rb') as f:
        return BytesIO(f.read())


if __name__ == '__main__':
    # Тест: вивести список доступних іконок
    print("Available icons:", list(icons.keys()))
