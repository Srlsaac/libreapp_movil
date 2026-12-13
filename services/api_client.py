"""Cliente HTTP central: URL base, encabezados, token, copia local y manejo de errores."""
import json

import httpx

import config
from services.cache import CacheLocal

# Rutas que nunca se guardan en la copia local (su respuesta vence o no sirve sin conexión).
RUTAS_SIN_COPIA = ("/reports",)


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
        self.usuario_id: int | None = None  # separa la copia local de cada usuario
        # Función async que la app asigna para volver al inicio de sesión cuando llega un 401.
        self.al_expirar_sesion = None
        # Función sin argumentos que la app asigna para refrescar el indicador de estado.
        self.al_cambiar_estado = None
        self.cache = CacheLocal()
        self.en_linea = True
        self.ultima_sync = None  # fecha de los últimos datos mostrados (en línea o de la copia)
        self._http = httpx.AsyncClient(
            base_url=config.API_BASE_URL,
            timeout=config.REQUEST_TIMEOUT,
            headers={"Accept": "application/json", "X-Client": config.CLIENT_ID},
        )

    # ---------- Estado de la conexión ----------

    def _estado(self, en_linea: bool, sincronizado) -> None:
        cambio = en_linea != self.en_linea or sincronizado != self.ultima_sync
        self.en_linea = en_linea
        self.ultima_sync = sincronizado
        if cambio and self.al_cambiar_estado:
            self.al_cambiar_estado()

    def marcar_en_linea(self) -> None:
        self._estado(True, self.ultima_sync)

    async def hay_conexion(self) -> bool:
        """Comprueba si el servidor responde (ruta pública de la API)."""
        try:
            await self._http.get("/", timeout=5)
            return True
        except httpx.TransportError:
            return False

    def _clave(self, ruta: str, params: dict | None) -> str:
        dueno = "" if ruta == "/me" else str(self.usuario_id)
        return f"{dueno}|{ruta}|{json.dumps(params or {}, sort_keys=True)}"

    # ---------- Peticiones ----------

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

        copiable = metodo == "GET" and not ruta.startswith(RUTAS_SIN_COPIA)
        clave = self._clave(ruta, params)

        try:
            respuesta = await self._http.request(
                metodo, ruta, params=params, json=datos, headers=encabezados
            )
        except httpx.TransportError:
            if copiable:
                guardado = self.cache.obtener(clave)
                if guardado:
                    contenido, fecha = guardado
                    self._estado(False, fecha)
                    return contenido
            self._estado(False, self.ultima_sync)
            raise SinConexion(
                "No hay conexión con el servidor. Revisa tu internet e inténtalo de nuevo."
            )

        if respuesta.status_code == 204:
            self._estado(True, self.ultima_sync)
            return None

        try:
            cuerpo = respuesta.json()
        except ValueError:
            cuerpo = {}

        if respuesta.is_success:
            sincronizado = self.cache.guardar(clave, cuerpo) if copiable else self.ultima_sync
            self._estado(True, sincronizado)
            return cuerpo

        self._estado(True, self.ultima_sync)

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