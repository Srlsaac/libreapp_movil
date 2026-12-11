"""Copia local (SQLite) de los datos que la aplicación descarga de la API."""
import json
import os
import sqlite3
from datetime import datetime


def _ruta_bd() -> str:
    """Carpeta de datos de la app (móvil) o una carpeta del usuario (escritorio)."""
    carpeta = os.getenv("FLET_APP_STORAGE_DATA") or os.path.join(os.path.expanduser("~"), ".libreapp")
    os.makedirs(carpeta, exist_ok=True)
    return os.path.join(carpeta, "libreapp.db")


class CacheLocal:
    def __init__(self):
        self._bd = sqlite3.connect(_ruta_bd())
        self._bd.execute(
            "CREATE TABLE IF NOT EXISTS respuestas ("
            "clave TEXT PRIMARY KEY, contenido TEXT NOT NULL, guardado TEXT NOT NULL)"
        )
        self._bd.commit()

    def guardar(self, clave: str, contenido) -> datetime:
        ahora = datetime.now().replace(microsecond=0)
        self._bd.execute(
            "INSERT OR REPLACE INTO respuestas (clave, contenido, guardado) VALUES (?, ?, ?)",
            (clave, json.dumps(contenido), ahora.isoformat()),
        )
        self._bd.commit()
        return ahora

    def obtener(self, clave: str):
        """Devuelve (contenido, fecha de guardado) o None si no hay copia."""
        fila = self._bd.execute(
            "SELECT contenido, guardado FROM respuestas WHERE clave = ?", (clave,)
        ).fetchone()
        if not fila:
            return None
        return json.loads(fila[0]), datetime.fromisoformat(fila[1])

    def limpiar(self) -> None:
        """Borra todos los datos locales (se usa al cerrar sesión)."""
        self._bd.execute("DELETE FROM respuestas")
        self._bd.commit()