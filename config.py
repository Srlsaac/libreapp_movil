"""Configuración general de la aplicación."""
import os

# URL base de la API v1. Es el único lugar del proyecto donde aparece.
API_BASE_URL = os.getenv("LIBREAPP_API_URL", "https://libre.boats/api/v1")

# Nombre del dispositivo que se envía al iniciar sesión (la API crea un token por dispositivo).
DEVICE_NAME = "flet-app"

# Identificación de la app en cada petición (la API la registra en Sentry y Better Stack).
APP_VERSION = "1.0.0"
CLIENT_ID = f"libreapp-movil/{APP_VERSION}"

# Segundos que se espera una respuesta antes de dar el servidor por no disponible.
REQUEST_TIMEOUT = 15

# Clave con la que se guarda el token en el almacenamiento local del dispositivo.
TOKEN_KEY = "libreapp.token"