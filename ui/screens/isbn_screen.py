"""Pantalla de información de la API pública: consulta de un libro por ISBN."""
import flet as ft

import validators
from services.api_client import ApiError, SesionExpirada
from ui.components import AvisoError, texto_error


def _lista(valor) -> str:
    """Convierte una lista de textos u objetos {"name": ...} en un solo texto."""
    if not valor:
        return ""
    if isinstance(valor, dict):
        return valor.get("name", "")
    if isinstance(valor, (list, tuple)):
        nombres = [v.get("name", "") if isinstance(v, dict) else str(v) for v in valor]
        return ", ".join(n for n in nombres if n)
    return str(valor)


def _portada(valor) -> str:
    """Devuelve la dirección de la portada si la API la envía."""
    if isinstance(valor, dict):
        return valor.get("medium") or valor.get("large") or valor.get("small") or ""
    return valor if isinstance(valor, str) else ""


class IsbnScreen:
    def __init__(self, servicio):
        self.servicio = servicio

        self.isbn = ft.TextField(
            label="ISBN (10 o 13 dígitos)",
            hint_text="9780140328721",
            width=300,
            on_submit=self._consultar,
        )
        self.boton = ft.Button(content="Consultar", icon=ft.Icons.SEARCH, on_click=self._consultar)
        self.resultado = ft.Column()

        self.vista = ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            spacing=15,
            controls=[
                ft.Text("Información de la API pública", size=22, weight=ft.FontWeight.BOLD),
                ft.Text("Consulta los datos de un libro por su ISBN en Open Library, a través de la API de LibreApp."),
                ft.Row(wrap=True, controls=[self.isbn, self.boton]),
                self.resultado,
            ],
        )

    async def _reintentar(self, e) -> None:
        await self._consultar(e)

    async def _consultar(self, e) -> None:
        self.isbn.error = validators.validar_isbn(self.isbn.value)
        if self.isbn.error:
            self.vista.update()
            return

        self.boton.disabled = True
        self.resultado.controls = [
            ft.Row(controls=[ft.ProgressRing()], alignment=ft.MainAxisAlignment.CENTER)
        ]
        self.vista.update()

        try:
            datos = await self.servicio.consultar(self.isbn.value.strip())
        except SesionExpirada:
            return
        except ApiError as ex:
            self.resultado.controls = [
                AvisoError(mensaje=texto_error(ex), al_reintentar=self._reintentar)
            ]
            self.boton.disabled = False
            self.vista.update()
            return

        self.boton.disabled = False
        self.resultado.controls = [self._tarjeta(datos)]
        self.vista.update()

    def _fila(self, etiqueta: str, valor) -> ft.Control | None:
        if valor in (None, "", []):
            return None
        return ft.Text(f"{etiqueta}: {valor}")

    def _tarjeta(self, datos: dict) -> ft.Control:
        titulo = datos.get("title")
        if not titulo:
            return ft.Text("La API no devolvió información para ese ISBN.")

        filas = [
            ft.Text(titulo, size=20, weight=ft.FontWeight.BOLD),
            self._fila("Autores", _lista(datos.get("authors") or datos.get("author"))),
            self._fila("Editorial", _lista(datos.get("publishers") or datos.get("publisher"))),
            self._fila("Páginas", datos.get("number_of_pages") or datos.get("pages")),
            self._fila("Fecha de publicación", datos.get("publish_date")),
        ]
        texto = ft.Column(spacing=5, controls=[f for f in filas if f is not None])

        contenido = [texto]
        portada = _portada(datos.get("cover"))
        if portada:
            contenido.insert(0, ft.Image(src=portada, width=110, fit=ft.BoxFit.CONTAIN))

        return ft.Card(
            content=ft.Container(
                padding=15,
                content=ft.Row(wrap=True, vertical_alignment=ft.CrossAxisAlignment.START, controls=contenido),
            )
        )