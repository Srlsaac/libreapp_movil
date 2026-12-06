"""Cliente HTTP central: URL base, encabezados, token y manejo de errores."""
import httpx

import config


class ApiError(Exception):
    """Error devuelto por la API o problema de comunicación."""

    def __init__(self, mensaje: str, estado: int | None = None, errores: dict | None = None):
        super().__init__(mensaje)
        self.mensaje = mensaje
        self.estado = estado
        self.errores = errores or {}


class SesionExpirada(ApiError):
    """401: el token no es válido o venció."""


class SinPermiso(ApiError):
    """403: el rol no tiene permiso para la acción."""


class ErrorValidacion(ApiError):
    """422: datos inválidos. `errores` trae {campo: [mensajes]}."""

    def primer_mensaje(self) -> str:
        for mensajes in self.errores.values():
            if mensajes:
                return mensajes[0]
        return self.mensaje


class ErrorServidor(ApiError):
    """5xx: el servidor (o un servicio externo) no está disponible."""


class SinConexion(ApiError):
    """No hay conexión con el servidor."""


class ApiClient:
    def __init__(self):
        self.token: str | None = None
        # Función async que la app asigna para volver al inicio de sesión cuando llega un 401.
        self.al_expirar_sesion = None
        self._http = httpx.AsyncClient(
            base_url=config.API_BASE_URL,
            timeout=config.REQUEST_TIMEOUT,
            headers={"Accept": "application/json"},
        )

    async def solicitar(
        self,
        metodo: str,
        ruta: str,
        *,
        params: dict | None = None,
        datos: dict | None = None,
        avisar_401: bool = True,
    ):
        """Hace la petición y devuelve el JSON (o None si no hay contenido)."""
        encabezados = {}
        if self.token:
            encabezados["Authorization"] = f"Bearer {self.token}"

        try:
            respuesta = await self._http.request(
                metodo, ruta, params=params, json=datos, headers=encabezados
            )
        except httpx.TransportError:
            raise SinConexion(
                "No hay conexión con el servidor. Revisa tu internet e inténtalo de nuevo."
            )

        if respuesta.status_code == 204:
            return None

        try:
            cuerpo = respuesta.json()
        except ValueError:
            cuerpo = {}

        if respuesta.is_success:
            return cuerpo

        mensaje = cuerpo.get("message") if isinstance(cuerpo, dict) else None
        estado = respuesta.status_code

        if estado == 401:
            self.token = None
            if avisar_401 and self.al_expirar_sesion:
                await self.al_expirar_sesion()
            raise SesionExpirada(mensaje or "Tu sesión venció. Inicia sesión de nuevo.", estado)
        if estado == 403:
            raise SinPermiso(mensaje or "No tienes permiso para realizar esta acción.", estado)
        if estado == 422:
            errores = cuerpo.get("errors", {}) if isinstance(cuerpo, dict) else {}
            raise ErrorValidacion(mensaje or "Hay datos inválidos.", estado, errores)
        if estado >= 500:
            raise ErrorServidor(
                mensaje or "El servidor no está disponible. Inténtalo de nuevo más tarde.", estado
            )
        raise ApiError(mensaje or "No se pudo completar la solicitud.", estado)