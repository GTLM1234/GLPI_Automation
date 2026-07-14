class GLPISelectors:
    """Clase que centraliza todos los selectores CSS y etiquetas del sistema GLPI."""

    # Selectores del formulario de Login
    LOGIN_USER = "#login_name"
    LOGIN_PASSWORD = "#login_password"
    LOGIN_SUBMIT = "button[type='submit']"

    # Selectores del formulario principal del Ticket (evita extraer elementos del layout exterior)
    TICKET_FORM = "form[action*='ticket.form.php'], form#form_ticket"
    
    # Campo de Título dentro del formulario de Ticket
    TICKET_TITLE = "input[name='name']"
    
    # Selectores para la descripción del ticket
    DESCRIPTION_TEXTAREA = "textarea[name='content']"
    DESCRIPTION_CONTAINERS = [
        ".rich-text-content",
        ".timeline-content",
        ".ticket-description",
        "#content",
        "div[id^='content_']",
        "div.ticket-content",
        ".html-content",
        ".timeline-post-content",
        ".rich-text-editor"
    ]

    # Selectores estructurados (select dropdowns)
    STATUS = "select[name='status']"
    CATEGORY = "select[name='itilcategories_id']"
    TYPE = "select[name='type']"
    PRIORITY = "select[name='priority']"
    ENTITY = "select[name='entities_id']"
    
    # Campo Personalizado 'Cartera' (Plugin Fields)
    CARTERA = "select[name^='plugin_fields_carterafield']"

    # Solicitantes, Grupos y Técnicos (Legacy)
    REQUESTER = "select[name='_users_id_requester']"
    TECHNICIAN = "select[name='_users_id_assign']"
    GROUP_REQUESTER = "select[name='_groups_id_requester']"
    GROUP_ASSIGN = "select[name='_groups_id_assign']"
    
    # Nuevos selectores de actores basados en data-actor-type
    ACTOR_REQUESTER = "select[data-actor-type='requester']"
    ACTOR_ASSIGN = "select[data-actor-type='assign']"
    ACTOR_OBSERVER = "select[data-actor-type='observer']"

    # Fechas estructuradas (inputs)
    DATE_CREATION = "input[name='date']"
    DATE_MODIFICATION = "input[name='date_mod']"
    DATE_DUE = "input[name='time_to_resolve']"

    # Adjuntos
    ATTACHMENT_LINKS = "a[href*='document.send.php']"

    # --- ETIQUETAS DE TEXTO PARA FALLBACK (Read-Only Mode) ---
    # Se utilizan para buscar por texto en la UI cuando no existen los elementos select/input
    LABELS_STATUS = ["Estado"]
    LABELS_CATEGORY = ["Categoría"]
    LABELS_TYPE = ["Tipo"]
    LABELS_PRIORITY = ["Prioridad", "Urgencia", "Impacto"]
    LABELS_ENTITY = ["Entidad"]
    
    # Para técnicos, solicitantes y grupos
    LABELS_REQUESTER = ["Solicitante", "Peticionario"]
    LABELS_TECHNICIAN = ["Técnico", "Técnico asignado", "Asignado a"]
    LABELS_GROUP = ["Grupo", "Grupo solicitante", "Grupo técnico", "Grupo de técnicos"]

    # Variaciones comunes de traducción para fechas
    LABELS_DATE_CREATION = ["Fecha de apertura", "Fecha de creación", "Creación"]
    LABELS_DATE_MODIFICATION = ["Fecha de modificación", "Última modificación", "Modificación"]
    LABELS_DATE_DUE = ["Fecha de vencimiento", "Fecha límite", "Fecha de resolución", "Vencimiento"]
