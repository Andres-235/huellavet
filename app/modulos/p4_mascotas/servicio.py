"""Casos de uso de mascotas y acceso autorizado al historial clínico."""
from psycopg.errors import UniqueViolation

from app.modulos.p4_mascotas import repositorio, validaciones


def listar_ids_propietarios() -> list[int]:
    return repositorio.listar_ids_propietarios()


def listar_mascotas(termino: str, pagina: int, id_persona_propietario: int | None = None, por_pagina: int = 10):
    return repositorio.listar_mascotas(termino, pagina, por_pagina, id_persona_propietario)


def obtener_mascota(id_mascota: int):
    return repositorio.obtener_mascota(id_mascota)


def mascotas_activas_para_cita(id_persona_propietario: int | None = None):
    return repositorio.mascotas_activas_para_cita(id_persona_propietario)


def validar_propietario(id_persona: int | None) -> bool:
    if id_persona is None:
        return True
    from app.modulos.p3_propietarios.servicio import persona_existe
    return persona_existe(id_persona)


def _validar_datos(datos: dict) -> tuple[bool, str]:
    valido, error = validaciones.validar_mascota(datos)
    if not valido:
        return False, error or "Datos de mascota no válidos."
    if not validar_propietario(datos.get("id_persona_propietario")):
        return False, "La persona propietaria seleccionada no existe."
    return True, ""


def crear_mascota(datos: dict) -> tuple[bool, str]:
    valido, error = _validar_datos(datos)
    if not valido:
        return False, error
    try:
        repositorio.crear_mascota(datos)
    except UniqueViolation:
        return False, "El microchip ya está asociado a otra mascota."
    return True, "Mascota registrada correctamente."


def actualizar_mascota(id_mascota: int, datos: dict) -> tuple[bool, str]:
    valido, error = _validar_datos(datos)
    if not valido:
        return False, error
    try:
        actualizado = repositorio.actualizar_mascota(id_mascota, datos)
    except UniqueViolation:
        return False, "El microchip ya está asociado a otra mascota."
    if not actualizado:
        return False, "La mascota no existe o ya no está activa."
    return True, "Datos de la mascota actualizados correctamente."


def dar_baja(id_mascota: int, estado: str, fecha: str, motivo: str) -> tuple[bool, str]:
    valido, error, fecha_muerte = validaciones.validar_baja(estado, fecha, motivo)
    if not valido:
        return False, error or "Datos de baja no válidos."
    from app.modulos.p5_citas.servicio import tiene_citas_activas_mascota
    if tiene_citas_activas_mascota(id_mascota):
        return False, "No se puede dar de baja: la mascota tiene citas Programadas o En espera."
    if not repositorio.dar_baja(id_mascota, estado, fecha_muerte,
                                motivo.strip() if estado == "fallecido" else None):
        return False, "La mascota no existe o ya fue dada de baja."
    return True, "La mascota fue dada de baja correctamente."


def historial_autorizado(id_mascota: int, rol: str, id_persona: int | None):
    mascota = repositorio.obtener_mascota(id_mascota)
    if not mascota:
        return None, None
    if rol == "Propietario" and mascota["id_persona_propietario"] != id_persona:
        return None, None
    from app.modulos.p6_atencion_veterinaria.servicio import historial_mascota
    return mascota, historial_mascota(id_mascota)
