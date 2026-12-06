"""Servicio de la API pública (Open Library) a través del endpoint propio."""
from services.api_client import ApiClient


class IsbnService:
    def __init__(self, cliente: ApiClient):
        self.cliente = cliente

    async def consultar(self, isbn: str) -> dict:
        """Devuelve los datos del libro que entrega GET /isbn/{isbn}."""
        respuesta = await self.cliente.solicitar("GET", f"/isbn/{isbn.replace('-', '')}")
        if isinstance(respuesta, dict):
            return respuesta.get("data", respuesta)
        return {}