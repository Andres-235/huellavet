"""Casos de uso de perfiles veterinarios, especialidades y contratos."""
from psycopg.errors import UniqueViolation

from app.modulos.p2_profesionales import repositorio, validaciones


def listar(termino: str = "", pagina: int = 1, por_pagina: int = 10):
    return repositorio.listar_profesionales(termino, pagina, por_pagina)


def opciones_formulario():
    return repositorio.listar_candidatos(), repositorio.listar_especialidades()


def nombre_profesional(id_profesional: int) -> str | None:
    return repositorio.nombre_profesional(id_profesional)


def profesionales_vigentes():
    repositorio.sincronizar_vencimientos()
    return repositorio.profesionales_vigentes()


def profesional_vigente(id_profesional: int) -> bool:
    return any(p["id_profesional"] == id_profesional for p in profesionales_vigentes())


def profesional_id_por_persona(id_persona: int) -> int | None:
    repositorio.sincronizar_vencimientos()
    return repositorio.profesional_id_por_persona(id_persona)


def nombre_profesional(id_profesional: int) -> str | None:
    return repositorio.nombre_profesional(id_profesional)


def registrar_perfil(id_persona: int, colegiatura: str, observaciones: str, usuario_registro: int,
                     ids_especialidad: list[str], contrato: dict) -> tuple[bool, str]:
    valido, error = validaciones.validar_perfil(colegiatura, ids_especialidad)
    if not valido:
        return False, error or "Datos profesionales no válidos."
    valido, error = validaciones.validar_contrato(contrato)
    if not valido:
        return False, error or "Datos del contrato no válidos."
    if len(observaciones or "") > 500:
        return False, "Las observaciones admiten hasta 500 caracteres."
    try:
        repositorio.crear_perfil_con_contrato(int(id_persona), (colegiatura or "").strip(),
            (observaciones or "").strip(), usuario_registro,
            [int(i) for i in ids_especialidad], contrato)
    except UniqueViolation:
        return False, "La matrícula, el contrato o el perfil ya están registrados."
    except ValueError as exc:
        return False, str(exc)
    return True, "Perfil profesional, especialidades y contrato registrados."


def registrar_contrato(id_profesional: int, contrato: dict) -> tuple[bool, str]:
    valido, error = validaciones.validar_contrato(contrato)
    if not valido:
        return False, error or "Datos del contrato no válidos."
    try:
        repositorio.agregar_contrato(id_profesional, contrato)
    except UniqueViolation:
        return False, "El código de contrato ya está registrado."
    except ValueError as exc:
        return False, str(exc)
    return True, "Contrato registrado y vigencia profesional activada."
