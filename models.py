"""Modelos de datos de la aplicación."""
from dataclasses import dataclass
from datetime import date


@dataclass
class Usuario:
    id: int
    nombre: str
    correo: str
    rol: str

    @property
    def es_admin(self) -> bool:
        return self.rol == "admin"

    @classmethod
    def desde_api(cls, datos: dict) -> "Usuario":
        """Crea un Usuario con el JSON que devuelve la API (id, name, email, role)."""
        return cls(
            id=datos["id"],
            nombre=datos["name"],
            correo=datos["email"],
            rol=datos["role"],
        )


def _nombre(valor, campo: str = "name") -> str:
    """La API puede enviar la relación como objeto {"name": ...} o como texto."""
    if isinstance(valor, dict):
        return valor.get(campo, "")
    return valor or ""


def _id(datos: dict, relacion: str):
    """Obtiene el id de una relación: objeto {"id": ...} o campo <relacion>_id."""
    valor = datos.get(relacion)
    if isinstance(valor, dict) and "id" in valor:
        return valor["id"]
    return datos.get(f"{relacion}_id")


@dataclass
class Libro:
    id: int
    titulo: str
    autor: str
    categoria: str
    copias_total: int
    copias_disponibles: int
    activo: bool
    autor_id: int | None = None
    categoria_id: int | None = None
    isbn: str = ""
    anio: int | None = None
    descripcion: str = ""

    @classmethod
    def desde_api(cls, datos: dict) -> "Libro":
        """Crea un Libro con el JSON de la API."""
        return cls(
            id=datos["id"],
            titulo=datos.get("title", ""),
            autor=_nombre(datos.get("author")),
            categoria=_nombre(datos.get("category")),
            copias_total=datos.get("copies_total", 0),
            copias_disponibles=datos.get("copies_available", 0),
            activo=bool(datos.get("active", True)),
            autor_id=_id(datos, "author"),
            categoria_id=_id(datos, "category"),
            isbn=datos.get("isbn") or "",
            anio=datos.get("year"),
            descripcion=datos.get("description") or "",
        )


@dataclass
class Categoria:
    id: int
    nombre: str
    descripcion: str
    libros: int

    @classmethod
    def desde_api(cls, datos: dict) -> "Categoria":
        """Crea una Categoria con el JSON de la API (id, name, description, books_count)."""
        return cls(
            id=datos["id"],
            nombre=datos.get("name", ""),
            descripcion=datos.get("description") or "",
            libros=datos.get("books_count", 0) or 0,
        )


# Nombre en español y color de cada estado de un préstamo.
ESTADOS_PRESTAMO = {
    "pending": ("Pendiente", "orange"),
    "active": ("Activo", "green"),
    "returned": ("Devuelto", "blue"),
    "rejected": ("Rechazado", "grey"),
}


@dataclass
class Prestamo:
    id: int
    libro: str
    usuario: str
    estado: str
    fecha_solicitud: str
    vence: str

    @property
    def vencido(self) -> bool:
        """Activo y con la fecha de vencimiento ya pasada."""
        return self.estado == "active" and bool(self.vence) and self.vence < date.today().isoformat()

    @property
    def estado_texto(self) -> str:
        if self.vencido:
            return "Vencido"
        return ESTADOS_PRESTAMO.get(self.estado, (self.estado, "grey"))[0]

    @property
    def estado_color(self) -> str:
        if self.vencido:
            return "red"
        return ESTADOS_PRESTAMO.get(self.estado, (self.estado, "grey"))[1]

    @classmethod
    def desde_api(cls, datos: dict) -> "Prestamo":
        """Crea un Prestamo con el JSON de la API."""
        return cls(
            id=datos["id"],
            libro=_nombre(datos.get("book"), "title"),
            usuario=_nombre(datos.get("user")),
            estado=datos.get("status", ""),
            fecha_solicitud=(datos.get("created_at") or "")[:10],
            vence=(datos.get("due_date") or "")[:10],
        )