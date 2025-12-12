from collections import defaultdict
import re


class CatalogIndex:
    """
    Класс для индексации каталога товаров с целью ускорения поиска потенциальных дубликатов.

    Принцип работы:
    - Товары индексируются по нескольким признакам (бренд, категория, ключевые слова)
    - При поиске дубликатов для нового товара сначала отбираются релевантные кандидаты из индекса
    - Сравнение происходит только с отобранными кандидатами, а не со всем каталогом

    Структура индекса:
    1. by_brand: инвертированный индекс по брендам
    2. by_category: инвертированный индекс по категориям устройств
    3. by_keyword: инвертированный индекс по ключевым словам (цифры, модели)
    4. all_items: полный список товаров для резервного поиска
    """

    def __init__(self):
        # Индекс по брендам. Пример: {"xiaomi": [(id1, name1, tokens1, cat1, brand1), ...]}
        self.by_brand = defaultdict(list)

        # Индекс по категориям устройств. Пример: {"phone": [(id1, name1, tokens1, cat1, brand1), ...]}
        self.by_category = defaultdict(list)

        # Индекс по ключевым словам модели. Пример: {"note12": [(id1, name1, tokens1, cat1, brand1), ...]}
        self.by_keyword = defaultdict(list)

        # Полный список всех товаров в формате (id, name, tokens, category, brand)
        # Используется как резерв, когда индекс не находит достаточно кандидатов
        self.all_items = []

    def add_item(self, item_id, name, tokens, category, brand):
        """
        Добавляет товар во все индексы для последующего быстрого поиска.

        Args:
            item_id (str): Уникальный идентификатор товара
            name (str): Оригинальное название товара (используется для сравнения)
            tokens (list): Список нормализованных токенов названия товара
            category (str): Категория устройства (phone, tablet, watch и т.д.)
            brand (str): Основной бренд товара (после нормализации)

        Алгоритм добавления:
        1. Товар добавляется в общий список all_items
        2. Если указан бренд, товар добавляется в индекс по брендам
        3. Если указана категория, товар добавляется в индекс по категориям
        4. Для "интересного" токена товар добавляется в индекс по ключевым словам
        """
        # Сохраняем полную информацию о товаре в виде кортежа
        # Формат: (id, оригинальное_название, токены, категория, бренд)
        item = (item_id, name, tokens, category, brand)

        # 1. Добавление в общий список
        self.all_items.append(item)

        # 2. Индексация по бренду
        if brand:
            self.by_brand[brand].append(item)

        # 3. Индексация по категории устройства
        if category:
            self.by_category[category].append(item)

        # 4. Индексация по ключевым словам (цифрам и моделям)
        for token in tokens:
            if token.isdigit() or re.match(r'.*\d+.*', token):
                self.by_keyword[token].append(item)

    def get_candidates(self, tokens, category, brand, max_candidates=50):
        """
        Находит потенциальные дубликаты для нового товара на основе индексов.

        Args:
            tokens (list): Токены нового товара
            category (str): Категория нового товара
            brand (str): Бренд нового товара
            max_candidates (int): Максимальное количество возвращаемых кандидатов

        Returns:
            list: Список кандидатов в формате [(id, name, tokens, category, brand), ...]

        Алгоритм поиска кандидатов (приоритетный порядок):
        1. Поиск по бренду
        2. Поиск по категории
        3. Поиск по ключевым словам
        4. Резервный поиск: если кандидатов мало - возвращаем часть всех товаров
        """
        candidates = set()

        if brand and brand in self.by_brand:
            for item in self.by_brand[brand]:
                candidates.add(item[0])

        if category and len(candidates) < max_candidates // 2:
            for item in self.by_category[category]:
                candidates.add(item[0])  # Добавляем только ID

        for token in tokens:
            # Проверяем, есть ли этот токен в индексе ключевых слов
            if token in self.by_keyword and len(candidates) < max_candidates:
                # Добавляем все товары, содержащие этот токен
                for item in self.by_keyword[token]:
                    candidates.add(item[0])
                    # Прерываем поиск, если достигли максимального количества кандидатов
                    if len(candidates) >= max_candidates:
                        break
            # Прерываем внешний цикл, если достигли лимита
            if len(candidates) >= max_candidates:
                break

        # Если новый товар имеет уникальный бренд/модель, и индекс нашел мало кандидатов
        # Возвращаем все товары для полного сравнения (только для небольших каталогов)
        if len(candidates) < 10 and len(self.all_items) < 1000:
            return self.all_items
        else:
            result = []
            for item in self.all_items:
                if item[0] in candidates:
                    result.append(item)
            return result