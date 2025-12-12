import logging
import sys
from datetime import datetime
from pathlib import Path
import re
import json
import unicodedata
from itertools import product
from typing import List, Dict, Tuple, Set


def setup_logging():
    """Настройка детального логирования"""
    # Полная очистка конфигурации
    logging.basicConfig(level=logging.DEBUG, force=True)

    # Получаем корневой логгер
    logger = logging.getLogger()

    # Удаляем все обработчики по умолчанию
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)

    # Формат логов
    formatter = logging.Formatter(
        '%(asctime)s.%(msecs)03d - %(levelname)8s - %(message)s',
        datefmt='%H:%M:%S'
    )

    # Консольный обработчик
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # Файловый обработчик
    log_filename = f"search_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
    file_handler = logging.FileHandler(log_filename, encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    logging.info(f"Логирование настроено. Файл логов: {log_filename}")
