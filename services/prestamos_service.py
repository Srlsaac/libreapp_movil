"""Servicio de préstamos: usa el cliente HTTP central."""
from models import Prestamo
from services.api_client import ApiClient


class PrestamosService:
    def __init__(self, cliente: ApiClient):
        self.cliente = cliente

    async def ultimos(self, cantidad: int = 5) -> list[Prestamo]:
        respuesta = await self.cliente.solicitar("GET", "/loans", params={"per_page": cantidad})
        return [Prestamo.desde_api(d) for d in respuesta["data"]]

    async def listar(
        self,
        pagina: int = 1,
        estado: str = "",
        vencidos: bool = False,
        desde: str = "",
        hasta: str = "",
    ):
        """Devuelve (lista de préstamos, datos de paginación) aplicando los filtros de la API."""
        params = {"page": pagina, "per_page": 10}
        if estado:
            params["status"] = estado
        if vencidos:
            params["overdue"] = 1
        if desde:
            params["from"] = desde
        if hasta:
            params["to"] = hasta
        respuesta = await self.cliente.solicitar("GET", "/loans", params=params)
        prestamos = [Prestamo.desde_api(d) for d in respuesta["data"]]
        return prestamos, respuesta.get("meta", {})

    async def solicitar(self, libro_id: int) -> None:
        await self.cliente.solicitar("POST", "/loans", datos={"book_id": libro_id})

    async def aprobar(self, prestamo_id: int) -> None:
        await self.cliente.solicitar("PATCH", f"/loans/{prestamo_id}/approve")

    async def rechazar(self, prestamo_id: int) -> None:
        await self.cliente.solicitar("PATCH", f"/loans/{prestamo_id}/reject")

    async def devolver(self, prestamo_id: int) -> None:
        await self.cliente.solicitar("PATCH", f"/loans/{prestamo_id}/return")

    async def cancelar(self, prestamo_id: int) -> None:
        await self.cliente.solicitar("DELETE", f"/loans/{prestamo_id}")