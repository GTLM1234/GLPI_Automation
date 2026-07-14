import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Config:
    GLPI_URL: str = os.getenv("GLPI_URL", "http://192.168.100.71/glpi").rstrip("/")
    GLPI_USER: str = os.getenv("GLPI_USER", "")
    GLPI_PASSWORD: str = os.getenv("GLPI_PASSWORD", "")
    DOWNLOAD_PATH: str = os.getenv("DOWNLOAD_PATH", "downloads")
    LOG_PATH: str = os.getenv("LOG_PATH", "logs")

    @classmethod
    def validate(cls) -> None:
        """Valida que los parámetros indispensables existan en el entorno."""
        if not cls.GLPI_USER or not cls.GLPI_PASSWORD:
            raise ValueError("GLPI_USER y GLPI_PASSWORD deben estar definidos en el archivo .env")
        if not cls.GLPI_URL:
            raise ValueError("GLPI_URL debe estar definido en el archivo .env")