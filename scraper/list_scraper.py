import re
import logging
from datetime import date
from typing import List, Optional, Union, Any
from playwright.sync_api import Page

debug_logger = logging.getLogger("GLPI_Debug")
tickets_logger = logging.getLogger("GLPI_Tickets")


class TicketFilter:
    """Clase extensible encargada de construir filtros dinámicos de búsqueda para GLPI."""

    # Mapeo estándar de criterios comunes a IDs de búsqueda de GLPI
    FIELD_MAP = {
        "estado": 12,
        "categoria": 7,
        "entidad": 80,
        "grupo": 71,
        "solicitante": 4,
        "tecnico": 5,
        "prioridad": 3,
        "fecha_apertura": 15,
        "fecha_modificacion": 19,
        "fecha_vencimiento": 18
    }

    def __init__(
        self,
        estado: Optional[str] = None,
        categoria: Optional[str] = None,
        entidad: Optional[str] = None,
        grupo: Optional[str] = None,
        solicitante: Optional[str] = None,
        tecnico: Optional[str] = None,
        prioridad: Optional[str] = None,
        fecha_apertura: Optional[Union[str, date]] = None,
        fecha_modificacion: Optional[Union[str, date]] = None,
        fecha_vencimiento: Optional[Union[str, date]] = None
    ) -> None:
        self._filters = {}
        if estado is not None: self.set_filter("estado", estado)
        if categoria is not None: self.set_filter("categoria", categoria)
        if entidad is not None: self.set_filter("entidad", entidad)
        if grupo is not None: self.set_filter("grupo", grupo)
        if solicitante is not None: self.set_filter("solicitante", solicitante)
        if tecnico is not None: self.set_filter("tecnico", tecnico)
        if prioridad is not None: self.set_filter("prioridad", prioridad)
        if fecha_apertura is not None: self.set_filter("fecha_apertura", fecha_apertura)
        if fecha_modificacion is not None: self.set_filter("fecha_modificacion", fecha_modificacion)
        if fecha_vencimiento is not None: self.set_filter("fecha_vencimiento", fecha_vencimiento)

    def set_filter(self, name: str, value: Any) -> None:
        """Asigna un valor de filtro formateado según su tipo."""
        name_lower = name.lower()
        if name_lower in self.FIELD_MAP:
            if name_lower == "estado" and value in ("Nuevos", "Nuevo"):
                formatted_value = "1"  # ID para "Nuevo" en GLPI
            elif isinstance(value, date):
                formatted_value = value.strftime("%Y-%m-%d")
            else:
                formatted_value = str(value)
            self._filters[name_lower] = formatted_value
            debug_logger.info("Filtro configurado: %s = %s", name_lower, formatted_value)
        else:
            debug_logger.warning("Filtro no soportado: %s", name)

    def build_query_string(self) -> str:
        """Genera los parámetros GET de consulta para filtrar en GLPI."""
        params = ["is_deleted=0"]
        for idx, (name, value) in enumerate(self._filters.items()):
            field_id = self.FIELD_MAP[name]
            # Para campos tipo fecha es mejor usar "contains" para ignorar la hora
            searchtype = "contains" if "fecha" in name else "equals"
            if idx > 0:
                params.append(f"criteria[{idx}][link]=AND")
            params.append(f"criteria[{idx}][field]={field_id}")
            params.append(f"criteria[{idx}][searchtype]={searchtype}")
            params.append(f"criteria[{idx}][value]={value}")
        return "&".join(params)


def obtener_listado_tickets(page: Page, base_url: str, filters: Optional[TicketFilter] = None) -> List[str]:
    """Navega al listado de tickets aplicando el filtro y extrae la lista de IDs de tickets."""
    list_url = f"{base_url.rstrip('/')}/front/ticket.php"
    
    if filters:
        query_str = filters.build_query_string()
        if query_str:
            list_url = f"{list_url}?{query_str}"

    tickets_logger.info("Navegando al listado de tickets: %s", list_url)
    try:
        page.goto(list_url, wait_until="networkidle")
    except Exception as e:
        debug_logger.error("Error al cargar listado de tickets: %s", e)
        raise

    ticket_ids = []
    try:
        # Extraer enlaces de los tickets en la tabla de GLPI
        enlaces = page.locator("a[href*='ticket.form.php?id=']")
        cantidad = enlaces.count()
        tickets_logger.info("Enlaces de tickets encontrados en la tabla: %d", cantidad)

        for i in range(cantidad):
            href = enlaces.nth(i).get_attribute("href")
            if href:
                match = re.search(r"id=(\d+)", href)
                if match:
                    ticket_ids.append(match.group(1))

        # Remover duplicados manteniendo el orden original
        ticket_ids = list(dict.fromkeys(ticket_ids))
        tickets_logger.info("Lista unificada de IDs de tickets: %s", ticket_ids)

    except Exception as e:
        debug_logger.error("Error procesando los elementos del listado de tickets: %s", e)

    return ticket_ids
