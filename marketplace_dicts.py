# Глобальные словари синонимов
COLOR_SYNONYMS = {
    frozenset({'black', 'черный'}),
    frozenset({'синий', 'blue'}),
    frozenset({'red', 'красный'}),
    frozenset({'white', 'белый'}),
    frozenset({'серебристый', 'серебро'}),
}

DEVICE_SYNONYMS = {
    frozenset({'телефон', 'смартфон'}),
    frozenset({'робот-пылесос', 'пылесос'}),
    frozenset({'robot', 'пылесос'}),
    frozenset({'vacuum', 'пылесос'}),
    frozenset({'cleaner', 'пылесос'}),
    frozenset({'vacuumcleaner', 'пылесос'}),
    frozenset({'watch', 'часы'}),
    frozenset({'планшет', 'таблет'}),
    frozenset({'тв', 'телевизор'}),
    frozenset({'холод', 'холодильник'}),
    frozenset({'стиралка', 'стиральная'}),
    frozenset({'кондей', 'кондиционер'}),
    frozenset({'микроволновка', 'микроволновая'}),
    frozenset({'печь', 'микроволновая'}),
    frozenset({'чайник', 'электрочайник'}),
}

COLOR_CANON = {
    'black': 'black', 'черный': 'black', 'чёрный': 'black',
    'white': 'white', 'белый': 'white',
    'blue': 'blue', 'синий': 'blue',
    'red': 'red', 'красный': 'red',
    'green': 'green', 'зеленый': 'green',
}

# Множества для быстрого поиска
ALL_BRANDS = {
    'xiaomi', 'samsung', 'huawei', 'apple', 'bose', 'jbl', 'sony',
    'sennheiser', 'philips', 'bosch', 'lg', 'electrolux', 'dyson',
    'tefal', 'braun', 'asus', 'lenovo', 'hp', 'dell', 'acer', 'garmin',
    'redmi', 'mijia', 'honor', 'rog', 'oneplus', 'google', 'nothing',
    'msi', 'irbis', 'logitech', 'keychron', 'steelseries', 'xbox',
    'epson', 'canon', 'nikon', 'gopro', 'dji', 'anker', 'tp-link',
    'yeelight', 'kasa', 'ugreen', 'sandisk', 'fluke', 'flir',
    'hyundai', 'apc', 'ninja', 'cuisinart', 'thermos', 'contigo',
    'zojirushi', 'temtop', 'escort', 'dewalt', 'makita', 'telwin',
    'wahl', 'babyliss', 'ninebot', 'segway', 'eltreco', 'stadlerform',
    'ballu', 'timberk', 'keenetic', 'manfrotto', 'godox', 'syma',
    'soehnle', 'franke', 'gorenje', 'elica', 'ariston', 'karcher',
    'kenwood', 'moulinex', 'russell', 'redmond', 'delonghi'
}

DEVICE_TYPES = {
    'планшет', 'смартфон', 'ноутбук', 'часы', 'пылесос', 'наушники',
    'монитор', 'телевизор', 'холодильник', 'стиральная', 'микроволновка',
    'кофемашина', 'посудомойка', 'кондиционер', 'роутер', 'принтер',
    'вебкамера', 'клавиатура', 'мышь', 'джойстик', 'коврик', 'вентилятор',
    'обогреватель', 'увлажнитель', 'осушитель', 'массажер', 'весы',
    'термометр', 'диффузор', 'самокат', 'велосипед', 'триммер',
    'эпилятор', 'щипцы', 'машинка', 'камера', 'дрон', 'бинокль',
    'объектив', 'штатив', 'вспышка', 'регистратор', 'радар', 'насос',
    'шуруповерт', 'перфоратор', 'лобзик', 'болгарка', 'сварка',
    'мультиметр', 'тепловизор', 'эндоскоп', 'генератор', 'бесперебойник',
    'термопот', 'кофеварка', 'аэрогриль', 'пароварка', 'соковыжималка',
    'мороженица', 'коптильня', 'гриль', 'термос', 'бутылка', 'кружка',
    'ланчбокс', 'очиститель', 'стерилизатор', 'детектор', 'анализатор'
}
