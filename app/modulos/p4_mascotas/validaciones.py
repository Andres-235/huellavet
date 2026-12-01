"""Validaciones de datos clínico-administrativos de mascotas."""
from datetime import date


def validar_mascota(datos: dict) -> tuple[bool, str | None]:
    for campo, limite in (("nombre",50),("especie",30),("raza",50),("sexo",15),("color",50),
                          ("microchip",30),("situacion",40),("observaciones",500)):
        valor = (datos.get(campo) or "").strip()
        obligatorio = campo in {"nombre", "especie", "sexo", "situacion"}
        if obligatorio and not valor:
            return False, f"El campo {campo} es obligatorio."
        if len(valor) > limite:
            return False, f"El campo {campo} admite hasta {limite} caracteres."
        datos[campo] = valor or None
    if datos["sexo"] not in {"Macho", "Hembra", "No especificado"}:
        return False, "Selecciona un sexo válido."
    try:
        nacimiento = date.fromisoformat(datos["fecha_nacimiento"]) if datos.get("fecha_nacimiento") else None
    except ValueError:
        return False, "La fecha de nacimiento no es válida."
    if nacimiento and nacimiento > date.today():
        return False, "La fecha de nacimiento no puede ser futura."
    datos["fecha_nacimiento"] = nacimiento
    owner = (datos.get("id_persona_propietario") or "").strip()
    if owner:
        try:
            datos["id_persona_propietario"] = int(owner)
        except ValueError:
            return False, "El propietario seleccionado no es válido."
    else:
        datos["id_persona_propietario"] = None
    return True, None


def validar_baja(estado: str, fecha: str, motivo: str) -> tuple[bool, str | None, date | None]:
    if estado not in {"inactivo", "fallecido"}:
        return False, "Estado de baja no válido.", None
    if estado == "inactivo":
        return True, None, None
    if not fecha or not (motivo or "").strip():
        return False, "Para registrar fallecimiento debes indicar fecha y motivo.", None
    try:
        fecha_muerte = date.fromisoformat(fecha)
    except ValueError:
        return False, "La fecha de fallecimiento no es válida.", None
    if fecha_muerte > date.today():
        return False, "La fecha de fallecimiento no puede ser futura.", None
    if len(motivo.strip()) > 500:
        return False, "El motivo de fallecimiento admite hasta 500 caracteres.", None
    return True, None, fecha_muerte
"""Validaciones de datos clínico-administrativos de mascotas."""
from datetime import date


def validar_mascota(datos: dict) -> tuple[bool, str | None]:
    for campo, limite in (("nombre",50),("especie",30),("raza",50),("sexo",15),("color",50),
                          ("microchip",30),("situacion",40),("observaciones",500)):
        valor = (datos.get(campo) or "").strip()
        obligatorio = campo in {"nombre", "especie", "sexo", "situacion"}
        if obligatorio and not valor:
            return False, f"El campo {campo} es obligatorio."
        if len(valor) > limite:
            return False, f"El campo {campo} admite hasta {limite} caracteres."
        datos[campo] = valor or None
    if datos["sexo"] not in {"Macho", "Hembra", "No especificado"}:
        return False, "Selecciona un sexo válido."
    try:
        nacimiento = date.fromisoformat(datos["fecha_nacimiento"]) if datos.get("fecha_nacimiento") else None
    except ValueError:
        return False, "La fecha de nacimiento no es válida."
    if nacimiento and nacimiento > date.today():
        return False, "La fecha de nacimiento no puede ser futura."
    datos["fecha_nacimiento"] = nacimiento
    owner = (datos.get("id_persona_propietario") or "").strip()
    if owner:
        try:
            datos["id_persona_propietario"] = int(owner)
        except ValueError:
            return False, "El propietario seleccionado no es válido."
    else:
        datos["id_persona_propietario"] = None
    return True, None


def validar_baja(estado: str, fecha: str, motivo: str) -> tuple[bool, str | None, date | None]:
    if estado not in {"inactivo", "fallecido"}:
        return False, "Estado de baja no válido.", None
    if estado == "inactivo":
        return True, None, None
    if not fecha or not (motivo or "").strip():
        return False, "Para registrar fallecimiento debes indicar fecha y motivo.", None
    try:
        fecha_muerte = date.fromisoformat(fecha)
    except ValueError:
        return False, "La fecha de fallecimiento no es válida.", None
    if fecha_muerte > date.today():
        return False, "La fecha de fallecimiento no puede ser futura.", None
    if len(motivo.strip()) > 500:
        return False, "El motivo de fallecimiento admite hasta 500 caracteres.", None
    return True, None, fecha_muerte
