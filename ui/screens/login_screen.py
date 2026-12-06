"""Pantalla de inicio de sesión."""
import flet as ft

import validators
from services.api_client import ApiError, ErrorValidacion


class LoginScreen:
    def __init__(self, auth, al_iniciar_sesion, mensaje: str | None = None):
        self.auth = auth
        self.al_iniciar_sesion = al_iniciar_sesion  # función async que recibe el usuario

        self.correo = ft.TextField(
            label="Correo",
            keyboard_type=ft.KeyboardType.EMAIL,
            autofocus=True,
            on_submit=self._entrar,
        )
        self.contrasena = ft.TextField(
            label="Contraseña",
            password=True,
            can_reveal_password=True,
            on_submit=self._entrar,
        )
        self.mensaje = ft.Text(mensaje or "", color=ft.Colors.RED)
        self.cargando = ft.ProgressRing(visible=False, width=24, height=24)
        self.boton = ft.Button(content="Iniciar sesión", icon=ft.Icons.LOGIN, on_click=self._entrar)

        formulario = ft.Column(
            width=360,
            spacing=15,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[
                ft.Text("LibreApp", size=32, weight=ft.FontWeight.BOLD),
                ft.Text("Inicia sesión para continuar"),
                self.correo,
                self.contrasena,
                self.mensaje,
                self.boton,
                ft.Row(controls=[self.cargando], alignment=ft.MainAxisAlignment.CENTER),
            ],
        )
        self.vista = ft.Column(
            expand=True,
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[formulario],
        )

    def _ocupado(self, ocupado: bool) -> None:
        """Muestra u oculta el indicador de carga y bloquea el botón."""
        self.cargando.visible = ocupado
        self.boton.disabled = ocupado
        self.vista.update()

    async def _entrar(self, e):
        error = validators.validar_correo(self.correo.value) or validators.validar_obligatorio(
            self.contrasena.value, "La contraseña es obligatoria."
        )
        if error:
            self.mensaje.value = error
            return

        self.mensaje.value = ""
        self._ocupado(True)
        try:
            usuario = await self.auth.iniciar_sesion(self.correo.value.strip(), self.contrasena.value)
        except ErrorValidacion as ex:
            self.mensaje.value = ex.primer_mensaje()
        except ApiError as ex:
            self.mensaje.value = ex.mensaje
        else:
            await self.al_iniciar_sesion(usuario)
            return

        self._ocupado(False)