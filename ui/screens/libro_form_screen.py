"""Pantalla de formulario para crear o editar un libro."""
import flet as ft

import validators
from services.api_client import ApiError, ErrorValidacion, SesionExpirada
from ui.components import COLOR_ERROR, COLOR_EXITO, AvisoError, aviso, texto_error


class LibroFormScreen:
    def __init__(self, page, libros, autores, categorias, libro_id, al_volver):
        self.page = page
        self.libros = libros
        self.autores = autores
        self.categorias = categorias
        self.libro_id = libro_id  # None = crear
        self.al_volver = al_volver  # función async sin argumentos

        self.titulo = ft.TextField(label="Título")
        self.autor = ft.Dropdown(label="Autor", options=[])
        self.categoria = ft.Dropdown(label="Categoría", options=[])
        self.isbn = ft.TextField(label="ISBN (opcional)")
        self.anio = ft.TextField(label="Año (opcional)")
        self.copias = ft.TextField(label="Copias totales", value="1")
        self.descripcion = ft.TextField(label="Descripción (opcional)", multiline=True, min_lines=2, max_lines=4)
        self.activo = ft.Switch(label="Activo (visible en el catálogo)", value=True)

        self.campos = {
            "title": self.titulo,
            "author_id": self.autor,
            "category_id": self.categoria,
            "isbn": self.isbn,
            "year": self.anio,
            "copies_total": self.copias,
            "description": self.descripcion,
        }

        self.contenido = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO)
        self.vista = ft.Column(
            expand=True,
            spacing=15,
            controls=[
                ft.Text("Editar libro" if libro_id else "Nuevo libro", size=22, weight=ft.FontWeight.BOLD),
                self.contenido,
            ],
        )

    async def cargar(self) -> None:
        """Carga las opciones de los Dropdown (y el libro, si se edita) desde la API."""
        self.contenido.controls = [
            ft.Row(controls=[ft.ProgressRing()], alignment=ft.MainAxisAlignment.CENTER)
        ]
        self.vista.update()

        try:
            autores = await self.autores.listar()
            categorias = await self.categorias.listar()
            libro = await self.libros.obtener(self.libro_id) if self.libro_id else None
        except SesionExpirada:
            return
        except ApiError as ex:
            self.contenido.controls = [
                AvisoError(mensaje=texto_error(ex), al_reintentar=self._reintentar)
            ]
            self.vista.update()
            return

        self.autor.options = [ft.DropdownOption(key=str(i), text=n) for i, n in autores]
        self.categoria.options = [ft.DropdownOption(key=str(i), text=n) for i, n in categorias]

        if libro:
            self.titulo.value = libro.titulo
            self.autor.value = str(libro.autor_id) if libro.autor_id else None
            self.categoria.value = str(libro.categoria_id) if libro.categoria_id else None
            self.isbn.value = libro.isbn
            self.anio.value = str(libro.anio) if libro.anio else ""
            self.copias.value = str(libro.copias_total)
            self.descripcion.value = libro.descripcion
            self.activo.value = libro.activo

        self.contenido.controls = [
            ft.Column(
                width=500,
                spacing=15,
                controls=[
                    self.titulo,
                    self.autor,
                    self.categoria,
                    self.isbn,
                    self.anio,
                    self.copias,
                    self.descripcion,
                    self.activo,
                    ft.Row(
                        controls=[
                            ft.Button(content="Guardar", icon=ft.Icons.SAVE, on_click=self._guardar),
                            ft.OutlinedButton(content="Cancelar", on_click=self._cancelar),
                        ]
                    ),
                ],
            )
        ]
        self.vista.update()

    async def _reintentar(self, e) -> None:
        await self.cargar()

    async def _cancelar(self, e) -> None:
        await self.al_volver()

    def _limpiar_errores(self) -> None:
        for campo in self.campos.values():
            campo.error = None

    def _validar(self) -> dict | None:
        """Valida los campos. Devuelve los datos listos para la API o None si hay errores."""
        self._limpiar_errores()
        self.titulo.error = validators.validar_texto(self.titulo.value, "El título", 2, 255)
        self.autor.error = validators.validar_seleccion(self.autor.value, "Selecciona un autor.")
        self.categoria.error = validators.validar_seleccion(self.categoria.value, "Selecciona una categoría.")
        self.isbn.error = validators.validar_texto(self.isbn.value, "El ISBN", 0, 20, obligatorio=False)
        self.anio.error = validators.validar_entero(self.anio.value, "El año", 1000, 2100, obligatorio=False)
        self.copias.error = validators.validar_entero(self.copias.value, "Las copias", 1, 100000000)
        self.descripcion.error = validators.validar_texto(
            self.descripcion.value, "La descripción", 0, 1000, obligatorio=False
        )

        if any(campo.error for campo in self.campos.values()):
            self.vista.update()
            return None

        return {
            "title": self.titulo.value.strip(),
            "author_id": int(self.autor.value),
            "category_id": int(self.categoria.value),
            "isbn": (self.isbn.value or "").strip() or None,
            "year": int(self.anio.value) if (self.anio.value or "").strip() else None,
            "copies_total": int(self.copias.value),
            "description": (self.descripcion.value or "").strip() or None,
            "active": bool(self.activo.value),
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

        accion = "Guardar los cambios" if self.libro_id else "Crear el libro"
        self.page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=ft.Text("Confirmar"),
                content=ft.Text(f"¿{accion} «{datos['title']}»?"),
                actions=[
                    ft.TextButton(content="Cancelar", on_click=cancelar),
                    ft.TextButton(content="Confirmar", on_click=confirmar),
                ],
            )
        )

    async def _enviar(self, datos: dict) -> None:
        try:
            if self.libro_id:
                await self.libros.actualizar(self.libro_id, datos)
            else:
                await self.libros.crear(datos)
        except SesionExpirada:
            return
        except ErrorValidacion as ex:
            self._mostrar_errores_api(ex)
            return
        except ApiError as ex:
            aviso(self.page, texto_error(ex), COLOR_ERROR)
            return

        aviso(self.page, "Libro guardado correctamente.", COLOR_EXITO)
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