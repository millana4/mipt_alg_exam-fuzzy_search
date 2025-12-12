"""
Модуль для нечеткого поиска и выявления дублирующихся товаров в маркетплейсе электроники.
Алгоритм находит потенциальные дубликаты среди новых товаров, сравнивая их
с существующим каталогом с учетом опечаток, синонимов и различных форматов записи.
"""

import re
import json
import unicodedata
from difflib import SequenceMatcher

from index import CatalogIndex
from marketplace_dicts import *

# Конфигурация
CATALOG_FILE = "catalog.txt"  # Файл с существующим каталогом товаров
NEW_FILE = "new_items.txt"  # Файл с новыми товарами для проверки
OUT_FILE = "duplicates.json"  # Файл для вывода результатов

SIMILARITY_THRESHOLD = 0.7  # Порог схожести для определения дубликатов
USE_PREPROCESSING = True  # Флаг включения предобработки текста

# =============================
# 1. НОРМАЛИЗАЦИЯ
# =============================

def normalize_text(text):
    """
    Выполняет нормализацию текстового описания товара.

    Приводит текст к единому формату: нижний регистр, удаление диакритики, очистка от пунктуации.

    Args:
        text (str): Исходное текстовое описание товара

    Returns:
        str: Нормализованная строка, готовая для дальнейшей обработки

    Example:
        normalize_text("Смартфон Xiaomi Redmi Note 12 Pro 8/256GB синий")
        'смартфон xiaomi redminote12pro 8_256gb синий'
    """
    if not USE_PREPROCESSING:
        return text.lower()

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
        list: Список отфильтрованных и нормализованных токенов, тип устройства и бренд

    Example:
        tokenize_and_filter("смартфон xiaomi redminote12pro 8_256gb синий")
        ['phone', 'xiaomi', 'redminote12pro', '8_256gb', 'blue'], 'phone', 'blue'
    """
    tokens = text.split()  # Разделение строки на отдельные слова/токены
    filtered = []  # Список для хранения обработанных токенов
    device_type = None
    main_brand = None

    for token in tokens:
        # Нормализация типа устройства. Пример: "телефон" → "phone"
        if token in DEVICE_CATEGORIES:
            token = DEVICE_CATEGORIES[token]
            if device_type is None:
                device_type = token
            filtered.append(token)
            continue

        # Удаление стоп-слов, не несущих уникальной информации о товаре
        if token in STOP_WORDS:
            continue

        # Нормализация цветов. Пример: "синий" → "blue"
        if token in COLOR_MAP:
            token = COLOR_MAP[token]

        # Нормализация брендов: подбренды приводятся к основным брендам
        if token in BRANDS:
            if token in ['mi', 'mijia']:  # Подбренды Xiaomi
                token = 'xiaomi'
            elif token == 'honor':  # Подбренд Huawei
                token = 'huawei'

            if main_brand is None:
                main_brand = token

        # Добавление обработанного токена в результирующий список
        filtered.append(token)

    return filtered, device_type, main_brand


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
        detect_device_category(['phone', 'xiaomi', 'redminote12pro'])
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
    Вычисляет сходство Джаро — Винклера между двумя строками.

    Args:
        s1 (str): Первая строка для сравнения
        s2 (str): Вторая строка для сравнения
        p (float): Коэффициент префикса (обычно 0.1)

    Returns:
        float: Значение схожести в диапазоне [0.0, 1.0]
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

    # Вычисление меры
    jaro = (matches / len(s1) + matches / len(s2) + (matches - transpositions) / matches) / 3.0

    # бонус за общий префикс
    prefix = 0
    min_len = min(len(s1), len(s2))
    while prefix < min_len and s1[prefix] == s2[prefix] and prefix < 4:
        prefix += 1

    winkler = jaro + (prefix * p * (1 - jaro))
    return min(winkler, 1.0)  # Ограничение значения 1.0


def token_sort_ratio(tokens1, tokens2):
    """
    Вычисляет схожесть на основе сортировки токенов.

    Метрика сортирует токены в алфавитном порядке перед сравнением,
    что делает ее нечувствительной к порядку слов в описании.

    Args:
        tokens1 (list): Первый список токенов
        tokens2 (list): Второй список токенов

    Returns:
        float: Значение схожести в диапазоне [0.0, 1.0]

    Example:
        token_sort_ratio(['xiaomi', 'redmi', 'note12'], ['redmi', 'note12', 'xiaomi'])
        1.0  # После сортировки оба списка идентичны
    """
    sorted1 = ' '.join(sorted(tokens1))  # Сортировка и объединение токенов
    sorted2 = ' '.join(sorted(tokens2))

    if not sorted1 or not sorted2:
        return 0.0

    # Сравнение отсортированных строк
    return SequenceMatcher(None, sorted1, sorted2).ratio()


def token_set_ratio(tokens1, tokens2):
    """
    Вычисляет схожесть на основе множеств токенов.

    Метрика работает с множествами токенов, что делает ее устойчивой к дублированию слов.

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
    """.
    Метрика ищет наилучшее совпадение подстроки более короткой строки
    в более длинной строке. Полезна, когда одно описание содержит
    дополнительную информацию по сравнению с другим.

    Args:
        tokens1 (list): Первый список токенов
        tokens2 (list): Второй список токенов

    Returns:
        float: Значение схожести в диапазоне [0.0, 1.0]

    Example:
        partial_ratio(['xiaomi', 'redmi'], ['xiaomi', 'redmi', 'note12'])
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

    Алгоритм:
        1. Нормализация и токенизация обоих названий
        2. Определение категорий устройств
        3. Применение штрафа за разные категории (если определены)
        4. Вычисление четырех метрик схожести
        5. Линейная комбинация метрик с весами
        6. Применение штрафа и возврат результата

    Веса:
        - Token Set Ratio:    35% (самый важный - совпадение токенов)
        - Token Sort Ratio:   25% (учитывает порядок слов)
        - Partial Ratio:      20% (частичные совпадения)
        - Jaro-Winkler:       20% (опечатки и небольшие различия)
    """
    # Нормализация и токенизация
    norm1 = normalize_text(name1)
    norm2 = normalize_text(name2)

    # Получаем кортежи (tokens, category, brand)
    result1 = tokenize_and_filter(norm1)
    result2 = tokenize_and_filter(norm2)

    # Извлекаем токены из кортежей
    tokens1 = result1[0]  # Первый элемент - список токенов
    tokens2 = result2[0]

    # Проверка наличия токенов после фильтрации
    if not tokens1 or not tokens2:
        return 0.0

    # Определение категорий устройств
    cat1 = result1[1] if len(result1) > 1 else None  # Второй элемент - категория
    cat2 = result2[1] if len(result2) > 1 else None

    # Применение штрафа за разные категории
    category_penalty = 1.0
    if cat1 and cat2 and cat1 != cat2:
        category_penalty = 0.3

    # Вычисление метрик схожести
    tsr = token_sort_ratio(tokens1, tokens2)
    tset = token_set_ratio(tokens1, tokens2)
    jw = jaro_winkler_similarity(norm1, norm2)
    pr = partial_ratio(tokens1, tokens2)

    # Линейная комбинация метрик с весами
    final_score = (
            0.25 * tsr +  # Порядок слов: 25%
            0.35 * tset +  # Множества токенов: 35%
            0.20 * jw +  # Опечатки: 20%
            0.20 * pr  # Частичные совпадения: 20%
    )

    # Применение штрафа за разные категории
    final_score = final_score * category_penalty

    # Ограничение значения 1.0 (на случай превышения из-за округления)
    return min(final_score, 1.0)


# =============================
# 4. ФУНКЦИИ ВВОДА-ВЫВОДА
# =============================

def read_items(path):
    """Читает файл с товарами и преобразует его в словарь."""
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
    Основная функция программы для поиска дубликатов товаров.

    Алгоритм работает в три этапа:
    1. Загрузка и предобработка данных
    2. Построение индекса каталога для ускорения поиска
    3. Поиск дубликатов с использованием индекса и метрик схожести

    Returns:
        None
    """
    catalog = read_items(CATALOG_FILE)
    new = read_items(NEW_FILE)

    print(f"Поиск дубликатов с порогом {SIMILARITY_THRESHOLD}...")
    print(f"Каталог: {len(catalog)} товаров")
    print(f"Новые: {len(new)} товаров")

    print("Построение индекса каталога...")
    index = CatalogIndex()

    # Обработка каждого товара каталога и добавление в индекс
    for cid, cname in catalog.items():
        # Нормализация текста
        norm_cname = normalize_text(cname)

        # Токенизация и фильтрация:
        tokens, category, brand = tokenize_and_filter(norm_cname)

        # Добавление товара в индекс для быстрого поиска
        index.add_item(cid, cname, tokens, category, brand)

    # Словарь для хранения результатов
    out = {}

    # Обработка каждого нового товара
    for nid, nname in new.items():
        matches = []

        norm_nname = normalize_text(nname)
        tokens_n, category_n, brand_n = tokenize_and_filter(norm_nname)

        # Если после фильтрации не осталось токенов, пропускаем товар
        if not tokens_n:
            out[nid] = []
            continue

        # Получаем только релевантных кандидатов для сравнения
        candidates = index.get_candidates(tokens_n, category_n, brand_n)

        # Для каждого кандидата вычисляем меру схожести
        for cid, cname, tokens_c, category_c, brand_c in candidates:
            if brand_n and brand_c and brand_n != brand_c:
                continue

            # Вычисление итоговой меры схожести между новым товаром и кандидатом
            s = combined_similarity(nname, cname)

            # Если схожесть превышает порог, добавляем кандидата в результаты
            if s >= SIMILARITY_THRESHOLD:
                matches.append({
                    "catalog_id": cid,
                    "similarity_score": round(s, 3)
                })

        # Сохранение результатов для текущего нового товара
        out[nid] = matches

        if matches:
            print(f"  {nid}: найдено {len(matches)} совпадений (проверено {len(candidates)} кандидатов)")
        else:
            print(f"  {nid}: совпадений не найдено")


    with open(OUT_FILE, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print(f"\nРезультаты сохранены в {OUT_FILE}")

if __name__ == "__main__":
    main()
