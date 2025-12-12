import logging
import sys
from pathlib import Path


def setup_logging(log_level="INFO", log_to_file=True):
    """
    Минимальная настройка логирования

    Args:
        log_level: Уровень логирования (DEBUG, INFO, WARNING, ERROR)
        log_to_file: Писать ли логи в файл
    """
    # Создаем папку для логов
    log_dir = Path("./logs")
    log_dir.mkdir(exist_ok=True)

    # Получаем корневой логгер
    logger = logging.getLogger()
    logger.setLevel(getattr(logging, log_level.upper()))

    # Очищаем старые обработчики
    logger.handlers.clear()

    # Формат логов
    formatter = logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%H:%M:%S'
    )

    # Консольный обработчик
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # Файловый обработчик
    if log_to_file:
        file_handler = logging.FileHandler(
            log_dir / 'search.log',
            encoding='utf-8'
        )
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    logging.info(f"Логирование настроено. Уровень: {log_level}")


# Логгер для использования
log = logging.getLogger(__name__)