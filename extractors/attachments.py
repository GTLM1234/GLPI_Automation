import logging
from typing import List, Dict, Any
from playwright.sync_api import Page
from core.selectors import GLPISelectors

debug_logger = logging.getLogger("GLPI_Debug")
tickets_logger = logging.getLogger("GLPI_Tickets")


def extraer_adjuntos(page: Page) -> List[Dict[str, Any]]:
    """Extrae los metadatos y localizadores de los adjuntos (Nivel 3).
    
    Devuelve una lista de diccionarios que contienen 'nombre', 'url' y el 'locator' de Playwright.
    """
    documentos = []
    try:
        # Los adjuntos en GLPI habitualmente contienen 'document.send.php' en el href
        enlaces = page.locator(GLPISelectors.ATTACHMENT_LINKS)
        cantidad = enlaces.count()
        tickets_logger.info("Detectados %d enlace(s) de adjuntos en el ticket", cantidad)

        for i in range(cantidad):
            enlace = enlaces.nth(i)
            url = enlace.get_attribute("href")
            nombre = enlace.inner_text()
            nombre_limpio = nombre.strip()

            if nombre_limpio:
                documentos.append({
                    "nombre": nombre_limpio,
                    "url": url or "",
                    "locator": enlace
                })
                debug_logger.debug("Adjunto encontrado: '%s' -> URL: %s", nombre_limpio, url)
    except Exception as e:
        debug_logger.warning("Falla no crítica al extraer adjuntos del ticket: %s", e)

    return documentos
