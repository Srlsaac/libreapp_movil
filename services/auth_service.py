"""Servicio de sesión: login, logout y recuperación del token guardado."""
import flet as ft

import config
from models import Usuario
from services.api_client import ApiClient, ApiError, SesionExpirada


class AuthService:
    def __init__(self, cliente: ApiClient):
        self.cliente = cliente
        self.usuario: Usuario | None = None
        self.sesion_vencida = False  # True si el token guardado ya no era válido al abrir la app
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
        self.cliente.usuario_id = self.usuario.id
        self.sesion_vencida = False
        return self.usuario

    async def restaurar_sesion(self) -> Usuario | None:
        """Si hay un token guardado y sigue siendo válido, devuelve el usuario.

        Sin conexión usa la copia local de /me, así la app abre con los datos guardados.
        """
        token = await self.preferencias.get(config.TOKEN_KEY)
        if not token:
            return None

        self.cliente.token = token
        try:
            respuesta = await self.cliente.solicitar("GET", "/me", avisar_401=False)
        except SesionExpirada:
            self.sesion_vencida = True
            await self.limpiar()
            return None

        self.usuario = Usuario.desde_api(respuesta["data"])
        self.cliente.usuario_id = self.usuario.id
        return self.usuario

    async def cerrar_sesion(self) -> None:
        """Revoca el token en el servidor y borra la sesión y los datos locales."""
        try:
            await self.cliente.solicitar("POST", "/logout", avisar_401=False)
        except ApiError:
            pass  # Aunque el servidor no responda, la sesión local se cierra igual.
        self.cliente.cache.limpiar()
        await self.limpiar()

    async def limpiar(self) -> None:
        self.cliente.token = None
        self.cliente.usuario_id = None
        self.usuario = None
        await self.preferencias.remove(config.TOKEN_KEY)