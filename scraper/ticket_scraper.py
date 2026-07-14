import logging
from typing import Tuple, List, Dict, Any
from playwright.sync_api import Page
from models.ticket import TicketInfo
from extractors.description import extraer_titulo, extraer_descripcion
from extractors.metadata import extraer_metadatos
from extractors.attachments import extraer_adjuntos

tickets_logger = logging.getLogger("GLPI_Tickets")
error_logger = logging.getLogger("GLPI_Errors")


def procesar_ticket(page: Page, ticket_id: str, base_url: str) -> Tuple[TicketInfo, List[Dict[str, Any]]]:
    """Carga la página del ticket, extrae su información y retorna la estructura base y los adjuntos crudos."""
    url_ticket = f"{base_url.rstrip('/')}/front/ticket.form.php?id={ticket_id}"
    tickets_logger.info("Procesando ticket ID: %s | URL: %s", ticket_id, url_ticket)

    try:
        page.goto(url_ticket, wait_until="networkidle")
    except Exception as e:
        error_logger.error("Error cargando la página del ticket %s: %s", ticket_id, e)
        raise

    try:
        titulo = extraer_titulo(page)
        descripcion = extraer_descripcion(page)
        meta = extraer_metadatos(page)
        adjuntos_crudos = extraer_adjuntos(page)

        ticket_info = TicketInfo(
            ticket_id=ticket_id,
            titulo=titulo,
            descripcion=descripcion,
            categoria=meta.get("categoria"),
            estado=meta.get("estado"),
            tipo=meta.get("tipo"),
            entidad=meta.get("entidad"),
            grupo=meta.get("grupo"),
            tecnico=meta.get("tecnico"),
            solicitante=meta.get("solicitante"),
            prioridad=meta.get("prioridad"),
            fecha_apertura=meta.get("fecha_apertura"),
            fecha_modificacion=meta.get("fecha_modificacion"),
            fecha_vencimiento=meta.get("fecha_vencimiento"),
            url_ticket=url_ticket,
            cartera=meta.get("cartera"),
            adjuntos=[]  # Se llenará en main tras realizar las descargas
        )

        return ticket_info, adjuntos_crudos

    except Exception as e:
        error_logger.error("Falla al procesar el ticket %s: %s", ticket_id, e)
        raise
