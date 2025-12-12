"""
Модуль для нечеткого поиска и выявления дублирующихся товаров в маркетплейсе.
Алгоритм находит потенциальные дубликаты среди новых товаров, сравнивая их
с существующим каталогом с учетом опечаток, синонимов и различных форматов записи.
"""

import re
import json
import unicodedata
from difflib import SequenceMatcher

# Конфигурационные параметры
CATALOG_FILE = "catalog.txt"  # Файл с существующим каталогом товаров
NEW_FILE = "new_items.txt"  # Файл с новыми товарами для проверки
OUT_FILE = "duplicates.json"  # Файл для вывода результатов
THRESH = 0.7  # Порог схожести для определения дубликатов
USE_PREPROCESSING = True  # Флаг включения предобработки текста

# =============================
# 1. СЛОВАРИ ДЛЯ НОРМАЛИЗАЦИИ
# =============================

# Множество известных брендов для быстрого поиска
BRANDS = {
    "xiaomi", "huawei", "redmi", "irbis", "asus", "lenovo",
    "apple", "samsung", "honor", "mijia", "mi"
}

# Словарь для приведения различных названий цветов к единому английскому формату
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
    "purple": "purple", "фиолетовый": "purple", "пурпл": "purple"
}

# Словарь категорий устройств для определения типа товара
# Используется для штрафования сравнений между разными типами устройств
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

# Словарь для нормализации типов устройств к единому формату
# Приводит различные синонимы к стандартным категориям
DEVICE_TYPE_MAP = {
    # Телефоны → "phone"
    "телефон": "phone", "смартфон": "phone", "smartphone": "phone",
    "phone": "phone", "андроид": "phone", "android": "phone", "ios": "phone",

    # Планшеты → "tablet"
    "планшет": "tablet", "планшета": "tablet", "tablet": "tablet",
    "планшетный": "tablet",

    # Часы → "watch"
    "часы": "watch", "watch": "watch", "браслет": "watch", "band": "watch",
    "fit": "watch", "smartwatch": "watch",

    # Роботы-пылесосы → "vacuum"
    "робот": "vacuum", "пылесос": "vacuum", "vacuum": "vacuum",
    "cleaner": "vacuum", "уборщик": "vacuum",

    # Наушники → "headphones"
    "наушники": "headphones", "headphones": "headphones", "buds": "headphones",
    "ear": "headphones", "tws": "headphones",

    # Ноутбуки → "laptop"
    "ноутбук": "laptop", "laptop": "laptop", "notebook": "laptop"
}

# Множество стоп-слов, которые удаляются при токенизации
# Эти слова не несут уникальной информации о товаре
STOP_WORDS = {
    "новый", "new", "оригинал", "original", "официальный",
    "версия", "version", "модель", "model", "устройство", "device",
    "dual", "sim", "lte", "wi-fi", "bluetooth",
    "дюйм", "inch", '"', "''", "емкость", "батарея", "аккумулятор",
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


def normalize_text(text):
    """
    Выполняет нормализацию текстового описания товара.

    Приводит текст к единому формату: нижний регистр, удаление диакритики,
    нормализация спецификаций (память, модели), очистка от пунктуации.

    Args:
        text (str): Исходное текстовое описание товара

    Returns:
        str: Нормализованная строка, готовая для дальнейшей обработки

    Example:
        >>> normalize_text("Смартфон Xiaomi Redmi Note 12 Pro 8/256GB синий")
        'смартфон xiaomi redminote12pro 8_256gb синий'
    """
    if not USE_PREPROCESSING:
        return text.lower()

    # Приведение к нижнему регистру для регистронезависимого сравнения
    text = text.lower()

    # Нормализация Unicode: удаление диакритических знаков
    text = unicodedata.normalize('NFKD', text)
    text = ''.join(c for c in text if not unicodedata.combining(c))

    # Замена специальных символов на текстовые эквиваленты
    text = text.replace('"', 'дюйм')  # Замена дюймовых символов
    text = text.replace("''", 'дюйм')  # Альтернативный формат дюймов
    text = text.replace('\\', ' ')  # Замена обратных слешей
    text = text.replace('/', ' ')  # Замена слешей для разделения чисел

    # Нормализация формата записи объема памяти
    # Преобразует "8/256GB", "8 256 ГБ", "8\\256гб" → "8_256gb"
    text = re.sub(r'(\d+)\s*[/\\]?\s*(\d+)\s*(gb|гб)?', r'\1_\2gb', text)

    # Применение паттернов для нормализации модельных названий
    for pattern, replacement in MODEL_PATTERNS:
        text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)

    # Удаление всей пунктуации, кроме букв, цифр, подчеркиваний и пробелов
    text = re.sub(r'[^\w\s]', ' ', text)

    # Удаление лишних пробелов и обрезка строки
    text = re.sub(r'\s+', ' ', text).strip()

    return text


def tokenize_and_filter(text):
    """
    Разбивает нормализованный текст на токены и выполняет их фильтрацию.

    Процесс включает:
    1. Нормализацию типов устройств (синонимы → стандартные категории)
    2. Удаление стоп-слов
    3. Нормализацию цветов (русские → английские)
    4. Нормализацию брендов (подбренды → основные бренды)

    Args:
        text (str): Нормализованная строка из функции normalize_text()

    Returns:
        list: Список отфильтрованных и нормализованных токенов

    Example:
        >>> tokenize_and_filter("смартфон xiaomi redminote12pro 8_256gb синий")
        ['phone', 'xiaomi', 'redminote12pro', '8_256gb', 'blue']
    """
    tokens = text.split()  # Разделение строки на отдельные слова/токены
    filtered = []  # Список для хранения обработанных токенов

    for token in tokens:
        # Нормализация типа устройства: различные синонимы → стандартные категории
        if token in DEVICE_TYPE_MAP:
            token = DEVICE_TYPE_MAP[token]  # Пример: "телефон" → "phone"
            filtered.append(token)  # Сохраняем нормализованный тип
            continue  # Переходим к следующему токену

        # Удаление стоп-слов (общих слов, не несущих уникальной информации)
        if token in STOP_WORDS:
            continue  # Пропускаем этот токен

        # Нормализация цветов: русские названия → английские эквиваленты
        if token in COLOR_MAP:
            token = COLOR_MAP[token]  # Пример: "синий" → "blue"

        # Нормализация брендов: подбренды приводятся к основным брендам
        if token in BRANDS:
            if token in ['mi', 'mijia']:  # Подбренды Xiaomi
                token = 'xiaomi'
            elif token == 'honor':  # Подбренд Huawei
                token = 'huawei'

        # Добавление обработанного токена в результирующий список
        filtered.append(token)

    return filtered


def detect_device_category(tokens):
    """
    Определяет категорию устройства на основе его токенов.

    Категория используется для предотвращения ложных совпадений между
    разными типами устройств (например, телефон и часы одного бренда).

    Args:
        tokens (list): Список токенов, полученных из tokenize_and_filter()

    Returns:
        str or None: Категория устройства ('phone', 'tablet', 'watch', etc.)
                     или None, если категория не определена

    Example:
        >>> detect_device_category(['phone', 'xiaomi', 'redminote12pro'])
        'phone'
    """
    for token in tokens:
        if token in DEVICE_CATEGORIES:
            return DEVICE_CATEGORIES[token]
    return None  # Категория не определена


# =============================
# 2. МЕТРИКИ СХОЖЕСТИ ДЛЯ КОРОТКИХ ТЕКСТОВ
# =============================

def jaro_winkler_similarity(s1, s2, p=0.1):
    """
    Вычисляет меру схожести Jaro-Winkler между двумя строками.

    Jaro-Winkler - это метрика, хорошо работающая с опечатками и
    небольшими различиями в написании. Дает бонус за совпадение префиксов.

    Args:
        s1 (str): Первая строка для сравнения
        s2 (str): Вторая строка для сравнения
        p (float): Коэффициент префикса (обычно 0.1)

    Returns:
        float: Значение схожести в диапазоне [0.0, 1.0]

    Reference:
        https://en.wikipedia.org/wiki/Jaro%E2%80%93Winkler_distance
    """
    if not s1 or not s2:
        return 0.0

    # Инициализация массивов для отслеживания совпадений
    s1_matches = [False] * len(s1)
    s2_matches = [False] * len(s2)

    # Вычисление максимального расстояния для совпадений
    match_distance = max(len(s1), len(s2)) // 2 - 1
    matches = 0  # Количество совпадающих символов
    transpositions = 0  # Количество транспозиций (перестановок)

    # Поиск совпадающих символов с учетом допустимого расстояния
    for i in range(len(s1)):
        start = max(0, i - match_distance)
        end = min(i + match_distance + 1, len(s2))

        for j in range(start, end):
            if not s2_matches[j] and s1[i] == s2[j]:
                s1_matches[i] = True
                s2_matches[j] = True
                matches += 1
                break

    if matches == 0:
        return 0.0

    # Подсчет транспозиций (символы, которые совпали, но в разном порядке)
    k = 0
    for i in range(len(s1)):
        if s1_matches[i]:
            while not s2_matches[k]:
                k += 1
            if s1[i] != s2[k]:
                transpositions += 1
            k += 1

    transpositions = transpositions // 2

    # Вычисление меры Jaro
    jaro = (matches / len(s1) + matches / len(s2) + (matches - transpositions) / matches) / 3.0

    # Winkler modification: бонус за общий префикс
    prefix = 0
    min_len = min(len(s1), len(s2))
    while prefix < min_len and s1[prefix] == s2[prefix] and prefix < 4:
        prefix += 1

    winkler = jaro + (prefix * p * (1 - jaro))
    return min(winkler, 1.0)  # Ограничение значения 1.0


def token_sort_ratio(tokens1, tokens2):
    """
    Вычисляет схожесть на основе сортировки токенов (Token Sort Ratio).

    Метрика сортирует токены в алфавитном порядке перед сравнением,
    что делает ее нечувствительной к порядку слов в описании.

    Args:
        tokens1 (list): Первый список токенов
        tokens2 (list): Второй список токенов

    Returns:
        float: Значение схожести в диапазоне [0.0, 1.0]

    Example:
        >>> token_sort_ratio(['xiaomi', 'redmi', 'note12'], ['redmi', 'note12', 'xiaomi'])
        1.0  # После сортировки оба списка идентичны
    """
    sorted1 = ' '.join(sorted(tokens1))  # Сортировка и объединение токенов
    sorted2 = ' '.join(sorted(tokens2))

    if not sorted1 or not sorted2:
        return 0.0

    # Использование SequenceMatcher для сравнения отсортированных строк
    return SequenceMatcher(None, sorted1, sorted2).ratio()


def token_set_ratio(tokens1, tokens2):
    """
    Вычисляет схожесть на основе множеств токенов (Token Set Ratio).

    Метрика работает с множествами токенов, что делает ее устойчивой
    к дублированию слов и фокусируется на уникальных характеристиках товара.
    Это наиболее важная метрика для задачи поиска дубликатов товаров.

    Args:
        tokens1 (list): Первый список токенов
        tokens2 (list): Второй список токенов

    Returns:
        float: Значение схожести в диапазоне [0.0, 1.0]

    Algorithm:
        1. Создание множеств из токенов
        2. Вычисление пересечения и разностей
        3. Сравнение различных комбинаций:
           - пересечение vs пересечение + разность1
           - пересечение vs пересечение + разность2
           - (пересечение+разность1) vs (пересечение+разность2)
        4. Возврат максимального значения из трех сравнений
    """
    set1 = set(tokens1)
    set2 = set(tokens2)

    if not set1 or not set2:
        return 0.0

    intersection = set1 & set2  # Общие токены
    diff1 = set1 - set2  # Уникальные токены в первом наборе
    diff2 = set2 - set1  # Уникальные токены во втором наборе

    # Создание строк для сравнения
    intersect_str = ' '.join(sorted(intersection))
    diff1_str = ' '.join(sorted(diff1))
    diff2_str = ' '.join(sorted(diff2))

    if not intersect_str:
        return 0.0

    # Формирование комбинаций для сравнения
    combo1 = f"{intersect_str} {diff1_str}".strip()
    combo2 = f"{intersect_str} {diff2_str}".strip()

    # Вычисление трех различных мер схожести
    ratio1 = SequenceMatcher(None, intersect_str, combo1).ratio()
    ratio2 = SequenceMatcher(None, intersect_str, combo2).ratio()
    ratio3 = SequenceMatcher(None, combo1, combo2).ratio()

    # Возврат максимального значения
    return max(ratio1, ratio2, ratio3)


def partial_ratio(tokens1, tokens2):
    """
    Вычисляет частичную схожесть (Partial Ratio).

    Метрика ищет наилучшее совпадение подстроки более короткой строки
    в более длинной строке. Полезна, когда одно описание содержит
    дополнительную информацию по сравнению с другим.

    Args:
        tokens1 (list): Первый список токенов
        tokens2 (list): Второй список токенов

    Returns:
        float: Значение схожести в диапазоне [0.0, 1.0]

    Example:
        >>> partial_ratio(['xiaomi', 'redmi'], ['xiaomi', 'redmi', 'note12'])
        1.0  # Первая строка полностью содержится во второй
    """
    str1 = ' '.join(tokens1)
    str2 = ' '.join(tokens2)

    # Определение более короткой и более длинной строк
    if len(str2) < len(str1):
        str1, str2 = str2, str1

    len1, len2 = len(str1), len(str2)

    best_score = 0.0
    # Скользящее окно: поиск наилучшего совпадения подстроки
    for i in range(len2 - len1 + 1):
        substring = str2[i:i + len1]
        score = SequenceMatcher(None, str1, substring).ratio()
        if score > best_score:
            best_score = score
            # Оптимизация: прерывание при практически точном совпадении
            if best_score > 0.99:
                break

    return best_score


# =============================
# 3. КОМБИНИРОВАННАЯ МЕТРИКА С УЧЕТОМ КАТЕГОРИЙ
# =============================

def combined_similarity(name1, name2):
    """
    Вычисляет итоговую меру схожести между двумя товарами.

    Объединяет четыре различных метрики схожести с учетом весов,
    а также применяет штраф за сравнение товаров разных категорий.

    Args:
        name1 (str): Название первого товара
        name2 (str): Название второго товара

    Returns:
        float: Итоговое значение схожести в диапазоне [0.0, 1.0]

    Workflow:
        1. Нормализация и токенизация обоих названий
        2. Определение категорий устройств
        3. Применение штрафа за разные категории (если определены)
        4. Вычисление четырех метрик схожести
        5. Линейная комбинация метрик с весами
        6. Применение штрафа и возврат результата

    Weights:
        - Token Set Ratio:    35% (самый важный для маркетплейса)
        - Token Sort Ratio:   25% (учитывает порядок слов)
        - Partial Ratio:      20% (частичные совпадения)
        - Jaro-Winkler:       20% (опечатки и небольшие различия)
    """
    # Шаг 1: Нормализация и токенизация
    norm1 = normalize_text(name1)
    norm2 = normalize_text(name2)

    tokens1 = tokenize_and_filter(norm1)
    tokens2 = tokenize_and_filter(norm2)

    # Проверка наличия токенов после фильтрации
    if not tokens1 or not tokens2:
        return 0.0

    # Шаг 2: Определение категорий устройств
    cat1 = detect_device_category(tokens1)
    cat2 = detect_device_category(tokens2)

    # Шаг 3: Применение штрафа за разные категории
    # Штраф применяется только если ОБЕ категории определены и РАЗНЫЕ
    category_penalty = 1.0
    if cat1 and cat2 and cat1 != cat2:
        category_penalty = 0.3  # Снижение на 70% для разных категорий

    # Шаг 4: Вычисление четырех метрик схожести
    # 1. Token Sort Ratio - устойчивость к перестановке слов
    tsr = token_sort_ratio(tokens1, tokens2)

    # 2. Token Set Ratio - наиболее важная метрика для товаров
    tset = token_set_ratio(tokens1, tokens2)

    # 3. Jaro-Winkler - устойчивость к опечаткам
    jw = jaro_winkler_similarity(norm1, norm2)

    # 4. Partial Ratio - поиск частичных совпадений
    pr = partial_ratio(tokens1, tokens2)

    # Шаг 5: Линейная комбинация метрик с весами
    final_score = (
            0.25 * tsr +  # Порядок слов: 25%
            0.35 * tset +  # Множества токенов: 35% (наиболее важно)
            0.20 * jw +  # Опечатки: 20%
            0.20 * pr  # Частичные совпадения: 20%
    )

    # Шаг 6: Применение штрафа за разные категории
    final_score = final_score * category_penalty

    # Ограничение значения 1.0 (на случай превышения из-за округления)
    return min(final_score, 1.0)


# =============================
# 4. ФУНКЦИИ ВВОДА-ВЫВОДА
# =============================

def read_items(path):
    """
    Читает файл с товарами и преобразует его в словарь.

    Поддерживает два формата разделителя: табуляция или пробел.
    Первый элемент строки - идентификатор товара, остальное - название.

    Args:
        path (str): Путь к файлу с товарами

    Returns:
        dict: Словарь {идентификатор: название_товара}

    Raises:
        FileNotFoundError: Если файл не существует
        IOError: При ошибках чтения файла

    File format:
        ID1\tНазвание товара 1
        ID2\tНазвание товара 2
        или
        ID1 Название товара 1
        ID2 Название товара 2
    """
    res = {}
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:  # Пропуск пустых строк
                continue

            # Определение разделителя: табуляция или первый пробел
            if "\t" in line:
                id_, name = line.split("\t", 1)
            else:
                id_, name = line.split(" ", 1)

            res[id_] = name
    return res


def main():
    """
    Основная функция программы.

    Выполняет полный цикл поиска дубликатов:
    1. Загрузка данных из файлов
    2. Попарное сравнение новых товаров с каталогом
    3. Фильтрация результатов по порогу схожести
    4. Сохранение результатов в JSON файл
    5. Вывод статистики выполнения

    Returns:
        None
    """
    # Загрузка данных
    catalog = read_items(CATALOG_FILE)
    new = read_items(NEW_FILE)

    # Вывод информации о загруженных данных
    print(f"Поиск дубликатов с порогом {THRESH}...")
    print(f"Каталог: {len(catalog)} товаров")
    print(f"Новые: {len(new)} товаров")

    out = {}  # Словарь для хранения результатов

    # Основной цикл сравнения
    for nid, nname in new.items():
        matches = []

        # Сравнение текущего нового товара со всем каталогом
        for cid, cname in catalog.items():
            s = combined_similarity(nname, cname)

            # Добавление совпадения, если превышен порог
            if s >= THRESH:
                matches.append({
                    "catalog_id": cid,
                    "similarity_score": round(s, 3)  # Округление до 3 знаков
                })

        out[nid] = matches

        # Вывод прогресса обработки
        if matches:
            print(f"  {nid}: найдено {len(matches)} совпадений")
        else:
            print(f"  {nid}: совпадений не найдено")

    # Сохранение результатов в JSON файл
    with open(OUT_FILE, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print(f"\nРезультаты сохранены в {OUT_FILE}")


if __name__ == "__main__":
    """
    Точка входа в программу.
    Запускает основную функцию при прямом выполнении скрипта.
    """
    main()