"""Pantalla de monitoreo: genera un error de prueba para comprobar Sentry y Better Stack."""
import flet as ft

from services.api_client import ApiError, ErrorServidor, SesionExpirada
from ui.components import COLOR_ALERTA, COLOR_ERROR, COLOR_EXITO, texto_error


class MonitoreoScreen:
    def __init__(self, servicio):
        self.servicio = servicio

        self.resultado = ft.Text("")
        self.cargando = ft.ProgressRing(visible=False, width=24, height=24)
        self.boton = ft.Button(
            content="Generar error de prueba",
            icon=ft.Icons.BUG_REPORT,
            on_click=self._generar,
        )

        self.vista = ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            spacing=15,
            controls=[
                ft.Text("Monitoreo", size=22, weight=ft.FontWeight.BOLD),
                ft.Text(
                    "Provoca un error en la API a propósito. La API lo registra en Sentry y en "
                    "Better Stack, identificando que la petición vino de la app móvil."
                ),
                ft.Row(controls=[self.boton, self.cargando]),
                self.resultado,
            ],
        )

    async def _generar(self, e) -> None:
        self.boton.disabled = True
        self.cargando.visible = True
        self.resultado.value = ""
        self.vista.update()

        try:
            await self.servicio.generar_error()
        except SesionExpirada:
            return
        except ErrorServidor:
            self.resultado.value = (
                "La API respondió con un error 500 a propósito. Revisa Sentry (etiqueta client) "
                "y Better Stack."
            )
            self.resultado.color = COLOR_ALERTA
        except ApiError as ex:
            self.resultado.value = texto_error(ex)
            self.resultado.color = COLOR_ERROR
        else:
            self.resultado.value = "La API no devolvió ningún error."
            self.resultado.color = COLOR_EXITO

        self.boton.disabled = False
        self.cargando.visible = False
        self.vista.update()