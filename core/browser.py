import logging
from playwright.sync_api import sync_playwright, Browser, BrowserContext, Page

debug_logger = logging.getLogger("GLPI_Debug")
error_logger = logging.getLogger("GLPI_Errors")


class BrowserManager:
    """Clase encargada de administrar el ciclo de vida de Playwright y el navegador."""

    def __init__(self, headless: bool = False):
        self.headless = headless
        self._playwright = None
        self._browser: Browser = None
        self._context: BrowserContext = None
        self._page: Page = None

    def start(self) -> Page:
        """Inicia Playwright y abre una nueva página en el navegador."""
        try:
            debug_logger.info("Iniciando instancia de Playwright (headless=%s)", self.headless)
            self._playwright = sync_playwright().start()
            self._browser = self._playwright.chromium.launch(headless=self.headless)
            self._context = self._browser.new_context(accept_downloads=True)
            self._page = self._context.new_page()
            debug_logger.info("Navegador iniciado y página abierta correctamente")
            return self._page
        except Exception as e:
            error_logger.error("Error al iniciar el navegador: %s", e)
            self.stop()
            raise

    def stop(self) -> None:
        """Detiene Playwright y cierra el navegador liberando recursos."""
        debug_logger.info("Cerrando recursos del navegador")
        if self._browser:
            try:
                self._browser.close()
            except Exception:
                pass
        if self._playwright:
            try:
                self._playwright.stop()
            except Exception:
                pass
        debug_logger.info("Recursos de Playwright liberados")
