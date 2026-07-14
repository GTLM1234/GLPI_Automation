import logging
from dataclasses import dataclass
from typing import Optional
from models.ticket import TicketInfo

debug_logger = logging.getLogger("GLPI_Debug")


@dataclass
class PortfolioResult:
    cartera: Optional[str]
    confianza: float
    evidencia: str

    @property
    def portfolio(self) -> Optional[str]:
        return self.cartera

    @property
    def confidence(self) -> float:
        return self.confianza

    @property
    def reason(self) -> str:
        return self.evidencia


# Reglas de coincidencia por palabras clave para cada cartera válida
PORTFOLIO_KEYWORDS = {
    "MAF": ["maf", "maf_auto", "financiera maf"],
    "CLARO": ["claro", "telmex", "america movil", "amx"],
    "DERRAMA": ["derrama", "derrama magisterial"],
    "ADEX": ["adex", "asociacion de exportadores"]
}


def detectar_cartera(ticket: TicketInfo, target_portfolio: str = None) -> PortfolioResult:
    """Identifica la cartera (Portfolio) de un ticket utilizando la jerarquía de confiabilidad.
    
    Permite inyectar de forma dinámica una cartera objetivo ingresada por el usuario para su búsqueda.
    """
    debug_logger.debug("Iniciando detección de cartera para el ticket ID: %s", ticket.ticket_id)

    # Copiar diccionario estático para inyectar de forma dinámica la cartera del usuario si no existe
    keywords_map = dict(PORTFOLIO_KEYWORDS)
    if target_portfolio and target_portfolio != "TODAS" and target_portfolio not in keywords_map:
        keywords_map[target_portfolio] = [target_portfolio.lower()]

    # Nivel 0: Campo estructurado de Cartera personalizado (Plugin Fields)
    if ticket.cartera:
        val_upper = ticket.cartera.upper().replace(" ", "")
        if val_upper in keywords_map:
            reason = f"Encontrado en campo personalizado 'Cartera' (Valor: '{ticket.cartera}')"
            debug_logger.debug("Cartera detectada (Nivel 0): %s | Motivo: %s", val_upper, reason)
            return PortfolioResult(cartera=val_upper, confianza=1.0, evidencia=reason)

    # Nivel 1: Campos estructurados de GLPI (Categoría, Entidad, Grupo, Solicitante, Técnico, Tipo, Estado)
    campos_estructurados = [
        ticket.categoria or "",
        ticket.entidad or "",
        ticket.grupo or "",
        ticket.solicitante or "",
        ticket.tecnico or "",
        ticket.tipo or "",
        ticket.estado or ""
    ]
    texto_nivel_1 = " ".join(campos_estructurados).lower()
    for portfolio, keywords in keywords_map.items():
        for kw in keywords:
            if kw in texto_nivel_1:
                reason = f"Encontrado en campos estructurados (Valor: '{kw}')"
                debug_logger.debug("Cartera detectada (Nivel 1): %s | Motivo: %s", portfolio, reason)
                return PortfolioResult(cartera=portfolio, confianza=0.95, evidencia=reason)

    # Nivel 2: Descripción del ticket
    texto_nivel_2 = (ticket.descripcion or "").lower()
    for portfolio, keywords in keywords_map.items():
        for kw in keywords:
            if kw in texto_nivel_2:
                reason = f"Encontrado en descripción (Valor: '{kw}')"
                debug_logger.debug("Cartera detectada (Nivel 2): %s | Motivo: %s", portfolio, reason)
                return PortfolioResult(cartera=portfolio, confianza=0.85, evidencia=reason)

    # Nivel 3: Adjuntos del ticket
    adjuntos_nombres = []
    if ticket.adjuntos:
        adjuntos_nombres = [adj.nombre for adj in ticket.adjuntos]
    texto_nivel_3 = " ".join(adjuntos_nombres).lower()
    
    if texto_nivel_3:
        for portfolio, keywords in keywords_map.items():
            for kw in keywords:
                if kw in texto_nivel_3:
                    reason = f"Encontrado en nombre de archivos adjuntos (Valor: '{kw}')"
                    debug_logger.debug("Cartera detectada (Nivel 3): %s | Motivo: %s", portfolio, reason)
                    return PortfolioResult(cartera=portfolio, confianza=0.75, evidencia=reason)

    # Nivel 4: Título del ticket
    texto_nivel_4 = (ticket.titulo or "").lower()
    for portfolio, keywords in keywords_map.items():
        for kw in keywords:
            if kw in texto_nivel_4:
                reason = f"Encontrado en título del ticket (Valor: '{kw}')"
                debug_logger.debug("Cartera detectada (Nivel 4): %s | Motivo: %s", portfolio, reason)
                return PortfolioResult(cartera=portfolio, confianza=0.65, evidencia=reason)

    # Buscar coincidencia descartada con la palabra 'aval' si no coincide con ninguna cartera válida
    texto_completo = f"{texto_nivel_1} {texto_nivel_2} {texto_nivel_3} {texto_nivel_4}"
    if "aval" in texto_completo:
        reason = "Coincidencia encontrada con 'aval', pero no corresponde a una cartera válida"
        debug_logger.debug("Cartera detectada: None | Motivo: %s", reason)
        return PortfolioResult(cartera=None, confianza=0.0, evidencia=reason)

    # Si ninguna coincide
    reason = "Ninguna palabra clave de carteras coincide con los niveles de información"
    debug_logger.debug("Cartera detectada: None | Motivo: %s", reason)
    return PortfolioResult(cartera=None, confianza=0.0, evidencia=reason)
