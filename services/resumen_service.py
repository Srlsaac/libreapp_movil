"""Servicio del resumen (dashboard): usa el cliente HTTP central."""
from services.api_client import ApiClient


class ResumenService:
    def __init__(self, cliente: ApiClient):
        self.cliente = cliente

    async def obtener(self) -> dict:
        respuesta = await self.cliente.solicitar("GET", "/summary")
        return respuesta["data"]