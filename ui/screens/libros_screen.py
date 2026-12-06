"""Pantalla de libros: listado, búsqueda, filtro por categoría, paginación, gestión y solicitud."""
from functools import partial

import flet as ft

from services.api_client import ApiError, SesionExpirada
from ui.components import COLOR_ERROR, COLOR_EXITO, AvisoError, aviso, texto_error


class LibrosScreen:
    def __init__(self, page: ft.Page, servicio, categorias, prestamos, usuario, al_abrir_formulario):
        self.page = page
        self.servicio = servicio
        self.categorias = categorias
        self.prestamos = prestamos
        self.es_admin = usuario.es_admin
        self.al_abrir_formulario = al_abrir_formulario  # función async(libro_id | None)
        self.pagina = 1
        self.ultima_pagina = 1
        self.busqueda = ""
        self.categoria_id: int | None = None
        self._opciones_cargadas = False

        self.campo_busqueda = ft.TextField(
            label="Buscar por título o autor", width=300, on_submit=self._buscar
        )
        self.filtro_categoria = ft.Dropdown(
            label="Categoría",
            width=220,
            value="todas",
            options=[ft.DropdownOption(key="todas", text="Todas")],
        )
        self.boton_buscar = ft.Button(content="Buscar", icon=ft.Icons.SEARCH, on_click=self._buscar)
        self.contenido = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO)
        self.indicador = ft.Text("")
        self.anterior = ft.IconButton(icon=ft.Icons.CHEVRON_LEFT, on_click=self._anterior)
        self.siguiente = ft.IconButton(icon=ft.Icons.CHEVRON_RIGHT, on_click=self._siguiente)

        encabezado = [self.campo_busqueda, self.filtro_categoria, self.boton_buscar]
        if self.es_admin:
            encabezado.append(
                ft.Button(content="Nuevo libro", icon=ft.Icons.ADD, on_click=self._nuevo)
            )

        self.vista = ft.Column(
            expand=True,
            spacing=15,
            controls=[
                ft.Row(controls=encabezado, wrap=True),
                self.contenido,
                ft.Row(
                    alignment=ft.MainAxisAlignment.CENTER,
                    controls=[self.anterior, self.indicador, self.siguiente],
                ),
            ],
        )

    async def _cargar_opciones(self) -> None:
        """Llena el Dropdown de categorías con las de la API (una sola vez)."""
        if self._opciones_cargadas:
            return
        try:
            categorias = await self.categorias.listar()
        except SesionExpirada:
            raise
        except ApiError:
            return  # Sin categorías el filtro queda solo con «Todas».
        self.filtro_categoria.options = [ft.DropdownOption(key="todas", text="Todas")] + [
            ft.DropdownOption(key=str(i), text=n) for i, n in categorias
        ]
        self._opciones_cargadas = True

    async def cargar(self) -> None:
        """Pide los libros a la API y los muestra."""
        self.contenido.controls = [
            ft.Row(controls=[ft.ProgressRing()], alignment=ft.MainAxisAlignment.CENTER)
        ]
        self.vista.update()

        try:
            await self._cargar_opciones()
            libros, meta = await self.servicio.listar(self.pagina, self.busqueda, self.categoria_id)
        except SesionExpirada:
            return  # El cliente ya llevó al usuario al login.
        except ApiError as ex:
            self.contenido.controls = [
                AvisoError(mensaje=texto_error(ex), al_reintentar=self._reintentar)
            ]
            self.vista.update()
            return

        # Si se eliminó el último libro de la página, se retrocede una página.
        if not libros and self.pagina > 1:
            self.pagina -= 1
            await self.cargar()
            return

        self.ultima_pagina = meta.get("last_page", 1)
        self.indicador.value = f"Página {self.pagina} de {self.ultima_pagina}"
        self.anterior.disabled = self.pagina <= 1
        self.siguiente.disabled = self.pagina >= self.ultima_pagina

        if libros:
            self.contenido.controls = [
                ft.Row(controls=[self._tabla(libros)], scroll=ft.ScrollMode.AUTO)
            ]
        else:
            self.contenido.controls = [ft.Text("No se encontraron libros.")]
        self.vista.update()

    def _tabla(self, libros) -> ft.DataTable:
        columnas = [
            ft.DataColumn(label=ft.Text("Título")),
            ft.DataColumn(label=ft.Text("Autor")),
            ft.DataColumn(label=ft.Text("Categoría")),
            ft.DataColumn(label=ft.Text("Copias")),
            ft.DataColumn(label=ft.Text("Estado")),
            ft.DataColumn(label=ft.Text("Acciones")),
        ]

        filas = []
        for libro in libros:
            celdas = [
                ft.DataCell(ft.Text(libro.titulo)),
                ft.DataCell(ft.Text(libro.autor)),
                ft.DataCell(ft.Text(libro.categoria)),
                ft.DataCell(ft.Text(f"{libro.copias_disponibles} / {libro.copias_total}")),
                ft.DataCell(
                    ft.Text(
                        "Activo" if libro.activo else "Inactivo",
                        color=COLOR_EXITO if libro.activo else ft.Colors.GREY,
                    )
                ),
                ft.DataCell(ft.Row(spacing=0, controls=self._acciones(libro))),
            ]
            filas.append(ft.DataRow(cells=celdas))

        return ft.DataTable(columns=columnas, rows=filas)

    def _acciones(self, libro) -> list:
        """Admin: editar y eliminar. Lector: solicitar si hay copias."""
        if self.es_admin:
            return [
                ft.IconButton(
                    icon=ft.Icons.EDIT,
                    tooltip="Editar",
                    on_click=partial(self._editar, libro),
                ),
                ft.IconButton(
                    icon=ft.Icons.DELETE,
                    icon_color=COLOR_ERROR,
                    tooltip="Eliminar",
                    on_click=partial(self._confirmar_eliminar, libro),
                ),
            ]
        if libro.activo and libro.copias_disponibles > 0:
            return [
                ft.IconButton(
                    icon=ft.Icons.BOOKMARK_ADD,
                    icon_color=COLOR_EXITO,
                    tooltip="Solicitar préstamo",
                    on_click=partial(self._confirmar_solicitud, libro),
                )
            ]
        return [ft.Text("Sin copias", color=ft.Colors.GREY)]

    async def _nuevo(self, e) -> None:
        await self.al_abrir_formulario(None)

    async def _editar(self, libro, e) -> None:
        await self.al_abrir_formulario(libro.id)

    async def _reintentar(self, e) -> None:
        await self.cargar()

    async def _buscar(self, e) -> None:
        self.busqueda = (self.campo_busqueda.value or "").strip()
        seleccion = self.filtro_categoria.value
        self.categoria_id = int(seleccion) if seleccion and seleccion != "todas" else None
        self.pagina = 1
        await self.cargar()

    async def _anterior(self, e) -> None:
        if self.pagina > 1:
            self.pagina -= 1
            await self.cargar()

    async def _siguiente(self, e) -> None:
        if self.pagina < self.ultima_pagina:
            self.pagina += 1
            await self.cargar()

    async def _confirmar_eliminar(self, libro, e) -> None:
        async def cancelar(ev):
            self.page.pop_dialog()

        async def confirmar(ev):
            self.page.pop_dialog()
            await self._eliminar(libro)

        self.page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=ft.Text("Eliminar libro"),
                content=ft.Text(f"¿Eliminar «{libro.titulo}»? Esta acción no se puede deshacer."),
                actions=[
                    ft.TextButton(content="Cancelar", on_click=cancelar),
                    ft.TextButton(content="Eliminar", on_click=confirmar),
                ],
            )
        )

    async def _eliminar(self, libro) -> None:
        try:
            await self.servicio.eliminar(libro.id)
        except SesionExpirada:
            return
        except ApiError as ex:
            aviso(self.page, texto_error(ex), COLOR_ERROR)
            return

        aviso(self.page, "Libro eliminado correctamente.", COLOR_EXITO)
        await self.cargar()

    async def _confirmar_solicitud(self, libro, e) -> None:
        async def cancelar(ev):
            self.page.pop_dialog()

        async def confirmar(ev):
            self.page.pop_dialog()
            await self._solicitar(libro)

        self.page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=ft.Text("Solicitar préstamo"),
                content=ft.Text(f"¿Solicitar el préstamo de «{libro.titulo}»?"),
                actions=[
                    ft.TextButton(content="Cancelar", on_click=cancelar),
                    ft.TextButton(content="Solicitar", on_click=confirmar),
                ],
            )
        )

    async def _solicitar(self, libro) -> None:
        try:
            await self.prestamos.solicitar(libro.id)
        except SesionExpirada:
            return
        except ApiError as ex:
            # Incluye el 422 de la API: sin copias o más de 3 préstamos en curso.
            aviso(self.page, texto_error(ex), COLOR_ERROR)
            return

        aviso(self.page, "Solicitud enviada. Espera la aprobación del administrador.", COLOR_EXITO)
        await self.cargar()