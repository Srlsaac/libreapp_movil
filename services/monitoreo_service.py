"""Servicio de monitoreo: provoca el error de prueba que la API registra en Sentry."""
from services.api_client import ApiClient


class MonitoreoService:
    def __init__(self, cliente: ApiClient):
        self.cliente = cliente

    async def generar_error(self) -> None:
        """GET /sentry-test (solo administrador): la API responde 500 y lo registra."""
        await self.cliente.solicitar("GET", "/sentry-test")