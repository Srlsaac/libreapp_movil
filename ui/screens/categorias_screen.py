"""Pantalla de categorías: gráfico circular, listado y gestión."""
from functools import partial

import flet as ft
import flet_charts as fch

from services.api_client import ApiError, SesionExpirada
from ui.components import COLOR_ERROR, COLOR_EXITO, AvisoError, aviso, texto_error

COLORES = [
    ft.Colors.BLUE,
    ft.Colors.GREEN,
    ft.Colors.ORANGE,
    ft.Colors.PURPLE,
    ft.Colors.RED,
    ft.Colors.TEAL,
    ft.Colors.AMBER,
    ft.Colors.PINK,
]


class CategoriasScreen:
    def __init__(self, page: ft.Page, servicio, usuario, al_abrir_formulario):
        self.page = page
        self.servicio = servicio
        self.es_admin = usuario.es_admin
        self.al_abrir_formulario = al_abrir_formulario  # función async(categoria | None)

        encabezado = [ft.Text("Categorías", size=22, weight=ft.FontWeight.BOLD)]
        if self.es_admin:
            encabezado.append(
                ft.Button(content="Nueva categoría", icon=ft.Icons.ADD, on_click=self._nueva)
            )

        self.contenido = ft.Column(spacing=20)
        self.vista = ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            spacing=15,
            controls=[ft.Row(controls=encabezado, wrap=True), self.contenido],
        )

    async def cargar(self) -> None:
        self.contenido.controls = [
            ft.Row(controls=[ft.ProgressRing()], alignment=ft.MainAxisAlignment.CENTER)
        ]
        self.vista.update()

        try:
            categorias = await self.servicio.listar_completo()
        except SesionExpirada:
            return
        except ApiError as ex:
            self.contenido.controls = [
                AvisoError(mensaje=texto_error(ex), al_reintentar=self._reintentar)
            ]
            self.vista.update()
            return

        if not categorias:
            self.contenido.controls = [ft.Text("No hay categorías registradas.")]
        else:
            self.contenido.controls = [
                ft.Text("Libros por categoría", weight=ft.FontWeight.BOLD),
                self._grafico(categorias),
                ft.Row(controls=[self._tabla(categorias)], scroll=ft.ScrollMode.AUTO),
            ]
        self.vista.update()

    def _grafico(self, categorias) -> ft.Control:
        con_libros = [c for c in categorias if c.libros > 0]
        if not con_libros:
            return ft.Text("Aún no hay libros para graficar.")

        secciones = [
            fch.PieChartSection(
                value=c.libros,
                title=f"{c.nombre} ({c.libros})",
                color=COLORES[i % len(COLORES)],
                radius=90,
            )
            for i, c in enumerate(con_libros)
        ]
        return ft.Container(
            height=300,
            content=fch.PieChart(sections=secciones, sections_space=2, center_space_radius=30),
        )

    def _tabla(self, categorias) -> ft.DataTable:
        columnas = [
            ft.DataColumn(label=ft.Text("Nombre")),
            ft.DataColumn(label=ft.Text("Descripción")),
            ft.DataColumn(label=ft.Text("Libros"), numeric=True),
        ]
        if self.es_admin:
            columnas.append(ft.DataColumn(label=ft.Text("Acciones")))

        filas = []
        for categoria in categorias:
            celdas = [
                ft.DataCell(ft.Text(categoria.nombre)),
                ft.DataCell(ft.Text(categoria.descripcion or "—")),
                ft.DataCell(ft.Text(str(categoria.libros))),
            ]
            if self.es_admin:
                celdas.append(
                    ft.DataCell(
                        ft.Row(
                            spacing=0,
                            controls=[
                                ft.IconButton(
                                    icon=ft.Icons.EDIT,
                                    tooltip="Editar",
                                    on_click=partial(self._editar, categoria),
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.DELETE,
                                    icon_color=COLOR_ERROR,
                                    tooltip="Eliminar",
                                    on_click=partial(self._confirmar_eliminar, categoria),
                                ),
                            ],
                        )
                    )
                )
            filas.append(ft.DataRow(cells=celdas))

        return ft.DataTable(columns=columnas, rows=filas)

    async def _nueva(self, e) -> None:
        await self.al_abrir_formulario(None)

    async def _editar(self, categoria, e) -> None:
        await self.al_abrir_formulario(categoria)

    async def _reintentar(self, e) -> None:
        await self.cargar()

    async def _confirmar_eliminar(self, categoria, e) -> None:
        async def cancelar(ev):
            self.page.pop_dialog()

        async def confirmar(ev):
            self.page.pop_dialog()
            await self._eliminar(categoria)

        self.page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=ft.Text("Eliminar categoría"),
                content=ft.Text(f"¿Eliminar «{categoria.nombre}»? Esta acción no se puede deshacer."),
                actions=[
                    ft.TextButton(content="Cancelar", on_click=cancelar),
                    ft.TextButton(content="Eliminar", on_click=confirmar),
                ],
            )
        )

    async def _eliminar(self, categoria) -> None:
        try:
            await self.servicio.eliminar(categoria.id)
        except SesionExpirada:
            return
        except ApiError as ex:
            aviso(self.page, texto_error(ex), COLOR_ERROR)
            return

        aviso(self.page, "Categoría eliminada correctamente.", COLOR_EXITO)
        await self.cargar()