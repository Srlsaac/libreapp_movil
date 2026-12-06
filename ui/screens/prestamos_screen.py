"""Pantalla de préstamos: historial con filtros, orden, paginación y acciones."""
from datetime import datetime
from functools import partial

import flet as ft

from services.api_client import ApiError, SesionExpirada
from ui.components import COLOR_ERROR, COLOR_EXITO, AvisoError, aviso, texto_error

OPCIONES_ESTADO = [
    ("todos", "Todos"),
    ("pending", "Pendiente"),
    ("active", "Activo"),
    ("returned", "Devuelto"),
    ("rejected", "Rechazado"),
]


class PrestamosScreen:
    def __init__(self, page: ft.Page, servicio, usuario, solo_vencidos: bool = False):
        self.page = page
        self.servicio = servicio
        self.es_admin = usuario.es_admin
        self.solo_vencidos = solo_vencidos  # True = pantalla «Vencidos» (regla de negocio)
        self.pagina = 1
        self.ultima_pagina = 1
        self.prestamos: list = []
        self.orden_columna: int | None = None
        self.orden_ascendente = True

        # Filtros aplicados.
        self.estado = ""
        self.vencidos = solo_vencidos
        self.desde = ""
        self.hasta = ""

        self.filtro_estado = ft.Dropdown(
            label="Estado",
            width=170,
            value="todos",
            options=[ft.DropdownOption(key=k, text=t) for k, t in OPCIONES_ESTADO],
        )
        self.filtro_vencidos = ft.Switch(label="Solo vencidos", value=solo_vencidos)
        self.campo_desde = ft.TextField(label="Desde", width=140, read_only=True)
        self.campo_hasta = ft.TextField(label="Hasta", width=140, read_only=True)

        self.contenido = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO)
        self.indicador = ft.Text("")
        self.anterior = ft.IconButton(icon=ft.Icons.CHEVRON_LEFT, on_click=self._anterior)
        self.siguiente = ft.IconButton(icon=ft.Icons.CHEVRON_RIGHT, on_click=self._siguiente)

        filtros = ft.Row(
            wrap=True,
            run_spacing=10,
            controls=[
                self.filtro_estado,
                self.filtro_vencidos,
                self.campo_desde,
                ft.IconButton(
                    icon=ft.Icons.CALENDAR_MONTH,
                    tooltip="Elegir fecha inicial",
                    on_click=partial(self._elegir_fecha, "desde"),
                ),
                self.campo_hasta,
                ft.IconButton(
                    icon=ft.Icons.CALENDAR_MONTH,
                    tooltip="Elegir fecha final",
                    on_click=partial(self._elegir_fecha, "hasta"),
                ),
                ft.Button(content="Filtrar", icon=ft.Icons.FILTER_ALT, on_click=self._filtrar),
                ft.OutlinedButton(content="Limpiar", on_click=self._limpiar),
            ],
        )

        if solo_vencidos:
            titulo = "Préstamos vencidos"
        else:
            titulo = "Historial de préstamos" if self.es_admin else "Mis préstamos"

        self.vista = ft.Column(
            expand=True,
            spacing=15,
            controls=[
                ft.Text(titulo, size=22, weight=ft.FontWeight.BOLD),
                filtros,
                self.contenido,
                ft.Row(
                    alignment=ft.MainAxisAlignment.CENTER,
                    controls=[self.anterior, self.indicador, self.siguiente],
                ),
            ],
        )

    async def cargar(self) -> None:
        self.contenido.controls = [
            ft.Row(controls=[ft.ProgressRing()], alignment=ft.MainAxisAlignment.CENTER)
        ]
        self.vista.update()

        try:
            prestamos, meta = await self.servicio.listar(
                self.pagina, self.estado, self.vencidos, self.desde, self.hasta
            )
        except SesionExpirada:
            return
        except ApiError as ex:
            self.contenido.controls = [
                AvisoError(mensaje=texto_error(ex), al_reintentar=self._reintentar)
            ]
            self.vista.update()
            return

        # Si se canceló el último registro de la página, se retrocede una página.
        if not prestamos and self.pagina > 1:
            self.pagina -= 1
            await self.cargar()
            return

        self.prestamos = prestamos
        self.ultima_pagina = meta.get("last_page", 1)
        self.indicador.value = f"Página {self.pagina} de {self.ultima_pagina}"
        self.anterior.disabled = self.pagina <= 1
        self.siguiente.disabled = self.pagina >= self.ultima_pagina
        self._mostrar_tabla()

    def _columnas(self) -> list:
        """(título, función que devuelve el valor para ordenar)."""
        columnas = [("Libro", lambda p: p.libro.lower())]
        if self.es_admin:
            columnas.append(("Usuario", lambda p: p.usuario.lower()))
        columnas += [
            ("Estado", lambda p: p.estado_texto),
            ("Solicitado", lambda p: p.fecha_solicitud),
            ("Vence", lambda p: p.vence),
        ]
        return columnas

    def _mostrar_tabla(self) -> None:
        if not self.prestamos:
            mensaje = "No hay préstamos vencidos." if self.vencidos else "No se encontraron préstamos."
            self.contenido.controls = [ft.Text(mensaje)]
            self.vista.update()
            return

        columnas = self._columnas()
        prestamos = list(self.prestamos)
        if self.orden_columna is not None and self.orden_columna < len(columnas):
            clave = columnas[self.orden_columna][1]
            prestamos.sort(key=clave, reverse=not self.orden_ascendente)

        encabezados = [
            ft.DataColumn(label=ft.Text(titulo), on_sort=self._ordenar) for titulo, _ in columnas
        ]
        encabezados.append(ft.DataColumn(label=ft.Text("Acciones")))

        filas = []
        for p in prestamos:
            celdas = [ft.DataCell(ft.Text(p.libro))]
            if self.es_admin:
                celdas.append(ft.DataCell(ft.Text(p.usuario)))
            celdas += [
                ft.DataCell(ft.Text(p.estado_texto, color=p.estado_color)),
                ft.DataCell(ft.Text(p.fecha_solicitud or "—")),
                ft.DataCell(ft.Text(p.vence or "—", color=COLOR_ERROR if p.vencido else None)),
                ft.DataCell(ft.Row(spacing=0, controls=self._acciones(p))),
            ]
            filas.append(ft.DataRow(cells=celdas))

        tabla = ft.DataTable(
            columns=encabezados,
            rows=filas,
            sort_column_index=self.orden_columna,
            sort_ascending=self.orden_ascendente,
        )
        self.contenido.controls = [ft.Row(controls=[tabla], scroll=ft.ScrollMode.AUTO)]
        self.vista.update()

    def _acciones(self, p) -> list:
        """Botones disponibles según el rol y el estado del préstamo."""
        botones = []
        if self.es_admin and p.estado == "pending":
            botones.append(self._boton(ft.Icons.CHECK_CIRCLE, "Aprobar", COLOR_EXITO, p, "aprobar"))
            botones.append(self._boton(ft.Icons.CANCEL, "Rechazar", COLOR_ERROR, p, "rechazar"))
        if self.es_admin and p.estado == "active":
            botones.append(self._boton(ft.Icons.ASSIGNMENT_RETURN, "Marcar devuelto", None, p, "devolver"))
        if not self.es_admin and p.estado == "pending":
            botones.append(self._boton(ft.Icons.DELETE, "Cancelar solicitud", COLOR_ERROR, p, "cancelar"))
        return botones

    def _boton(self, icono, ayuda, color, prestamo, accion) -> ft.IconButton:
        return ft.IconButton(
            icon=icono,
            icon_color=color,
            tooltip=ayuda,
            on_click=partial(self._confirmar, prestamo, accion),
        )

    async def _confirmar(self, prestamo, accion: str, e) -> None:
        textos = {
            "aprobar": ("Aprobar préstamo", "¿Aprobar el préstamo de", "Préstamo aprobado."),
            "rechazar": ("Rechazar solicitud", "¿Rechazar la solicitud de", "Solicitud rechazada."),
            "devolver": ("Registrar devolución", "¿Marcar como devuelto", "Devolución registrada."),
            "cancelar": ("Cancelar solicitud", "¿Cancelar la solicitud de", "Solicitud cancelada."),
        }
        titulo, pregunta, exito = textos[accion]

        async def cancelar(ev):
            self.page.pop_dialog()

        async def confirmar(ev):
            self.page.pop_dialog()
            await self._ejecutar(prestamo, accion, exito)

        self.page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=ft.Text(titulo),
                content=ft.Text(f"{pregunta} «{prestamo.libro}»?"),
                actions=[
                    ft.TextButton(content="Volver", on_click=cancelar),
                    ft.TextButton(content="Confirmar", on_click=confirmar),
                ],
            )
        )

    async def _ejecutar(self, prestamo, accion: str, exito: str) -> None:
        operaciones = {
            "aprobar": self.servicio.aprobar,
            "rechazar": self.servicio.rechazar,
            "devolver": self.servicio.devolver,
            "cancelar": self.servicio.cancelar,
        }
        try:
            await operaciones[accion](prestamo.id)
        except SesionExpirada:
            return
        except ApiError as ex:
            aviso(self.page, texto_error(ex), COLOR_ERROR)
            return

        aviso(self.page, exito, COLOR_EXITO)
        await self.cargar()

    async def _ordenar(self, e) -> None:
        self.orden_columna = e.column_index
        self.orden_ascendente = e.ascending
        self._mostrar_tabla()

    async def _elegir_fecha(self, cual: str, e) -> None:
        async def al_elegir(ev):
            fecha = ev.control.value
            if not fecha:
                return
            texto = fecha.date().isoformat() if isinstance(fecha, datetime) else fecha.isoformat()
            if cual == "desde":
                self.campo_desde.value = texto
            else:
                self.campo_hasta.value = texto
            self.vista.update()

        self.page.show_dialog(
            ft.DatePicker(
                first_date=datetime(2020, 1, 1),
                last_date=datetime(2100, 12, 31),
                on_change=al_elegir,
            )
        )

    async def _filtrar(self, e) -> None:
        desde = self.campo_desde.value or ""
        hasta = self.campo_hasta.value or ""
        self.campo_hasta.error = None
        if desde and hasta and hasta < desde:
            self.campo_hasta.error = "Debe ser igual o posterior a la fecha inicial."
            self.vista.update()
            return

        seleccion = self.filtro_estado.value
        self.estado = "" if seleccion in (None, "todos") else seleccion
        self.vencidos = bool(self.filtro_vencidos.value)
        self.desde = desde
        self.hasta = hasta
        self.pagina = 1
        await self.cargar()

    async def _limpiar(self, e) -> None:
        self.filtro_estado.value = "todos"
        self.filtro_vencidos.value = self.solo_vencidos
        self.campo_desde.value = ""
        self.campo_hasta.value = ""
        self.campo_hasta.error = None
        self.estado, self.vencidos, self.desde, self.hasta = "", self.solo_vencidos, "", ""
        self.pagina = 1
        await self.cargar()

    async def _reintentar(self, e) -> None:
        await self.cargar()

    async def _anterior(self, e) -> None:
        if self.pagina > 1:
            self.pagina -= 1
            await self.cargar()

    async def _siguiente(self, e) -> None:
        if self.pagina < self.ultima_pagina:
            self.pagina += 1
            await self.cargar()