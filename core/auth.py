import logging
from playwright.sync_api import Page
from utils.diagnostics import save_error_diagnostics
from core.selectors import GLPISelectors

auth_logger = logging.getLogger("GLPI_Auth")
error_logger = logging.getLogger("GLPI_Errors")

LOGIN_URL_SUFFIX = "/front/login.php"
SELECTOR_USER = GLPISelectors.LOGIN_USER
SELECTOR_PASS = GLPISelectors.LOGIN_PASSWORD
SELECTOR_SUBMIT = GLPISelectors.LOGIN_SUBMIT


def autenticar(page: Page, base_url: str, usuario: str, password: str) -> bool:
    """Realiza el proceso de login en GLPI.
    
    Verifica primero si hay una sesión activa, de lo contrario completa el formulario.
    """
    current_url = page.url
    if current_url and current_url != "about:blank" and "login.php" not in current_url:
        auth_logger.info("Sesión activa detectada (URL actual: %s). Omitiendo login.", current_url)
        return True

    login_url = f"{base_url.rstrip('/')}{LOGIN_URL_SUFFIX}"

    auth_logger.info("Abriendo login: %s", login_url)
    try:
        page.goto(login_url, wait_until="networkidle")
    except Exception as e:
        error_logger.error("Error al cargar la página de login: %s", e)
        save_error_diagnostics(page, "login_load_error")
        return False

    try:
        # User field
        auth_logger.info("Esperando usuario")
        page.wait_for_selector(SELECTOR_USER, timeout=10000)
        auth_logger.info("Usuario encontrado")
        page.fill(SELECTOR_USER, usuario)

        # Password field
        page.wait_for_selector(SELECTOR_PASS, timeout=5000)
        auth_logger.info("Contraseña encontrada")
        page.fill(SELECTOR_PASS, password)

        # Click submit
        page.wait_for_selector(SELECTOR_SUBMIT, timeout=5000)
        url_before = page.url
        auth_logger.info("Enviando formulario")
        page.click(SELECTOR_SUBMIT)

        # Wait for navigation
        auth_logger.info("Esperando navegación")
        page.wait_for_load_state("networkidle")

        url_after = page.url
        auth_logger.info("URL antes del login: %s", url_before)
        auth_logger.info("URL después del login: %s", url_after)

        if "login.php" in url_after:
            auth_logger.error("Login fallido")
            save_error_diagnostics(page, "login_failed_error")
            return False
        else:
            auth_logger.info("Login exitoso")
            return True

    except Exception as e:
        error_logger.error("Excepción durante el proceso de autenticación: %s", e)
        save_error_diagnostics(page, "login_exception_error")
        return False
