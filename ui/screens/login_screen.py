"""Pantalla de inicio de sesión."""
import flet as ft

import validators
from services.api_client import ApiError, ErrorValidacion

VERDE_OSCURO = "#1b3a32"
DORADO = "#c9a24b"


class LoginScreen:
    def __init__(self, auth, al_iniciar_sesion, mensaje: str | None = None):
        self.auth = auth
        self.al_iniciar_sesion = al_iniciar_sesion  # función async que recibe el usuario

        self.correo = ft.TextField(
            label="Correo",
            prefix_icon=ft.Icons.EMAIL_OUTLINED,
            keyboard_type=ft.KeyboardType.EMAIL,
            autofocus=True,
            border_radius=12,
            on_submit=self._entrar,
        )
        self.contrasena = ft.TextField(
            label="Contraseña",
            prefix_icon=ft.Icons.LOCK_OUTLINE,
            password=True,
            can_reveal_password=True,
            border_radius=12,
            on_submit=self._entrar,
        )
        self.mensaje = ft.Text(mensaje or "", color=ft.Colors.RED, text_align=ft.TextAlign.CENTER)
        self.cargando = ft.ProgressRing(visible=False, width=24, height=24)
        self.boton = ft.Button(
            content="Iniciar sesión",
            icon=ft.Icons.LOGIN,
            height=48,
            on_click=self._entrar,
        )

        tarjeta = ft.Container(
            width=400,
            padding=32,
            border_radius=20,
            bgcolor=ft.Colors.SURFACE,
            shadow=ft.BoxShadow(blur_radius=30, color=ft.Colors.with_opacity(0.3, ft.Colors.BLACK)),
            content=ft.Column(
                spacing=16,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.CENTER,
                        controls=[ft.Icon(ft.Icons.MENU_BOOK, size=56, color=DORADO)],
                    ),
                    ft.Text("LibreApp", size=32, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER),
                    ft.Text(
                        "Inicia sesión para continuar",
                        text_align=ft.TextAlign.CENTER,
                        color=ft.Colors.GREY,
                    ),
                    self.correo,
                    self.contrasena,
                    self.mensaje,
                    self.boton,
                    ft.Row(controls=[self.cargando], alignment=ft.MainAxisAlignment.CENTER),
                ],
            ),
        )

        self.vista = ft.Container(
            expand=True,
            bgcolor=VERDE_OSCURO,
            content=ft.Column(
                expand=True,
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                scroll=ft.ScrollMode.AUTO,
                controls=[tarjeta],
            ),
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
            self.vista.update()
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