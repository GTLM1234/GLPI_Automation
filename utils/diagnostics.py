import os
import logging
from playwright.sync_api import Page

error_logger = logging.getLogger("GLPI_Errors")
debug_logger = logging.getLogger("GLPI_Debug")


def save_error_diagnostics(page: Page, prefix: str = "error") -> None:
    """Guarda automáticamente una captura de pantalla y el volcado HTML de la página en la carpeta logs/."""
    try:
        os.makedirs("logs", exist_ok=True)
        screenshot_path = os.path.join("logs", f"{prefix}.png")
        html_path = os.path.join("logs", f"{prefix}.html")

        # Capture screenshot
        page.screenshot(path=screenshot_path)
        debug_logger.info("Captura de diagnóstico guardada en %s", screenshot_path)

        # Dump HTML
        content = page.content()
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(content)
        debug_logger.info("HTML de diagnóstico guardado en %s", html_path)
    except Exception as ex:
        error_logger.error("Falla al escribir archivos de diagnóstico de error: %s", ex)
