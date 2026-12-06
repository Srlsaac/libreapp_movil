"""Pantalla principal (dashboard): alerta, indicadores, gráficos y últimos préstamos."""
import flet as ft
import flet_charts as fch

from services.api_client import ApiError, SesionExpirada
from ui.components import COLOR_ALERTA, COLOR_ERROR, COLOR_EXITO, AvisoError, texto_error

COLOR_SOLICITADOS = ft.Colors.BLUE
COLOR_DEVUELTOS = ft.Colors.GREEN


class DashboardScreen:
    def __init__(self, resumen, prestamos, usuario, al_ver_vencidos):
        self.resumen = resumen
        self.prestamos = prestamos
        self.usuario = usuario
        self.al_ver_vencidos = al_ver_vencidos  # función async(e)

        self.contenido = ft.Column(spacing=20)
        self.vista = ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            spacing=15,
            controls=[
                ft.Text(f"Hola, {usuario.nombre}", size=24, weight=ft.FontWeight.BOLD),
                self.contenido,
            ],
        )

    async def cargar(self) -> None:
        self.contenido.controls = [
            ft.Row(controls=[ft.ProgressRing()], alignment=ft.MainAxisAlignment.CENTER)
        ]
        self.vista.update()

        try:
            datos = await self.resumen.obtener()
            ultimos = await self.prestamos.ultimos(5)
        except SesionExpirada:
            return
        except ApiError as ex:
            self.contenido.controls = [
                AvisoError(mensaje=texto_error(ex), al_reintentar=self._reintentar)
            ]
            self.vista.update()
            return

        meses = datos.get("loans_by_month", [])
        alcance = "todo el sistema" if datos.get("scope") == "global" else "tus préstamos"
        controles = []

        vencidos = datos.get("loans", {}).get("overdue", 0)
        if vencidos:
            controles.append(self._alerta(vencidos, datos.get("scope") == "global"))

        controles += [
            ft.Text(f"Indicadores de {alcance}", color=ft.Colors.GREY),
            self._tarjetas(datos),
            ft.Text("Solicitados y devueltos por mes", weight=ft.FontWeight.BOLD),
            self._leyenda(),
            self._barras(meses),
            ft.Text("Tendencia de solicitudes", weight=ft.FontWeight.BOLD),
            self._linea(meses),
            ft.Text("Últimos préstamos", weight=ft.FontWeight.BOLD),
            self._tabla(ultimos),
        ]
        self.contenido.controls = controles
        self.vista.update()

    async def _reintentar(self, e) -> None:
        await self.cargar()

    def _alerta(self, vencidos: int, global_: bool) -> ft.Control:
        """Aviso visual de la regla de negocio: hay préstamos vencidos."""
        if global_:
            texto = f"Hay {vencidos} préstamo(s) vencido(s) sin devolver."
        else:
            texto = f"Tienes {vencidos} préstamo(s) vencido(s). Devuélvelos lo antes posible."
        return ft.Container(
            bgcolor=COLOR_ERROR,
            border_radius=8,
            padding=12,
            content=ft.Row(
                wrap=True,
                controls=[
                    ft.Icon(ft.Icons.WARNING_AMBER, color=ft.Colors.WHITE),
                    ft.Text(texto, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD),
                    ft.Button(content="Ver vencidos", on_click=self.al_ver_vencidos),
                ],
            ),
        )

    def _tarjeta(self, titulo: str, valor: str, icono, color) -> ft.Control:
        return ft.Card(
            content=ft.Container(
                width=170,
                padding=15,
                content=ft.Column(
                    spacing=5,
                    controls=[
                        ft.Icon(icono, color=color),
                        ft.Text(valor, size=26, weight=ft.FontWeight.BOLD, color=color),
                        ft.Text(titulo, size=12),
                    ],
                ),
            )
        )

    def _tarjetas(self, datos: dict) -> ft.Control:
        libros = datos.get("books", {})
        prestamos = datos.get("loans", {})
        vencidos = prestamos.get("overdue", 0)
        return ft.Row(
            wrap=True,
            spacing=10,
            run_spacing=10,
            controls=[
                self._tarjeta("Libros", str(libros.get("total", 0)), ft.Icons.MENU_BOOK, ft.Colors.BLUE),
                self._tarjeta(
                    "Copias disponibles",
                    f"{libros.get('copies_available', 0)} / {libros.get('copies_total', 0)}",
                    ft.Icons.INVENTORY_2,
                    ft.Colors.TEAL,
                ),
                self._tarjeta("Pendientes", str(prestamos.get("pending", 0)), ft.Icons.HOURGLASS_TOP, COLOR_ALERTA),
                self._tarjeta("Activos", str(prestamos.get("active", 0)), ft.Icons.AUTO_STORIES, COLOR_EXITO),
                self._tarjeta(
                    "Vencidos",
                    str(vencidos),
                    ft.Icons.WARNING_AMBER,
                    COLOR_ERROR if vencidos else ft.Colors.GREY,
                ),
                self._tarjeta("Devueltos", str(prestamos.get("returned", 0)), ft.Icons.CHECK_CIRCLE, ft.Colors.BLUE),
            ],
        )

    def _leyenda(self) -> ft.Control:
        return ft.Row(
            spacing=20,
            controls=[
                ft.Row(spacing=5, controls=[ft.Icon(ft.Icons.CIRCLE, color=COLOR_SOLICITADOS, size=12), ft.Text("Solicitados")]),
                ft.Row(spacing=5, controls=[ft.Icon(ft.Icons.CIRCLE, color=COLOR_DEVUELTOS, size=12), ft.Text("Devueltos")]),
            ],
        )

    def _etiquetas_meses(self, meses: list) -> list:
        """Etiqueta del eje X: mes/año (por ejemplo 07/26)."""
        return [
            fch.ChartAxisLabel(
                value=i,
                label=ft.Text(f"{m['month'][5:7]}/{m['month'][2:4]}", size=11),
            )
            for i, m in enumerate(meses)
        ]

    def _barras(self, meses: list) -> ft.Control:
        if not meses:
            return ft.Text("Sin datos para graficar.")
        maximo = max(max(m["requested"], m["returned"]) for m in meses) + 1
        grupos = [
            fch.BarChartGroup(
                x=i,
                rods=[
                    fch.BarChartRod(from_y=0, to_y=m["requested"], width=14, color=COLOR_SOLICITADOS),
                    fch.BarChartRod(from_y=0, to_y=m["returned"], width=14, color=COLOR_DEVUELTOS),
                ],
            )
            for i, m in enumerate(meses)
        ]
        return ft.Container(
            height=280,
            content=fch.BarChart(
                groups=grupos,
                max_y=maximo,
                bottom_axis=fch.ChartAxis(labels=self._etiquetas_meses(meses), label_size=30),
                left_axis=fch.ChartAxis(label_size=30),
            ),
        )

    def _linea(self, meses: list) -> ft.Control:
        if not meses:
            return ft.Text("Sin datos para graficar.")
        maximo = max(m["requested"] for m in meses) + 1
        puntos = [fch.LineChartDataPoint(i, m["requested"]) for i, m in enumerate(meses)]
        return ft.Container(
            height=260,
            content=fch.LineChart(
                data_series=[
                    fch.LineChartData(
                        points=puntos,
                        stroke_width=3,
                        color=COLOR_SOLICITADOS,
                        curved=True,
                    )
                ],
                min_x=0,
                max_x=len(meses) - 1,
                min_y=0,
                max_y=maximo,
                bottom_axis=fch.ChartAxis(labels=self._etiquetas_meses(meses), label_size=30),
                left_axis=fch.ChartAxis(label_size=30),
            ),
        )

    def _tabla(self, prestamos: list) -> ft.Control:
        if not prestamos:
            return ft.Text("Aún no hay préstamos.")
        columnas = [
            ft.DataColumn(label=ft.Text("Libro")),
            ft.DataColumn(label=ft.Text("Usuario")),
            ft.DataColumn(label=ft.Text("Estado")),
            ft.DataColumn(label=ft.Text("Solicitado")),
            ft.DataColumn(label=ft.Text("Vence")),
        ]
        filas = [
            ft.DataRow(
                cells=[
                    ft.DataCell(ft.Text(p.libro)),
                    ft.DataCell(ft.Text(p.usuario)),
                    ft.DataCell(ft.Text(p.estado_texto, color=p.estado_color)),
                    ft.DataCell(ft.Text(p.fecha_solicitud or "—")),
                    ft.DataCell(ft.Text(p.vence or "—")),
                ]
            )
            for p in prestamos
        ]
        return ft.Row(controls=[ft.DataTable(columns=columnas, rows=filas)], scroll=ft.ScrollMode.AUTO)