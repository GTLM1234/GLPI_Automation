import json
import re
import logging
from typing import Optional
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


def _get_select_selected_text(page: Page, selector_or_name: str) -> str:
    """Obtiene el texto de la opción seleccionada en un elemento select por su selector CSS o atributo name."""
    try:
        if "select" in selector_or_name or "[" in selector_or_name:
            loc = page.locator(selector_or_name)
        else:
            loc = page.locator(f"select[name='{selector_or_name}']")
            
        if loc.count() > 0:
            selected_text = loc.first.evaluate("el => el.options[el.selectedIndex] ? el.options[el.selectedIndex].text : ''")
            if selected_text:
                return selected_text.strip()
    except Exception as e:
        debug_logger.debug("No se pudo obtener el texto del select '%s': %s", selector_or_name, e)
    return ""


def _get_input_value(page: Page, selector_or_name: str) -> str:
    """Obtiene el valor de un elemento input por su selector CSS o atributo name (incluyendo ocultos)."""
    try:
        if "input" in selector_or_name or "[" in selector_or_name:
            loc = page.locator(selector_or_name)
        else:
            loc = page.locator(f"input[name='{selector_or_name}']")
            
        if loc.count() > 0:
            val = loc.first.get_attribute("value")
            if val:
                return val.strip()
    except Exception as e:
        debug_logger.debug("No se pudo obtener el valor de input '%s': %s", selector_or_name, e)
    return ""


def _get_selected_actors(page: Page, actor_type: str, item_type: str) -> str:
    """Extrae los nombres de actores (usuarios o grupos) seleccionados en Select2 por data-actor-type."""
    try:
        loc = page.locator(f"select[data-actor-type='{actor_type}']")
        if loc.count() > 0:
            val = loc.first.evaluate(
                f"el => Array.from(el.options)"
                f"  .filter(o => o.selected && o.getAttribute('data-itemtype') === '{item_type}')"
                f"  .map(o => o.text.trim())"
                f"  .join(', ')"
            )
            if val:
                return val.strip()
    except Exception as e:
        debug_logger.debug("Error al extraer actores para %s/%s: %s", actor_type, item_type, e)
    return ""


def _get_text_by_label_traversal(page: Page, label_text: str) -> str:
    """Busca una celda de tabla (TD/TH) que contenga la etiqueta dada y extrae el texto de la celda adyacente."""
    try:
        # Intentar localizar por varias estructuras HTML de tablas e interfaces
        locators = [
            f"td:has-text('{label_text}')",
            f"th:has-text('{label_text}')",
            f"label:has-text('{label_text}')",
            f"span:has-text('{label_text}')"
        ]
        for xpath_sel in locators:
            loc = page.locator(xpath_sel)
            cantidad = loc.count()
            for i in range(cantidad):
                element = loc.nth(i)
                # Asegurarse de que el texto del elemento coincide exactamente o es similar
                element_text = element.inner_text().strip()
                if label_text.lower() in element_text.lower():
                    # 1. Buscar hermano td
                    sibling = element.locator("xpath=following-sibling::td[1]")
                    if sibling.count() > 0:
                        txt = sibling.first.inner_text()
                        if txt:
                            return txt.strip()
                        
                    # 2. Buscar hermano div/span
                    sibling_div = element.locator("xpath=following-sibling::div[1]")
                    if sibling_div.count() > 0:
                        txt = sibling_div.first.inner_text()
                        if txt:
                            return txt.strip()
    except Exception as e:
        debug_logger.debug("No se pudo extraer el valor adyacente al label '%s': %s", label_text, e)
    return ""


def extraer_campo_estructurado(page: Page, select_name: str, labels_fallback: list) -> str:
    """Extrae un campo de formulario buscando por su select name o recorriendo la lista de etiquetas de fallback."""
    # 1. Intentar obtener el valor seleccionado si es un select dropdown
    val = _get_select_selected_text(page, select_name)
    if val:
        return val

    # 2. Intentar obtener el valor si es un campo input
    val = _get_input_value(page, select_name)
    if val:
        return val

    # 3. Recorrer las celdas de texto buscando las etiquetas en español de fallback
    for label in labels_fallback:
        val = _get_text_by_label_traversal(page, label)
        if val:
            return val

    return ""


def extraer_metadatos(page: Page) -> dict:
    """Extrae todos los metadatos estructurados del ticket (Nivel 1 de confiabilidad)."""
    metadata = {}
    
    # Intentar extraer el diccionario 'item' desde los scripts JS de la página
    item_data = _get_item_data_from_scripts(page)
    
    # Mapas de traducción de IDs de GLPI a nombres legibles
    STATUS_MAP = {
        1: "Nuevos",
        2: "En curso (asignada)",
        3: "En curso (planificada)",
        4: "En espera",
        5: "Resuelto",
        6: "Cerrado"
    }
    
    PRIORITY_MAP = {
        1: "Muy baja",
        2: "Baja",
        3: "Media",
        4: "Alta",
        5: "Muy alta",
        6: "Mayor"
    }

    TYPE_MAP = {
        1: "Incidente",
        2: "Solicitud"
    }

    # 1. Campo: Estado
    estado = extraer_campo_estructurado(
        page, 
        GLPISelectors.STATUS.split("'")[1], 
        GLPISelectors.LABELS_STATUS
    )
    if not estado and item_data.get("status") in STATUS_MAP:
        estado = STATUS_MAP[item_data["status"]]
    metadata["estado"] = estado or "Nuevos"
    
    # 2. Campo: Categoría
    categoria = extraer_campo_estructurado(
        page, 
        GLPISelectors.CATEGORY.split("'")[1], 
        GLPISelectors.LABELS_CATEGORY
    )
    # Si la categoría no está seleccionada/visible, pero está en el JS
    if not categoria and item_data.get("itilcategories_id"):
        cat_id = item_data["itilcategories_id"]
        try:
            loc = page.locator(f"select[name='itilcategories_id'] option[value='{cat_id}']")
            if loc.count() > 0:
                categoria = loc.first.inner_text().strip()
        except Exception:
            pass
    metadata["categoria"] = categoria
    
    # 3. Campo: Tipo
    tipo = extraer_campo_estructurado(
        page, 
        GLPISelectors.TYPE.split("'")[1], 
        GLPISelectors.LABELS_TYPE
    )
    if not tipo and item_data.get("type") in TYPE_MAP:
        tipo = TYPE_MAP[item_data["type"]]
    metadata["tipo"] = tipo
    
    # 4. Campo: Prioridad
    prioridad = extraer_campo_estructurado(
        page, 
        GLPISelectors.PRIORITY.split("'")[1], 
        GLPISelectors.LABELS_PRIORITY
    )
    if not prioridad and item_data.get("priority") in PRIORITY_MAP:
        prioridad = PRIORITY_MAP[item_data["priority"]]
    metadata["prioridad"] = prioridad
    
    # 5. Campo: Entidad
    entidad = extraer_campo_estructurado(
        page, 
        GLPISelectors.ENTITY.split("'")[1], 
        GLPISelectors.LABELS_ENTITY
    )
    # Fallback para entidad: buscar span.glpi-badge o texto en span/a
    if not entidad:
        try:
            loc_ent = page.locator("span.glpi-badge a")
            if loc_ent.count() > 0:
                entidad = loc_ent.first.inner_text().strip()
            else:
                loc_badge = page.locator("span.glpi-badge")
                if loc_badge.count() > 0:
                    entidad = loc_badge.first.inner_text().strip()
        except Exception:
            pass
    metadata["entidad"] = entidad
    
    # 6. Campo: Grupo (se verifica requester y assign para actores de tipo Group)
    grupo = _get_selected_actors(page, "requester", "Group")
    if not grupo:
        grupo = _get_selected_actors(page, "assign", "Group")
    if not grupo:
        grupo = extraer_campo_estructurado(
            page, 
            GLPISelectors.GROUP_REQUESTER.split("'")[1], 
            GLPISelectors.LABELS_GROUP
        )
    if not grupo:
        grupo = extraer_campo_estructurado(
            page, 
            GLPISelectors.GROUP_ASSIGN.split("'")[1], 
            GLPISelectors.LABELS_GROUP
        )
    metadata["grupo"] = grupo

    # 7. Campo: Técnico asignado (se busca en actores de tipo assign con itemtype User)
    tecnico = _get_selected_actors(page, "assign", "User")
    if not tecnico:
        tecnico = extraer_campo_estructurado(
            page, 
            GLPISelectors.TECHNICIAN.split("'")[1], 
            GLPISelectors.LABELS_TECHNICIAN
        )
    metadata["tecnico"] = tecnico
    
    # 8. Campo: Solicitante (se busca en actores de tipo requester con itemtype User)
    solicitante = _get_selected_actors(page, "requester", "User")
    if not solicitante:
        solicitante = extraer_campo_estructurado(
            page, 
            GLPISelectors.REQUESTER.split("'")[1], 
            GLPISelectors.LABELS_REQUESTER
        )
    metadata["solicitante"] = solicitante
    
    # 9. Fechas estructuradas (apertura, modificación, vencimiento)
    fecha_apertura = _get_input_value(page, GLPISelectors.DATE_CREATION)
    if not fecha_apertura and item_data.get("date"):
        fecha_apertura = item_data["date"]
    if not fecha_apertura:
        fecha_apertura = extraer_campo_estructurado(
            page, 
            GLPISelectors.DATE_CREATION.split("'")[1], 
            GLPISelectors.LABELS_DATE_CREATION
        )
    metadata["fecha_apertura"] = fecha_apertura
    
    fecha_modificacion = _get_input_value(page, GLPISelectors.DATE_MODIFICATION)
    if not fecha_modificacion and item_data.get("date_mod"):
        fecha_modificacion = item_data["date_mod"]
    if not fecha_modificacion:
        fecha_modificacion = extraer_campo_estructurado(
            page, 
            GLPISelectors.DATE_MODIFICATION.split("'")[1], 
            GLPISelectors.LABELS_DATE_MODIFICATION
        )
    metadata["fecha_modificacion"] = fecha_modificacion
    
    fecha_vencimiento = _get_input_value(page, GLPISelectors.DATE_DUE)
    if not fecha_vencimiento and item_data.get("time_to_resolve"):
        fecha_vencimiento = item_data["time_to_resolve"]
    if not fecha_vencimiento:
        fecha_vencimiento = extraer_campo_estructurado(
            page, 
            GLPISelectors.DATE_DUE.split("'")[1], 
            GLPISelectors.LABELS_DATE_DUE
        )
    metadata["fecha_vencimiento"] = fecha_vencimiento

    # 10. Campo Personalizado 'Cartera' (Plugin Fields)
    cartera = _get_select_selected_text(page, GLPISelectors.CARTERA)
    metadata["cartera"] = cartera

    debug_logger.info("Metadatos estructurados (Nivel 1) extraídos del ticket: %s", metadata)
    return metadata
