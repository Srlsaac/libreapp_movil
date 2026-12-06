"""Componentes reutilizables de la interfaz."""
import inspect

import flet as ft

from services.api_client import ApiError, ErrorValidacion

# Colores de estado de la aplicación.
COLOR_EXITO = ft.Colors.GREEN_700
COLOR_ERROR = ft.Colors.RED_700
COLOR_ALERTA = ft.Colors.ORANGE_700


def texto_error(ex: ApiError) -> str:
    """Mensaje legible para mostrar al usuario."""
    if isinstance(ex, ErrorValidacion):
        return ex.primer_mensaje()
    return ex.mensaje


def aviso(page: ft.Page, mensaje: str, color=COLOR_EXITO) -> None:
    """Muestra un aviso emergente en la parte inferior."""
    page.show_dialog(ft.SnackBar(content=ft.Text(mensaje), bgcolor=color))


async def ejecutar(resultado) -> None:
    """Espera el resultado si es una corrutina; si no, no hace nada."""
    if inspect.isawaitable(resultado):
        await resultado


def AvisoError(mensaje: str, al_reintentar) -> ft.Control:
    """Mensaje de error con botón para reintentar (componente reutilizable)."""
    return ft.Column(
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=10,
        controls=[
            ft.Icon(ft.Icons.ERROR_OUTLINE, color=COLOR_ERROR, size=40),
            ft.Text(mensaje, color=COLOR_ERROR, text_align=ft.TextAlign.CENTER),
            ft.Button(content="Reintentar", icon=ft.Icons.REFRESH, on_click=al_reintentar),
        ],
    )