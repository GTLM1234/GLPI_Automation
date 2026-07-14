import logging
from models.ticket import TicketInfo

error_logger = logging.getLogger("GLPI_Errors")
debug_logger = logging.getLogger("GLPI_Debug")


class TicketContextBuilder:
    """Clase encargada de consolidar y validar de manera definitiva la estructura de un TicketInfo."""

    @staticmethod
    def validar_y_construir(ticket: TicketInfo) -> TicketInfo:
        """Realiza la validación lógica del TicketInfo y registra advertencias en errors.log si faltan datos."""
        debug_logger.info("Consolidando y validando metadatos para el ticket ID: %s", ticket.ticket_id)

        # 1. Validación de Título Correcto
        if not ticket.titulo or ticket.titulo.strip().lower() in ("", "ticket sin título", "búsquedas guardadas"):
            error_logger.warning("Ticket %s: Título inválido, vacío o por defecto ('%s').", ticket.ticket_id, ticket.titulo)

        # 2. Validación de Descripción
        if not ticket.descripcion or not ticket.descripcion.strip():
            error_logger.warning("Ticket %s: Descripción del requerimiento ausente.", ticket.ticket_id)

        # 3. Validación de Estado
        if not ticket.estado or not ticket.estado.strip():
            error_logger.warning("Ticket %s: Campo estructurado 'Estado' vacío.", ticket.ticket_id)

        # 4. Validación de Categoría
        if not ticket.categoria or not ticket.categoria.strip():
            error_logger.warning("Ticket %s: Campo estructurado 'Categoría' vacío.", ticket.ticket_id)

        # 5. Validación de Entidad
        if not ticket.entidad or not ticket.entidad.strip():
            error_logger.warning("Ticket %s: Campo estructurado 'Entidad' vacío.", ticket.ticket_id)

        # 6. Validación de Grupo
        if not ticket.grupo or not ticket.grupo.strip():
            error_logger.warning("Ticket %s: Campo estructurado 'Grupo' vacío.", ticket.ticket_id)

        # 7. Validación de Solicitante
        if not ticket.solicitante or not ticket.solicitante.strip():
            error_logger.warning("Ticket %s: Campo estructurado 'Solicitante' vacío.", ticket.ticket_id)

        # 8. Validación de Técnico
        if not ticket.tecnico or not ticket.tecnico.strip():
            error_logger.warning("Ticket %s: Campo estructurado 'Técnico' vacío.", ticket.ticket_id)

        # 9. Validación de Fechas
        if not ticket.fecha_apertura or not ticket.fecha_apertura.strip():
            error_logger.warning("Ticket %s: Fecha de apertura ausente.", ticket.ticket_id)

        if not ticket.fecha_modificacion or not ticket.fecha_modificacion.strip():
            error_logger.warning("Ticket %s: Fecha de modificación ausente.", ticket.ticket_id)

        if not ticket.fecha_vencimiento or not ticket.fecha_vencimiento.strip():
            error_logger.warning("Ticket %s: Fecha de vencimiento ausente.", ticket.ticket_id)

        # 10. Validación de Adjuntos
        if not ticket.adjuntos:
            debug_logger.info("Ticket %s: No se registraron archivos adjuntos descargados.", ticket.ticket_id)

        return ticket
