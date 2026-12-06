"""Servicio de autores: usa el cliente HTTP central."""
from services.api_client import ApiClient


class AutoresService:
    def __init__(self, cliente: ApiClient):
        self.cliente = cliente

    async def listar(self) -> list[tuple[int, str]]:
        """Devuelve [(id, nombre)] para llenar un Dropdown."""
        respuesta = await self.cliente.solicitar("GET", "/authors", params={"per_page": 50})
        return [(d["id"], d["name"]) for d in respuesta["data"]]