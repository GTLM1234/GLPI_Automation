from dataclasses import dataclass, field
from typing import List, Optional
from models.attachment import Attachment


@dataclass
class TicketInfo:
    ticket_id: str
    titulo: str
    descripcion: Optional[str]
    categoria: Optional[str]
    estado: Optional[str]
    tipo: Optional[str]
    entidad: Optional[str]
    grupo: Optional[str]
    tecnico: Optional[str]
    solicitante: Optional[str]
    prioridad: Optional[str]
    fecha_apertura: Optional[str]
    fecha_modificacion: Optional[str]
    fecha_vencimiento: Optional[str]
    url_ticket: str
    cartera: Optional[str] = None
    adjuntos: List[Attachment] = field(default_factory=list)
