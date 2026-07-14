import re
from datetime import datetime
import logging
from typing import Tuple

debug_logger = logging.getLogger("GLPI_Debug")
CARACTERES_INVALIDOS = re.compile(r'[<>:"/\\|?*]')


def sanitizar_nombre(nombre: str) -> str:
    """Remueve caracteres inválidos para los sistemas de archivos de Windows/Linux."""
    if not nombre:
        return "sin_nombre"
    nombre_limpio = CARACTERES_INVALIDOS.sub("_", nombre)
    nombre_limpio = nombre_limpio.strip()
    nombre_limpio = re.sub(r'\s+', ' ', nombre_limpio)
    return nombre_limpio or "sin_nombre"


def extraer_anio_mes(fecha_str: str) -> Tuple[str, str]:
    """Extrae (YYYY, MM) a partir de una cadena de fecha de GLPI o retorna el año/mes actual si falla.
    
    Espera formatos como 'YYYY-MM-DD HH:MM:SS' o similar.
    """
    if fecha_str:
        # Intentar parsear el formato estándar de GLPI: YYYY-MM-DD HH:MM:SS
        for fmt in ("%Y-%m-%d %H:%M:%S", "%d-%m-%Y %H:%M:%S", "%Y/%m/%d %H:%M:%S", "%d/%m/%Y %H:%M:%S"):
            try:
                dt = datetime.strptime(fecha_str.strip(), fmt)
                return f"{dt.year:04d}", f"{dt.month:02d}"
            except ValueError:
                continue

        # Búsqueda manual por regex si no coincide directamente
        match = re.search(r"(\d{4})[-/](\d{2})[-/](\d{2})", fecha_str)
        if match:
            return match.group(1), match.group(2)
            
        match_reverse = re.search(r"(\d{2})[-/](\d{2})[-/](\d{4})", fecha_str)
        if match_reverse:
            return match_reverse.group(3), match_reverse.group(2)

    # Fallback al año y mes actual en caso de error o fecha vacía
    now = datetime.now()
    return f"{now.year:04d}", f"{now.month:02d}"
