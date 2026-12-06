"""Servicio de categorías: usa el cliente HTTP central."""
from models import Categoria
from services.api_client import ApiClient


class CategoriasService:
    def __init__(self, cliente: ApiClient):
        self.cliente = cliente

    async def listar_completo(self) -> list[Categoria]:
        respuesta = await self.cliente.solicitar("GET", "/categories", params={"per_page": 50})
        return [Categoria.desde_api(d) for d in respuesta["data"]]

    async def listar(self) -> list[tuple[int, str]]:
        """Devuelve [(id, nombre)] para llenar un Dropdown."""
        return [(c.id, c.nombre) for c in await self.listar_completo()]

    async def crear(self, datos: dict) -> None:
        await self.cliente.solicitar("POST", "/categories", datos=datos)

    async def actualizar(self, categoria_id: int, datos: dict) -> None:
        await self.cliente.solicitar("PUT", f"/categories/{categoria_id}", datos=datos)

    async def eliminar(self, categoria_id: int) -> None:
        await self.cliente.solicitar("DELETE", f"/categories/{categoria_id}")