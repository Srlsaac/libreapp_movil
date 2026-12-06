"""Servicio de sesión: login, logout y recuperación del token guardado."""
import flet as ft

import config
from models import Usuario
from services.api_client import ApiClient, ApiError, SesionExpirada


class AuthService:
    def __init__(self, cliente: ApiClient):
        self.cliente = cliente
        self.usuario: Usuario | None = None
        # Almacenamiento local del dispositivo. Se guarda la referencia para que Flet no lo descarte.
        self.preferencias = ft.SharedPreferences()

    async def iniciar_sesion(self, correo: str, contrasena: str) -> Usuario:
        datos = await self.cliente.solicitar(
            "POST",
            "/login",
            datos={
                "email": correo,
                "password": contrasena,
                "device_name": config.DEVICE_NAME,
            },
        )
        self.cliente.token = datos["token"]
        await self.preferencias.set(config.TOKEN_KEY, datos["token"])
        self.usuario = Usuario.desde_api(datos["user"])
        return self.usuario

    async def restaurar_sesion(self) -> Usuario | None:
        """Si hay un token guardado y sigue siendo válido, devuelve el usuario."""
        token = await self.preferencias.get(config.TOKEN_KEY)
        if not token:
            return None

        self.cliente.token = token
        try:
            respuesta = await self.cliente.solicitar("GET", "/me", avisar_401=False)
        except SesionExpirada:
            await self.limpiar()
            return None

        self.usuario = Usuario.desde_api(respuesta["data"])
        return self.usuario

    async def cerrar_sesion(self) -> None:
        """Revoca el token en el servidor y borra la sesión local."""
        try:
            await self.cliente.solicitar("POST", "/logout", avisar_401=False)
        except ApiError:
            pass  # Aunque el servidor no responda, la sesión local se cierra igual.
        await self.limpiar()

    async def limpiar(self) -> None:
        self.cliente.token = None
        self.usuario = None
        await self.preferencias.remove(config.TOKEN_KEY)