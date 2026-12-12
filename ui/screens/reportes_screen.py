"""Pantalla de reportes: exportar el historial de préstamos a Excel o PDF con filtros."""
from datetime import datetime
from functools import partial

import flet as ft

from services.api_client import ApiError, SesionExpirada
from ui.components import COLOR_ERROR, COLOR_EXITO, aviso, texto_error

OPCIONES_ESTADO = [
    ("todos", "Todos"),
    ("pending", "Pendiente"),
    ("active", "Activo"),
    ("returned", "Devuelto"),
    ("rejected", "Rechazado"),
]

NOMBRES_FORMATO = {"xlsx": "Excel", "pdf": "PDF"}


class ReportesScreen:
    def __init__(self, page: ft.Page, servicio, categorias):
        self.page = page
        self.servicio = servicio
        self.categorias = categorias
        # Servicio de Flet que abre direcciones en el navegador del dispositivo.
        self.lanzador = ft.UrlLauncher()

        self.filtro_estado = ft.Dropdown(
            label="Estado",
            width=200,
            value="todos",
            options=[ft.DropdownOption(key=k, text=t) for k, t in OPCIONES_ESTADO],
        )
        self.filtro_categoria = ft.Dropdown(
            label="Categoría",
            width=220,
            value="todas",
            options=[ft.DropdownOption(key="todas", text="Todas")],
        )
        self.campo_desde = ft.TextField(label="Desde", width=140, read_only=True)
        self.campo_hasta = ft.TextField(label="Hasta", width=140, read_only=True)
        self.cargando = ft.ProgressRing(visible=False, width=24, height=24)
        self.boton_excel = ft.Button(
            content="Exportar a Excel",
            icon=ft.Icons.TABLE_CHART,
            on_click=partial(self._exportar, "xlsx"),
        )
        self.boton_pdf = ft.Button(
            content="Exportar a PDF",
            icon=ft.Icons.PICTURE_AS_PDF,
            on_click=partial(self._exportar, "pdf"),
        )

        self.vista = ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            spacing=15,
            controls=[
                ft.Text("Reportes de préstamos", size=22, weight=ft.FontWeight.BOLD),
                ft.Text(
                    "Elige los filtros y exporta el historial. El administrador exporta todos "
                    "los préstamos; el lector, solo los suyos."
                ),
                ft.Row(wrap=True, run_spacing=10, controls=[self.filtro_estado, self.filtro_categoria]),
                ft.Row(
                    wrap=True,
                    run_spacing=10,
                    controls=[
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
                        ft.OutlinedButton(content="Limpiar fechas", on_click=self._limpiar_fechas),
                    ],
                ),
                ft.Row(
                    wrap=True,
                    run_spacing=10,
                    controls=[self.boton_excel, self.boton_pdf, self.cargando],
                ),
            ],
        )

    async def cargar(self) -> None:
        """Llena el Dropdown de categorías con las de la API."""
        try:
            categorias = await self.categorias.listar()
        except SesionExpirada:
            return
        except ApiError:
            return  # Sin categorías el filtro queda solo con «Todas».
        self.filtro_categoria.options = [ft.DropdownOption(key="todas", text="Todas")] + [
            ft.DropdownOption(key=str(i), text=n) for i, n in categorias
        ]
        self.vista.update()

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

    async def _limpiar_fechas(self, e) -> None:
        self.campo_desde.value = ""
        self.campo_hasta.value = ""
        self.campo_hasta.error = None
        self.vista.update()

    def _ocupado(self, ocupado: bool) -> None:
        self.cargando.visible = ocupado
        self.boton_excel.disabled = ocupado
        self.boton_pdf.disabled = ocupado
        self.vista.update()

    async def _exportar(self, formato: str, e) -> None:
        desde = self.campo_desde.value or ""
        hasta = self.campo_hasta.value or ""
        self.campo_hasta.error = None
        if desde and hasta and hasta < desde:
            self.campo_hasta.error = "Debe ser igual o posterior a la fecha inicial."
            self.vista.update()
            return

        estado = self.filtro_estado.value
        estado = "" if estado in (None, "todos") else estado
        categoria = self.filtro_categoria.value
        categoria_id = int(categoria) if categoria and categoria != "todas" else None

        self._ocupado(True)
        try:
            url = await self.servicio.enlace(formato, desde, hasta, estado, categoria_id)
        except SesionExpirada:
            self._ocupado(False)
            return
        except ApiError as ex:
            self._ocupado(False)
            aviso(self.page, texto_error(ex), COLOR_ERROR)
            return

        self._ocupado(False)
        await self.lanzador.launch_url(url)
        aviso(self.page, f"Se abrió la descarga del reporte en {NOMBRES_FORMATO[formato]}.", COLOR_EXITO)