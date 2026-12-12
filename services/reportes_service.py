"""Servicio de reportes: pide a la API un enlace de descarga firmado."""
from services.api_client import ApiClient


class ReportesService:
    def __init__(self, cliente: ApiClient):
        self.cliente = cliente

    async def enlace(
        self,
        formato: str,
        desde: str = "",
        hasta: str = "",
        estado: str = "",
        categoria_id: int | None = None,
    ) -> str:
        """Devuelve la URL temporal (5 minutos) desde la que se descarga el reporte."""
        params = {"format": formato}
        if desde:
            params["from"] = desde
        if hasta:
            params["to"] = hasta
        if estado:
            params["status"] = estado
        if categoria_id:
            params["category_id"] = categoria_id
        respuesta = await self.cliente.solicitar("GET", "/reports/loans/link", params=params)
        return respuesta["data"]["url"]