# Множество известных брендов для быстрого поиска
BRANDS = {
    "xiaomi", "huawei", "redmi", "irbis", "asus", "lenovo",
    "apple", "samsung", "honor", "mijia", "mi"
}

# Словарь для приведения различных названий цветов к единому написанию
COLOR_MAP = {
    "black": "black", "черный": "black", "чёрный": "black", "блэк": "black",
    "white": "white", "белый": "white", "вайт": "white",
    "blue": "blue", "синий": "blue", "блю": "blue",
    "red": "red", "красный": "red", "ред": "red",
    "gray": "gray", "grey": "gray", "серый": "gray",
    "green": "green", "зеленый": "green", "зелёный": "green",
    "gold": "gold", "золотой": "gold", "голд": "gold",
    "silver": "silver", "серебряный": "silver", "сильвер": "silver",
    "pink": "pink", "розовый": "pink",
    "purple": "purple", "фиолетовый": "purple", "пурпл": "purple", "пeрпл": "purple"
}

# Словарь категорий устройств. Приводит различные синонимы к одному написанию
DEVICE_CATEGORIES = {
    # Телефоны/смартфоны
    "смартфон": "phone", "телефон": "phone", "smartphone": "phone",
    "phone": "phone", "андроид": "phone", "android": "phone", "ios": "phone",

    # Планшеты
    "планшет": "tablet", "планшета": "tablet", "tablet": "tablet",
    "планшетный": "tablet",

    # Часы/браслеты
    "часы": "watch", "watch": "watch", "браслет": "watch", "band": "watch",
    "fit": "watch", "smartwatch": "watch",

    # Роботы-пылесосы
    "робот": "vacuum", "пылесос": "vacuum", "vacuum": "vacuum",
    "cleaner": "vacuum", "уборщик": "vacuum",

    # Наушники
    "наушники": "headphones", "headphones": "headphones", "buds": "headphones",
    "ear": "headphones", "tws": "headphones",

    # Ноутбуки
    "ноутбук": "laptop", "laptop": "laptop", "notebook": "laptop"
}

# Множество стоп-слов, которые удаляются при токенизации
# Эти слова не несут уникальной информации о товаре
STOP_WORDS = {
    "новый", "new", "оригинал", "original", "официальный",
    "версия", "version", "модель", "model", "устройство", "device",
    "dual", "sim", "lte", "wi-fi", "bluetooth",
    '"', "''", "емкость", "батарея", "аккумулятор",
    "память", "оперативная", "встроенная",
    "экран", "screen", "display", "камера", "camera", "гаджет"
}

# Список регулярных выражений для нормализации модельных названий
# Приводит различные форматы записи моделей к единому виду
MODEL_PATTERNS = [
    (r'(\w+)\s*note\s*(\d+)', r'\1note\2'),  # "redmi note 12" → "redminote12"
    (r'(\w+)\s*redmi\s*(\d+)', r'redmi\2'),  # "xiaomi redmi 12" → "redmi12"
    (r'(\w+)\s*poco\s*(\d+)', r'poco\2'),  # "xiaomi poco 12" → "poco12"
    (r'(\w+)\s*(\d+)\s*pro', r'\1\2pro'),  # "p60 pro" → "p60pro"
    (r'(\w+)\s*(\d+)\s*plus', r'\1\2+'),  # "s10 plus" → "s10+"
    (r'(\w+)\s*(\d+)\s*lite', r'\1\2lite'),  # "a20 lite" → "a20lite"
    (r'(\w+)\s*(\d+)\s*max', r'\1\2max'),  # "note 12 max" → "note12max"
    (r'(\w+)\s*(\d+)\s*ultra', r'\1\2ultra'),  # "s24 ultra" → "s24ultra"
]