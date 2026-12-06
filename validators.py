"""Validaciones de datos de los formularios.

Cada función devuelve un mensaje de error (str) o None si el dato es válido.
La API valida de nuevo: estas reglas solo evitan peticiones inútiles.
"""
import re

_PATRON_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_PATRON_ENTERO = re.compile(r"^\d+$")
_CARACTERES_PROHIBIDOS = re.compile(r"[<>{}\[\]\\^`|~]")


def validar_obligatorio(valor: str | None, mensaje: str) -> str | None:
    """Devuelve el mensaje si el campo está vacío."""
    if not (valor or "").strip():
        return mensaje
    return None


def validar_correo(valor: str | None) -> str | None:
    error = validar_obligatorio(valor, "El correo es obligatorio.")
    if error:
        return error
    if not _PATRON_CORREO.match(valor.strip()):
        return "Escribe un correo válido."
    return None


def validar_texto(
    valor: str | None, nombre: str, minimo: int = 0, maximo: int = 255, obligatorio: bool = True
) -> str | None:
    """Valida longitud mínima y máxima y rechaza caracteres especiales no permitidos."""
    texto = (valor or "").strip()
    if not texto:
        return f"{nombre} es obligatorio." if obligatorio else None
    if len(texto) < minimo:
        return f"{nombre} debe tener al menos {minimo} caracteres."
    if len(texto) > maximo:
        return f"{nombre} no puede superar {maximo} caracteres."
    if _CARACTERES_PROHIBIDOS.search(texto):
        return f"{nombre} contiene caracteres no permitidos."
    return None


def validar_entero(
    valor: str | None,
    nombre: str,
    minimo: int | None = None,
    maximo: int | None = None,
    obligatorio: bool = True,
) -> str | None:
    """Valida que el valor sean solo dígitos y que esté dentro del rango."""
    texto = (valor or "").strip()
    if not texto:
        return f"{nombre} es obligatorio." if obligatorio else None
    if not _PATRON_ENTERO.match(texto):
        return f"{nombre} debe contener solo números."
    numero = int(texto)
    if minimo is not None and numero < minimo:
        return f"{nombre} debe ser mayor o igual a {minimo}."
    if maximo is not None and numero > maximo:
        return f"{nombre} debe ser menor o igual a {maximo}."
    return None


def validar_seleccion(valor, mensaje: str) -> str | None:
    """Devuelve el mensaje si no se eligió ninguna opción."""
    if valor in (None, ""):
        return mensaje
    return None


def validar_isbn(valor: str | None) -> str | None:
    """Acepta solo números y guiones; el ISBN debe tener 10 o 13 dígitos."""
    texto = (valor or "").strip()
    if not texto:
        return "El ISBN es obligatorio."
    if not re.fullmatch(r"[\d-]+", texto):
        return "El ISBN debe contener solo números."
    if len(texto.replace("-", "")) not in (10, 13):
        return "El ISBN debe tener 10 o 13 dígitos."
    return None