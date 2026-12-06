"""Pantalla de formulario para crear o editar una categoría."""
import flet as ft

import validators
from services.api_client import ApiError, ErrorValidacion, SesionExpirada
from ui.components import COLOR_ERROR, COLOR_EXITO, aviso, texto_error


class CategoriaFormScreen:
    def __init__(self, page, servicio, categoria, al_volver):
        self.page = page
        self.servicio = servicio
        self.categoria = categoria  # None = crear
        self.al_volver = al_volver  # función async sin argumentos

        self.nombre = ft.TextField(label="Nombre", value=categoria.nombre if categoria else "")
        self.descripcion = ft.TextField(
            label="Descripción (opcional)",
            value=categoria.descripcion if categoria else "",
            multiline=True,
            min_lines=2,
            max_lines=4,
        )
        self.campos = {"name": self.nombre, "description": self.descripcion}

        self.vista = ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            spacing=15,
            controls=[
                ft.Text(
                    "Editar categoría" if categoria else "Nueva categoría",
                    size=22,
                    weight=ft.FontWeight.BOLD,
                ),
                ft.Column(
                    width=500,
                    spacing=15,
                    controls=[
                        self.nombre,
                        self.descripcion,
                        ft.Row(
                            controls=[
                                ft.Button(content="Guardar", icon=ft.Icons.SAVE, on_click=self._guardar),
                                ft.OutlinedButton(content="Cancelar", on_click=self._cancelar),
                            ]
                        ),
                    ],
                ),
            ],
        )

    async def _cancelar(self, e) -> None:
        await self.al_volver()

    def _limpiar_errores(self) -> None:
        for campo in self.campos.values():
            campo.error = None

    def _validar(self) -> dict | None:
        self._limpiar_errores()
        self.nombre.error = validators.validar_texto(self.nombre.value, "El nombre", 2, 100)
        self.descripcion.error = validators.validar_texto(
            self.descripcion.value, "La descripción", 0, 500, obligatorio=False
        )

        if any(campo.error for campo in self.campos.values()):
            self.vista.update()
            return None

        return {
            "name": self.nombre.value.strip(),
            "description": (self.descripcion.value or "").strip() or None,
        }

    async def _guardar(self, e) -> None:
        datos = self._validar()
        if datos is None:
            return

        async def cancelar(ev):
            self.page.pop_dialog()

        async def confirmar(ev):
            self.page.pop_dialog()
            await self._enviar(datos)

        accion = "Guardar los cambios de" if self.categoria else "Crear"
        self.page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=ft.Text("Confirmar"),
                content=ft.Text(f"¿{accion} la categoría «{datos['name']}»?"),
                actions=[
                    ft.TextButton(content="Cancelar", on_click=cancelar),
                    ft.TextButton(content="Confirmar", on_click=confirmar),
                ],
            )
        )

    async def _enviar(self, datos: dict) -> None:
        try:
            if self.categoria:
                await self.servicio.actualizar(self.categoria.id, datos)
            else:
                await self.servicio.crear(datos)
        except SesionExpirada:
            return
        except ErrorValidacion as ex:
            self._mostrar_errores_api(ex)
            return
        except ApiError as ex:
            aviso(self.page, texto_error(ex), COLOR_ERROR)
            return

        aviso(self.page, "Categoría guardada correctamente.", COLOR_EXITO)
        await self.al_volver()

    def _mostrar_errores_api(self, ex: ErrorValidacion) -> None:
        """Muestra el mensaje 422 de la API bajo cada campo."""
        self._limpiar_errores()
        sin_campo = []
        for nombre, mensajes in ex.errores.items():
            if nombre in self.campos and mensajes:
                self.campos[nombre].error = mensajes[0]
            elif mensajes:
                sin_campo.append(mensajes[0])
        self.vista.update()
        if sin_campo:
            aviso(self.page, sin_campo[0], COLOR_ERROR)