import json
import re
import logging
from playwright.sync_api import Page
from core.selectors import GLPISelectors

debug_logger = logging.getLogger("GLPI_Debug")

def _get_item_data_from_scripts(page: Page) -> dict:
    """Intenta extraer la estructura JSON 'item' de los bloques <script> de la página."""
    try:
        scripts = page.locator("script").all_inner_texts()
        for script in scripts:
            match = re.search(r'item:\s*(\{.*?\})\s*,?\s*\n', script)
            if match:
                try:
                    return json.loads(match.group(1))
                except Exception:
                    pass
    except Exception as e:
        debug_logger.debug("No se pudo parsear item desde los scripts: %s", e)
    return {}


def extraer_titulo(page: Page) -> str:
    """Extrae el título del ticket (Nivel 4 de confiabilidad) de forma robusta y específica."""
    try:
        # 1. Intentar extraer la estructura de datos 'item' desde los scripts JS de la página
        item_data = _get_item_data_from_scripts(page)
        if item_data.get("name"):
            title_val = item_data["name"].strip()
            if title_val and title_val != "Búsquedas guardadas":
                debug_logger.debug("Título extraído desde scripts JS: %s", title_val)
                return title_val

        # 2. Intentar extraer del input principal dentro del formulario del ticket
        form = page.locator(GLPISelectors.TICKET_FORM)
        if form.count() > 0:
            name_input = form.first.locator(GLPISelectors.TICKET_TITLE)
            if name_input.count() > 0:
                val = name_input.first.input_value()
                if val and val.strip() != "Búsquedas guardadas":
                    debug_logger.debug("Título extraído de input[name='name'] del formulario: %s", val.strip())
                    return val.strip()

        # 3. Fallbacks específicos de la cabecera del ticket
        for selector in (".ticket-title", "h3.card-title", "td.ticket-title"):
            loc = page.locator(selector)
            if loc.count() > 0:
                txt = loc.first.inner_text()
                if txt and txt.strip() != "Búsquedas guardadas":
                    debug_logger.debug("Título extraído por selector '%s': %s", selector, txt.strip())
                    return txt.strip()
    except Exception as e:
        debug_logger.warning("Falla no crítica al extraer título del ticket: %s", e)

    return "Ticket sin título"


def extraer_descripcion(page: Page) -> str:
    """Extrae la descripción (Nivel 2 de confiabilidad) mediante una jerarquía de selectores."""
    try:
        # 1. Intentar obtener del textarea del formulario
        form = page.locator(GLPISelectors.TICKET_FORM)
        if form.count() > 0:
            content_textarea = form.first.locator(GLPISelectors.DESCRIPTION_TEXTAREA)
            if content_textarea.count() > 0:
                val = content_textarea.first.input_value()
                if val:
                    debug_logger.debug("Descripción extraída de textarea[name='content']")
                    return val.strip()

        # 2. Recorrer jerarquía de contenedores comunes en la conversación/línea de tiempo
        for selector in GLPISelectors.DESCRIPTION_CONTAINERS:
            loc = page.locator(selector)
            cantidad = loc.count()
            for i in range(cantidad):
                txt = loc.nth(i).inner_text()
                if txt and len(txt.strip()) > 3:
                    # Ignorar elementos que correspondan claramente a menús
                    cleaned_txt = txt.strip()
                    if "Búsquedas guardadas" not in cleaned_txt and "Menú principal" not in cleaned_txt:
                        debug_logger.debug("Descripción extraída del selector '%s'", selector)
                        return cleaned_txt
    except Exception as e:
        debug_logger.warning("Falla no crítica al extraer descripción del ticket: %s", e)

    return ""
