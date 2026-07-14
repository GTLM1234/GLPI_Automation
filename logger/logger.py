import os
import logging
from logging.handlers import RotatingFileHandler


def _setup_logger(name: str, log_file: str, level: int = logging.INFO) -> logging.Logger:
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)
    logger.propagate = False

    if not logger.handlers:
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)-8s | [%(name)s] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )

        # Rotating file handler
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=5 * 1024 * 1024,  # 5MB per file
            backupCount=5,
            encoding="utf-8"
        )
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

    return logger


def configure_all_loggers(log_dir: str) -> None:
    """Configura los 5 archivos de logs rotativos necesarios para la aplicación."""
    os.makedirs(log_dir, exist_ok=True)

    _setup_logger("GLPI_Auth", os.path.join(log_dir, "login.log"), logging.DEBUG)
    _setup_logger("GLPI_Tickets", os.path.join(log_dir, "tickets.log"), logging.INFO)
    _setup_logger("GLPI_Downloads", os.path.join(log_dir, "downloads.log"), logging.INFO)
    _setup_logger("GLPI_Errors", os.path.join(log_dir, "errors.log"), logging.WARNING)
    _setup_logger("GLPI_Debug", os.path.join(log_dir, "debug.log"), logging.DEBUG)
