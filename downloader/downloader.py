import os
import time
import logging
from typing import List, Dict, Any
from playwright.sync_api import Page
from models.attachment import Attachment
from utils.sanitizer import sanitizar_nombre, extraer_anio_mes
from utils.diagnostics import save_error_diagnostics

downloads_logger = logging.getLogger("GLPI_Downloads")
error_logger = logging.getLogger("GLPI_Errors")


def descargar_adjuntos(
    page: Page,
    ticket_id: str,
    fecha_apertura: str,
    adjuntos_crudos: List[Dict[str, Any]],
    base_download_dir: str
) -> List[Attachment]:
    """Descarga todos los adjuntos de un ticket utilizando Playwright.
    
    Organiza la descarga en la carpeta downloads/YYYY/MM/Ticket_ID/
    Valida el tamaño del archivo y registra estadísticas de descarga.
    """
    descargados: List[Attachment] = []
    if not adjuntos_crudos:
        downloads_logger.info("El ticket %s no contiene adjuntos para descargar.", ticket_id)
        return descargados

    # Determinar carpeta destino: downloads/YYYY/MM/Ticket_ID/
    yyyy, mm = extraer_anio_mes(fecha_apertura)
    carpeta_destino = os.path.join(base_download_dir, yyyy, mm, ticket_id)
    os.makedirs(carpeta_destino, exist_ok=True)

    downloads_logger.info("Carpeta destino de descarga para el ticket %s: %s", ticket_id, carpeta_destino)

    for idx, doc in enumerate(adjuntos_crudos):
        nombre_original = doc["nombre"]
        url = doc["url"]
        locator = doc["locator"]

        nombre_sanitizado = sanitizar_nombre(nombre_original)
        ruta_archivo = os.path.join(carpeta_destino, nombre_sanitizado)

        downloads_logger.info("Iniciando descarga: %s", nombre_sanitizado)
        start_time = time.time()

        try:
            # 1. Esperar descarga mediante expect_download
            with page.expect_download() as download_info:
                # 2. Hacer click en el enlace
                locator.click()

            # 3. Esperar que finalice la descarga
            download = download_info.value

            # 4. Guardar archivo en la ruta destino
            download.save_as(ruta_archivo)
            elapsed_time = time.time() - start_time

            # Validar tamaño e integridad básica
            if os.path.exists(ruta_archivo):
                size_bytes = os.path.getsize(ruta_archivo)
            else:
                size_bytes = 0

            # 8. Validar que el tamaño sea mayor a cero
            if size_bytes <= 0:
                raise ValueError(f"El archivo descargado está vacío o no se guardó (tamaño: {size_bytes} bytes)")

            _, extension = os.path.splitext(nombre_sanitizado)

            # Registrar estadísticas
            downloads_logger.info(
                "Descarga exitosa: %s | Ruta: %s | Tamaño: %d bytes | Tiempo: %.2f segundos",
                nombre_sanitizado,
                ruta_archivo,
                size_bytes,
                elapsed_time
            )

            # Instanciar Attachment
            attachment = Attachment(
                nombre=nombre_original,
                url=url,
                extension=extension.lower(),
                tamaño=size_bytes,
                ruta_local=ruta_archivo
            )
            descargados.append(attachment)

        except Exception as e:
            error_logger.error(
                "Error al descargar adjunto %d (%s) del ticket %s: %s",
                idx + 1,
                nombre_original,
                ticket_id,
                e
            )
            save_error_diagnostics(page, f"download_error_{ticket_id}_{idx + 1}")
            # Continuar con el siguiente adjunto de la lista

    return descargados
