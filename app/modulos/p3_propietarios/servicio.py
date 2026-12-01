"""Casos de uso de consulta y actualización de personas propietarias."""
from psycopg.errors import UniqueViolation

from app.modulos.p3_propietarios import repositorio, validaciones


def listar_propietarios(termino: str = "", pagina: int = 1, por_pagina: int = 10):
    from app.modulos.p4_mascotas.servicio import listar_ids_propietarios
    personas = repositorio.personas_por_ids(listar_ids_propietarios())
    q = termino.strip().casefold()
    if q:
        personas = [p for p in personas if q in f"{p['nombres']} {p['apellidos']} {p.get('numero_documento') or ''}".casefold()]
    total = len(personas)
    start = (pagina - 1) * por_pagina
    return personas[start:start + por_pagina], total


def listar_personas_para_seleccion(termino: str = ""):
    return repositorio.personas_para_seleccion(termino)


def obtener_persona(id_persona: int):
    return repositorio.obtener_persona(id_persona)


def persona_existe(id_persona: int) -> bool:
    return repositorio.obtener_persona(id_persona) is not None


def editar_propietario(id_persona: int, datos: dict) -> tuple[bool, str]:
    from app.modulos.p4_mascotas.servicio import listar_ids_propietarios
    if id_persona not in listar_ids_propietarios():
        return False, "La persona no está asociada como propietaria."
    valido, error = validaciones.validar_persona(datos)
    if not valido:
        return False, error or "Datos personales no válidos."
    try:
        if not repositorio.actualizar_persona(id_persona, datos):
            return False, "La persona indicada no existe."
    except UniqueViolation:
        return False, "El tipo y número de documento ya están asociados a otra persona."
    return True, "Datos de la persona actualizados correctamente."
