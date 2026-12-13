"""Punto de entrada de la aplicación LibreApp (móvil)."""
import asyncio

import flet as ft

import validators
from services.api_client import ApiClient, ApiError
from services.auth_service import AuthService
from services.autores_service import AutoresService
from services.categorias_service import CategoriasService
from services.isbn_service import IsbnService
from services.libros_service import LibrosService
from services.monitoreo_service import MonitoreoService
from services.prestamos_service import PrestamosService
from services.reportes_service import ReportesService
from services.resumen_service import ResumenService
from ui.components import COLOR_ERROR, aviso, ejecutar, texto_error
from ui.screens.categoria_form_screen import CategoriaFormScreen
from ui.screens.categorias_screen import CategoriasScreen
from ui.screens.dashboard_screen import DashboardScreen
from ui.screens.isbn_screen import IsbnScreen
from ui.screens.libro_form_screen import LibroFormScreen
from ui.screens.libros_screen import LibrosScreen
from ui.screens.login_screen import LoginScreen
from ui.screens.monitoreo_screen import MonitoreoScreen
from ui.screens.prestamos_screen import PrestamosScreen
from ui.screens.reportes_screen import ReportesScreen

# Paleta de LibreApp (la misma de la web).
VERDE = "#2f5d50"
VERDE_OSCURO = "#1b3a32"
DORADO = "#c9a24b"
TINTA = "#1f2a2e"

MENSAJE_SESION_VENCIDA = "Tu sesión venció. Inicia sesión de nuevo."


def crear_tema() -> ft.Theme:
    """Tema con la paleta de LibreApp; se usa en claro y en oscuro."""
    return ft.Theme(
        color_scheme_seed=VERDE,
        data_table_theme=ft.DataTableTheme(
            heading_row_color=ft.Colors.with_opacity(0.12, VERDE),
            heading_text_style=ft.TextStyle(weight=ft.FontWeight.BOLD),
        ),
    )


class LibreApp:
    def __init__(self, page: ft.Page):
        self.page = page
        self.cliente = ApiClient()
        self.cliente.al_expirar_sesion = self.sesion_expirada
        self.cliente.al_cambiar_estado = self.estado_cambio
        self.auth = AuthService(self.cliente)
        self.libros = LibrosService(self.cliente)
        self.autores = AutoresService(self.cliente)
        self.categorias = CategoriasService(self.cliente)
        self.resumen = ResumenService(self.cliente)
        self.prestamos = PrestamosService(self.cliente)
        self.isbn = IsbnService(self.cliente)
        self.reportes = ReportesService(self.cliente)
        self.monitoreo = MonitoreoService(self.cliente)
        self.menu: list = []  # (título, ícono, función async que muestra la pantalla)
        self.indice_actual = 0
        self.en_formulario = False
        self._reautenticando = False
        self._vigia: asyncio.Task | None = None
        self.boton_tema = ft.IconButton(icon_color=DORADO, on_click=self.cambiar_tema)
        self._icono_tema()

        # Indicador de estado de la conexión (barra superior).
        self.estado_icono = ft.Icon(ft.Icons.CLOUD_DONE, color=ft.Colors.GREEN_400, size=20)
        self.estado_titulo = ft.Text("En línea", size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
        self.estado_detalle = ft.Text(
            "", size=10, color=ft.Colors.with_opacity(0.7, ft.Colors.WHITE)
        )
        self.indicador = ft.Container(
            tooltip="Toca para sincronizar",
            padding=6,
            on_click=self.sincronizar,
            content=ft.Row(
                spacing=6,
                controls=[
                    self.estado_icono,
                    ft.Column(spacing=0, controls=[self.estado_titulo, self.estado_detalle]),
                ],
            ),
        )

    # ---------- Estado de la conexión y sincronización ----------

    def _pintar_estado(self) -> None:
        c = self.cliente
        if c.en_linea:
            self.estado_icono.icon = ft.Icons.CLOUD_DONE
            self.estado_icono.color = ft.Colors.GREEN_400
            self.estado_titulo.value = "En línea"
            self.estado_detalle.value = (
                f"Sincronizado {c.ultima_sync:%H:%M}" if c.ultima_sync else ""
            )
        else:
            self.estado_icono.icon = ft.Icons.CLOUD_OFF
            self.estado_icono.color = ft.Colors.ORANGE_400
            self.estado_titulo.value = "Sin conexión"
            self.estado_detalle.value = (
                f"Datos del {c.ultima_sync:%d/%m %H:%M}" if c.ultima_sync else "Sin datos guardados"
            )
        try:
            self.indicador.update()
        except Exception:
            pass  # El indicador aún no está en pantalla (por ejemplo, en el login).

    def estado_cambio(self) -> None:
        """El cliente avisa cuando cambia el estado: se repinta y, sin conexión, se vigila."""
        self._pintar_estado()
        if not self.cliente.en_linea and (self._vigia is None or self._vigia.done()):
            self._vigia = asyncio.create_task(self.vigilar_conexion())

    async def vigilar_conexion(self) -> None:
        """Sin conexión: revisa cada 10 s y, al volver, actualiza la copia local y la pantalla."""
        while not self.cliente.en_linea:
            await asyncio.sleep(10)
            if await self.cliente.hay_conexion():
                self.cliente.marcar_en_linea()
                await self.refrescar()

    async def refrescar(self) -> None:
        """Vuelve a cargar la pantalla actual (no en formularios, para no perder lo escrito)."""
        if self.en_formulario or not self.menu or self.auth.usuario is None:
            return
        await self.ir_a(self.indice_actual)

    async def sincronizar(self, e) -> None:
        if not self.cliente.en_linea and not await self.cliente.hay_conexion():
            self._pintar_estado()
            return
        self.cliente.marcar_en_linea()
        await self.refrescar()

    # ---------- Tema claro / oscuro ----------

    def _icono_tema(self) -> None:
        """El ícono indica el tema al que se cambiará al pulsarlo."""
        claro = self.page.theme_mode == ft.ThemeMode.LIGHT
        self.boton_tema.icon = ft.Icons.DARK_MODE if claro else ft.Icons.LIGHT_MODE
        self.boton_tema.tooltip = "Tema oscuro" if claro else "Tema claro"

    async def cambiar_tema(self, e) -> None:
        claro = self.page.theme_mode == ft.ThemeMode.LIGHT
        self.page.theme_mode = ft.ThemeMode.DARK if claro else ft.ThemeMode.LIGHT
        self._icono_tema()
        self.page.update()

    # ---------- Pantallas ----------

    def mostrar(self, vista: ft.Control, relleno: int = 20) -> None:
        """Reemplaza el contenido de la página por la pantalla indicada."""
        self.en_formulario = False
        self.page.controls.clear()
        self.page.controls.append(
            ft.SafeArea(expand=True, content=ft.Container(expand=True, padding=relleno, content=vista))
        )
        self.page.update()

    def mostrar_login(self, mensaje: str | None = None) -> None:
        self.page.appbar = None
        self.page.drawer = None
        self.mostrar(LoginScreen(self.auth, self.sesion_iniciada, mensaje).vista, relleno=0)

    async def mostrar_inicio_sesion(self, usuario) -> None:
        """Arma la barra superior y el menú lateral según el rol y abre el Inicio."""
        # «Vencidos» debe quedar siempre como última opción (lo usa ver_vencidos).
        self.menu = [
            ("Inicio", ft.Icons.HOME, self.ir_inicio),
            ("Libros", ft.Icons.MENU_BOOK, self.ir_libros),
            ("Categorías", ft.Icons.CATEGORY, self.ir_categorias),
            (
                "Préstamos" if usuario.es_admin else "Mis préstamos",
                ft.Icons.SWAP_HORIZ,
                self.ir_prestamos,
            ),
            ("API pública", ft.Icons.PUBLIC, self.ir_isbn),
            ("Reportes", ft.Icons.DOWNLOAD, self.ir_reportes),
        ]
        if usuario.es_admin:
            self.menu.append(("Monitoreo", ft.Icons.MONITOR_HEART, self.ir_monitoreo))
        self.menu.append(("Vencidos", ft.Icons.WARNING_AMBER, self.ir_vencidos))

        destinos = [ft.NavigationDrawerDestination(label=t, icon=i) for t, i, _ in self.menu]
        destinos.append(ft.NavigationDrawerDestination(label="Cerrar sesión", icon=ft.Icons.LOGOUT))

        cabecera = ft.Container(
            bgcolor=VERDE_OSCURO,
            padding=24,
            content=ft.Column(
                spacing=6,
                controls=[
                    ft.Icon(ft.Icons.ACCOUNT_CIRCLE, size=48, color=DORADO),
                    ft.Text(usuario.nombre, size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                    ft.Text(f"Rol: {usuario.rol}", color=DORADO),
                ],
            ),
        )

        self.page.drawer = ft.NavigationDrawer(
            selected_index=0,
            on_change=self.cambiar_opcion,
            controls=[cabecera, ft.Container(height=8), *destinos],
        )
        self.page.appbar = ft.AppBar(
            bgcolor=TINTA,
            color=ft.Colors.WHITE,
            leading=ft.IconButton(icon=ft.Icons.MENU, icon_color=DORADO, on_click=self.abrir_menu),
            title=ft.Text("Inicio", weight=ft.FontWeight.BOLD),
            actions=[self.indicador, self.boton_tema],
        )
        await self.ir_a(0)

    async def abrir_menu(self, e) -> None:
        await ejecutar(self.page.show_drawer())

    async def cambiar_opcion(self, e) -> None:
        indice = e.control.selected_index
        await ejecutar(self.page.close_drawer())
        if indice == len(self.menu):
            await self.cerrar_sesion()
            return
        await self.ir_a(indice)

    async def ir_a(self, indice: int) -> None:
        self.indice_actual = indice
        titulo, _, abrir = self.menu[indice]
        self.page.appbar.title = ft.Text(titulo, weight=ft.FontWeight.BOLD)
        self.page.drawer.selected_index = indice
        await abrir()

    async def ver_vencidos(self, e=None) -> None:
        """Atajo desde el aviso del Inicio hacia la pantalla de vencidos."""
        await self.ir_a(len(self.menu) - 1)

    async def ir_inicio(self) -> None:
        pantalla = DashboardScreen(self.resumen, self.prestamos, self.auth.usuario, self.ver_vencidos)
        self.mostrar(pantalla.vista)
        await pantalla.cargar()

    async def ir_libros(self) -> None:
        pantalla = LibrosScreen(
            self.page,
            self.libros,
            self.categorias,
            self.prestamos,
            self.auth.usuario,
            self.ir_libro_formulario,
        )
        self.mostrar(pantalla.vista)
        await pantalla.cargar()

    async def ir_libro_formulario(self, libro_id: int | None = None) -> None:
        pantalla = LibroFormScreen(
            self.page, self.libros, self.autores, self.categorias, libro_id, self.ir_libros
        )
        self.mostrar(pantalla.vista)
        self.en_formulario = True
        await pantalla.cargar()

    async def ir_categorias(self) -> None:
        pantalla = CategoriasScreen(
            self.page, self.categorias, self.auth.usuario, self.ir_categoria_formulario
        )
        self.mostrar(pantalla.vista)
        await pantalla.cargar()

    async def ir_categoria_formulario(self, categoria=None) -> None:
        pantalla = CategoriaFormScreen(self.page, self.categorias, categoria, self.ir_categorias)
        self.mostrar(pantalla.vista)
        self.en_formulario = True

    async def ir_prestamos(self) -> None:
        pantalla = PrestamosScreen(self.page, self.prestamos, self.auth.usuario)
        self.mostrar(pantalla.vista)
        await pantalla.cargar()

    async def ir_isbn(self) -> None:
        self.mostrar(IsbnScreen(self.isbn).vista)

    async def ir_reportes(self) -> None:
        pantalla = ReportesScreen(self.page, self.reportes, self.categorias)
        self.mostrar(pantalla.vista)
        await pantalla.cargar()

    async def ir_monitoreo(self) -> None:
        self.mostrar(MonitoreoScreen(self.monitoreo).vista)

    async def ir_vencidos(self) -> None:
        pantalla = PrestamosScreen(self.page, self.prestamos, self.auth.usuario, solo_vencidos=True)
        self.mostrar(pantalla.vista)
        await pantalla.cargar()

    # ---------- Sesión ----------

    async def iniciar(self) -> None:
        """Al abrir la app: si hay una sesión guardada y válida, entra directo."""
        try:
            usuario = await self.auth.restaurar_sesion()
        except ApiError as ex:
            self.mostrar_login(ex.mensaje)
            return

        if usuario:
            await self.mostrar_inicio_sesion(usuario)
        else:
            self.mostrar_login(MENSAJE_SESION_VENCIDA if self.auth.sesion_vencida else None)

    async def sesion_iniciada(self, usuario) -> None:
        await self.mostrar_inicio_sesion(usuario)

    async def cerrar_sesion(self, e=None) -> None:
        await self.auth.cerrar_sesion()
        self.mostrar_login()

    async def sesion_expirada(self) -> None:
        """La API respondió 401: avisa sobre la pantalla actual y pide iniciar sesión de nuevo.

        No se reemplaza la pantalla: así no se pierde lo que el usuario estaba viendo o escribiendo.
        """
        usuario = self.auth.usuario
        if usuario is None:
            self.mostrar_login(MENSAJE_SESION_VENCIDA)
            return
        if self._reautenticando:
            return
        self._reautenticando = True

        mensaje = ft.Text("", color=COLOR_ERROR)
        contrasena = ft.TextField(
            label="Contraseña",
            password=True,
            can_reveal_password=True,
            autofocus=True,
        )

        async def entrar(e):
            error = validators.validar_obligatorio(contrasena.value, "La contraseña es obligatoria.")
            if error:
                mensaje.value = error
                mensaje.update()
                return
            try:
                await self.auth.iniciar_sesion(usuario.correo, contrasena.value)
            except ApiError as ex:
                mensaje.value = texto_error(ex)
                mensaje.update()
                return
            self.page.pop_dialog()
            self._reautenticando = False
            aviso(self.page, "Sesión renovada.")
            await self.refrescar()

        async def salir(e):
            self.page.pop_dialog()
            self._reautenticando = False
            await self.cerrar_sesion()

        contrasena.on_submit = entrar

        self.page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=ft.Text("Tu sesión venció"),
                content=ft.Column(
                    tight=True,
                    width=320,
                    controls=[
                        ft.Text(f"Inicia sesión de nuevo para continuar como {usuario.correo}."),
                        contrasena,
                        mensaje,
                    ],
                ),
                actions=[
                    ft.TextButton(content="Salir", on_click=salir),
                    ft.Button(content="Iniciar sesión", icon=ft.Icons.LOGIN, on_click=entrar),
                ],
            )
        )


async def main(page: ft.Page):
    page.title = "LibreApp"
    page.padding = 0
    # Dos temas visuales intercambiables, con la paleta de LibreApp.
    page.theme = crear_tema()
    page.dark_theme = crear_tema()
    page.theme_mode = ft.ThemeMode.LIGHT

    app = LibreApp(page)
    await app.iniciar()


if __name__ == "__main__":
    ft.run(main)