"""Servicio de libros: usa el cliente HTTP central."""
from models import Libro
from services.api_client import ApiClient


class LibrosService:
    def __init__(self, cliente: ApiClient):
        self.cliente = cliente

    async def listar(self, pagina: int = 1, busqueda: str = "", categoria_id: int | None = None):
        """Devuelve (lista de libros, datos de paginación)."""
        params = {"page": pagina}
        if busqueda:
            params["search"] = busqueda
        if categoria_id:
            params["category_id"] = categoria_id
        respuesta = await self.cliente.solicitar("GET", "/books", params=params)
        libros = [Libro.desde_api(d) for d in respuesta["data"]]
        return libros, respuesta.get("meta", {})

    async def obtener(self, libro_id: int) -> Libro:
        respuesta = await self.cliente.solicitar("GET", f"/books/{libro_id}")
        return Libro.desde_api(respuesta["data"])

    async def crear(self, datos: dict) -> None:
        await self.cliente.solicitar("POST", "/books", datos=datos)

    async def actualizar(self, libro_id: int, datos: dict) -> None:
        await self.cliente.solicitar("PUT", f"/books/{libro_id}", datos=datos)

    async def eliminar(self, libro_id: int) -> None:
        await self.cliente.solicitar("DELETE", f"/books/{libro_id}")