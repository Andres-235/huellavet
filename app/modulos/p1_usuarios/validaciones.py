"""Validaciones de entrada para autenticación y cambio de contraseña."""
import re


def validar_credenciales(username: str, password: str) -> tuple[bool, str | None]:
    if not (username or "").strip() or len(username.strip()) > 30 or not password or len(password) > 256:
        return False, "Ingresa un usuario y una contraseña válidos."
    return True, None


def validar_cambio_contrasena(actual: str, nueva: str, confirmacion: str) -> tuple[bool, str | None]:
    if not actual or not nueva or not confirmacion:
        return False, "Completa todos los campos."
    if nueva != confirmacion:
        return False, "La nueva contraseña y su confirmación no coinciden."
    if len(nueva) < 8 or len(nueva) > 256:
        return False, "La nueva contraseña debe tener entre 8 y 256 caracteres."
    if not all((re.search(r"[a-z]", nueva), re.search(r"[A-Z]", nueva), re.search(r"\d", nueva), re.search(r"[^A-Za-z0-9]", nueva))):
        return False, "Usa al menos una mayúscula, una minúscula, un número y un símbolo."
    if actual == nueva:
        return False, "La nueva contraseña debe ser diferente a la actual."
    return True, None


def validar_persona(persona: dict) -> tuple[bool, str | None]:
    for campo in ("nombres", "apellidos"):
        valor = (persona.get(campo) or "").strip()
        if not valor or len(valor) > 100:
            return False, "Nombres y apellidos son obligatorios y admiten hasta 100 caracteres."
        persona[campo] = valor
    tipo = (persona.get("tipo_documento") or "").strip() or None
    numero = (persona.get("numero_documento") or "").strip() or None
    if bool(tipo) != bool(numero):
        return False, "Tipo y número de documento deben informarse juntos."
    limites = {"tipo_documento": 20, "numero_documento": 20, "telefono_principal": 20,
               "telefono_secundario": 20, "correo": 100}
    for campo, limite in limites.items():
        valor = (persona.get(campo) or "").strip() or None
        if valor and len(valor) > limite:
            return False, f"El campo {campo.replace('_', ' ')} supera {limite} caracteres."
        persona[campo] = valor
    if persona.get("correo") and not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", persona["correo"]):
        return False, "Ingresa un correo electrónico válido."
    return True, None


def validar_cuenta(username: str, password: str) -> tuple[bool, str | None]:
    if not username or len(username.strip()) > 30 or not re.fullmatch(r"[A-Za-z0-9_.-]+", username.strip()):
        return False, "El usuario es obligatorio y solo admite letras, números, punto, guion y guion bajo (máximo 30)."
    if len(password or "") < 8 or len(password) > 256:
        return False, "La contraseña inicial debe tener entre 8 y 256 caracteres."
    return True, None


def validar_estado(estado: str) -> bool:
    return estado in {"activo", "inactivo"}


def validar_id_rol(id_rol, roles_disponibles: list[dict], roles_permitidos: set[str]):
    """Valida que el ID del formulario exista y corresponda a un rol autorizado."""
    try:
        id_rol = int(id_rol)
    except (TypeError, ValueError):
        return False, None, None
    rol = next((item for item in roles_disponibles if item.get("id_rol") == id_rol), None)
    if rol is None or rol.get("nombre") not in roles_permitidos:
        return False, None, None
    return True, id_rol, rol["nombre"]
