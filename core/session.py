import logging
from playwright.sync_api import Page

debug_logger = logging.getLogger("GLPI_Debug")
error_logger = logging.getLogger("GLPI_Errors")


class Session:
    """Clase wrapper para administrar el estado de navegación y página actual."""

    def __init__(self, page: Page):
        self.page = page

    def navegar(self, url: str, wait_until: str = "networkidle") -> None:
        """Navega de forma segura a una URL y espera al estado de carga indicado."""
        try:
            debug_logger.info("Navegando a la URL: %s", url)
            self.page.goto(url, wait_until=wait_until)
        except Exception as e:
            error_logger.error("Error navegando a %s: %s", url, e)
            raise

    @property
    def url(self) -> str:
        """Retorna la URL actual de la página."""
        return self.page.url
