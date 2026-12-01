"""Validaciones de datos de personas propietarias."""
import re


def validar_persona(datos: dict) -> tuple[bool, str | None]:
    for campo in ("nombres", "apellidos"):
        valor = (datos.get(campo) or "").strip()
        if not valor or len(valor) > 100:
            return False, "Nombres y apellidos son obligatorios y admiten hasta 100 caracteres."
        datos[campo] = valor
    tipo = (datos.get("tipo_documento") or "").strip() or None
    numero = (datos.get("numero_documento") or "").strip() or None
    if bool(tipo) != bool(numero):
        return False, "Tipo y número de documento deben informarse juntos."
    datos["tipo_documento"], datos["numero_documento"] = tipo, numero
    for campo, limite in (("tipo_documento",20),("numero_documento",20),("telefono_principal",20),
                          ("telefono_secundario",20),("correo",100)):
        valor = (datos.get(campo) or "").strip() or None
        if valor and len(valor) > limite:
            return False, f"El campo {campo.replace('_',' ')} admite hasta {limite} caracteres."
        datos[campo] = valor
    if datos.get("correo") and not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", datos["correo"]):
        return False, "Ingresa un correo electrónico válido."
    return True, None
