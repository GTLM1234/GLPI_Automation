import os
import sys
import time
import logging
from datetime import date, datetime
from config import Config
from logger.logger import configure_all_loggers
from core.browser import BrowserManager
from core.auth import autenticar
from scraper.list_scraper import TicketFilter, obtener_listado_tickets
from scraper.ticket_scraper import procesar_ticket
from downloader.downloader import descargar_adjuntos
from utils.diagnostics import save_error_diagnostics
from portfolio_detector import detectar_cartera
from ticket_context_builder import TicketContextBuilder

# Basic logging setup
logging.basicConfig(level=logging.INFO)
tickets_logger = logging.getLogger("GLPI_Tickets")
error_logger = logging.getLogger("GLPI_Errors")
debug_logger = logging.getLogger("GLPI_Debug")


def _prompt_user_portfolio() -> str:
    """Solicita la cartera a procesar al usuario mediante la consola (texto directo)."""
    print("\n=================================")
    print("      GLPI AUTOMATION ENGINE")
    print("=================================")
    print("\nIngrese la cartera:\n")
    print("Ejemplos:")
    print("  MAF")
    print("  CLARO")
    print("  DERRAMA")
    print("  ADEX")
    print("  TODAS (para procesar cualquier cartera)")
    print("=================================")
    
    while True:
        choice = input("Cartera: ").strip().upper().replace(" ", "")
        if choice:
            return choice
        print("La cartera no puede estar vacía. Intente de nuevo.")


def _prompt_user_date() -> str:
    """Solicita la fecha al usuario mostrando ayuda con los últimos 7 días y validación estricta."""
    from datetime import timedelta
    import re
    
    print("\n=================================")
    print("\nSeleccione una fecha.\n")
    print("Puede escribir cualquiera de las siguientes:\n")
    
    today = date.today()
    for i in range(7):
        d = today - timedelta(days=i)
        suffix = " (Hoy)" if i == 0 else ""
        print(f"{d.strftime('%Y-%m-%d')}{suffix}")
        
    print("\nO escribir cualquier otra fecha.\n")
    print("=================================\n")
    
    while True:
        user_input = input("Fecha: ").strip()
        if not user_input:
            return today.strftime("%Y-%m-%d")
            
        if re.match(r"^\d{4}-\d{2}-\d{2}$", user_input):
            try:
                datetime.strptime(user_input, "%Y-%m-%d")
                return user_input
            except ValueError:
                pass
        print("Formato de fecha inválido. Ingrese una fecha en formato AAAA-MM-DD (Ej: 2026-07-10) o presione Enter.")


def main() -> None:
    # 1. Solicitar entradas de usuario interactiva
    cartera_seleccionada = _prompt_user_portfolio()
    fecha_seleccionada = _prompt_user_date()
    
    print(f"\nIniciando búsqueda para Cartera: {cartera_seleccionada} | Fecha: {fecha_seleccionada}...\n")

    # 2. Cargar y validar configuración
    try:
        Config.validate()
    except ValueError as e:
        print(f"Error de configuración inicial: {e}")
        sys.exit(1)

    # 3. Inicializar los 5 logs segregados y rotativos
    configure_all_loggers(Config.LOG_PATH)
    debug_logger.info("=== INICIO DE GLPI AUTOMATION ENGINE (V1.1) ===")
    debug_logger.info("Filtro solicitado - Cartera: %s | Fecha: %s", cartera_seleccionada, fecha_seleccionada)

    # 4. Inicializar variables de métricas y estadísticas
    stats = {
        "tickets_encontrados": 0,
        "tickets_procesados": 0,
        "descargas_exitosas": 0,
        "errores": 0,
        "tamaño_descargado_bytes": 0,
        "tiempo_inicio": time.time()
    }

    # 5. Inicializar manejador de navegador
    browser_mgr = BrowserManager(headless=False)  # Cambiar a True en producción
    page = None

    try:
        page = browser_mgr.start()

        # 6. Iniciar sesión y validar estado
        if not autenticar(page, Config.GLPI_URL, Config.GLPI_USER, Config.GLPI_PASSWORD):
            error_logger.critical("Falla de autenticación inicial. Se detiene el motor.")
            sys.exit(1)

        # 7. Crear el filtro dinámico por la fecha solicitada y Estado = "Nuevos"
        filters = TicketFilter(fecha_apertura=fecha_seleccionada, estado="Nuevos")
        
        # 8. Obtener lista de tickets para esa fecha
        ticket_ids = obtener_listado_tickets(page, Config.GLPI_URL, filters)
        stats["tickets_encontrados"] = len(ticket_ids)
        
        if not ticket_ids:
            tickets_logger.info("No se encontraron tickets Nuevos en el listado para la fecha especificada.")
        else:
            tickets_logger.info("Se encontraron %d ticket(s) Nuevos para procesar.", len(ticket_ids))

            # 9. Iterar secuencialmente por cada ticket
            for idx, ticket_id in enumerate(ticket_ids):
                tickets_logger.info("[%d/%d] Cargando e identificando ticket ID: %s", idx + 1, len(ticket_ids), ticket_id)
                
                try:
                    # Extraer información y enlaces de adjuntos crudos
                    ticket_info, adjuntos_crudos = procesar_ticket(page, ticket_id, Config.GLPI_URL)

                    # Construir lista de adjuntos inicial a partir de adjuntos_crudos para que el detector de carteras
                    # pueda evaluar los nombres de los adjuntos (Nivel 3) antes de realizar la descarga física
                    from models.attachment import Attachment
                    ticket_info.adjuntos = [
                        Attachment(
                            nombre=doc["nombre"],
                            url=doc["url"],
                            extension=os.path.splitext(doc["nombre"])[1].lower() if doc["nombre"] else "",
                            tamaño=0,
                            ruta_local=""
                        )
                        for doc in adjuntos_crudos
                    ]

                    # Clasificar la cartera utilizando la jerarquía de confiabilidad (Niveles 1, 2, 3 y 4 completos)
                    portfolio_res = detectar_cartera(ticket_info, target_portfolio=cartera_seleccionada)
                    
                    # Formatear el valor de la cartera para el log (None -> (no válida))
                    cartera_str = portfolio_res.cartera if portfolio_res.cartera is not None else "(no válida)"
                    
                    tickets_logger.info("Ticket %s clasificado.", ticket_id)
                    tickets_logger.info("Cartera detectada: %s", cartera_str)
                    tickets_logger.info("Motivo: %s", portfolio_res.evidencia)
                    
                    # Filtrar por la cartera solicitada por el usuario (validación excluyente)
                    if cartera_seleccionada != "TODAS" and portfolio_res.cartera != cartera_seleccionada:
                        tickets_logger.info("Ticket %s ignorado.", ticket_id)
                        tickets_logger.info("Cartera detectada: %s.", cartera_str)
                        tickets_logger.info("Cartera solicitada: %s.", cartera_seleccionada)
                        # Limpiar adjuntos parciales ya que no se descargan
                        ticket_info.adjuntos = []
                        # Validar metadatos de todas formas y continuar
                        TicketContextBuilder.validar_y_construir(ticket_info)
                        continue

                    tickets_logger.info("Ticket continuará procesamiento.")

                    # Descargar adjuntos únicamente si el ticket pertenece a la cartera elegida
                    downloads_dir = Config.DOWNLOAD_PATH
                    descargados = descargar_adjuntos(
                        page, 
                        ticket_id, 
                        ticket_info.fecha_apertura or fecha_seleccionada, 
                        adjuntos_crudos, 
                        downloads_dir
                    )

                    # Unificar adjuntos descargados en la estructura definitiva
                    ticket_info.adjuntos = descargados

                    # Consolidar y validar el contexto completo del ticket
                    ticket_info = TicketContextBuilder.validar_y_construir(ticket_info)

                    # Actualizar contadores y estadísticas
                    stats["tickets_procesados"] += 1
                    stats["descargas_exitosas"] += len(descargados)
                    stats["tamaño_descargado_bytes"] += sum(adj.tamaño for adj in descargados)

                    # Registrar objeto TicketInfo completo en tickets.log
                    tickets_logger.info("Ticket procesado exitosamente: %s", ticket_info)

                except Exception as e:
                    # Si falla un ticket, registrar y continuar con los demás
                    stats["errores"] += 1
                    error_logger.error("Error al procesar el ticket %s: %s", ticket_id, e)
                    save_error_diagnostics(page, f"ticket_error_{ticket_id}")
                    tickets_logger.info("[%d/%d] Falló ticket ID %s. Pasando al siguiente...", idx + 1, len(ticket_ids), ticket_id)
                    continue

    except Exception as e:
        error_logger.critical("Error general de ejecución en el motor principal: %s", e)
        if page:
            save_error_diagnostics(page, "main_critical_error")
    finally:
        browser_mgr.stop()
        
        # Calcular estadísticas finales
        tiempo_total = time.time() - stats["tiempo_inicio"]
        tamaño_kb = stats["tamaño_descargado_bytes"] / 1024.0

        # Formatear reporte de Resumen
        summary_lines = [
            "",
            "========== RESUMEN ==========",
            f"Tickets encontrados: {stats['tickets_encontrados']}",
            f"Tickets procesados: {stats['tickets_procesados']}",
            f"Descargas exitosas: {stats['descargas_exitosas']}",
            f"Errores:            {stats['errores']}",
            f"Tiempo total:       {tiempo_total:.2f} segundos",
            f"Tamaño descargado:  {tamaño_kb:.2f} KB",
            "=============================",
            ""
        ]
        
        # Imprimir y registrar resumen
        summary_text = "\n".join(summary_lines)
        print(summary_text)
        tickets_logger.info(summary_text)
        debug_logger.info("=== FIN DE GLPI AUTOMATION ENGINE ===")


if __name__ == "__main__":
    main()