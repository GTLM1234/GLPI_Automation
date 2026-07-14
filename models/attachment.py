from dataclasses import dataclass


@dataclass
class Attachment:
    nombre: str
    url: str
    extension: str
    tamaño: int  # Size in bytes
    ruta_local: str
