"""Casos de uso CU_04, CU_05 y CU_06 para sesión y credenciales."""
from werkzeug.security import check_password_hash, generate_password_hash

from app.modulos.p1_usuarios import repositorio, validaciones


def autenticar(username: str, password: str) -> tuple[dict | None, str | None]:
    valido, error = validaciones.validar_credenciales(username, password)
    if not valido:
        return None, error
    usuario = repositorio.buscar_por_username(username.strip())
    if usuario is None:
        return None, "No fue posible iniciar sesión. Verifica tus datos e inténtalo de nuevo."

    # También se ejecuta al consultar el acceso de un profesional cuya cuenta
    # ya esté inactiva, para mantener sincronizado el estado de sus contratos.
    repositorio.aplicar_vencimientos_profesional(usuario["id_usuario"])
    usuario = repositorio.buscar_por_username(username.strip())
    if usuario is None or usuario["estado"] != "activo" or not check_password_hash(usuario["password_hash"], password):
        return None, "No fue posible iniciar sesión. Verifica tus datos e inténtalo de nuevo."
    repositorio.registrar_acceso(usuario["id_usuario"])
    return usuario, None


def cambiar_contrasena(id_usuario: int, actual: str, nueva: str, confirmacion: str) -> tuple[bool, str]:
    valido, error = validaciones.validar_cambio_contrasena(actual, nueva, confirmacion)
    if not valido:
        return False, error or "No fue posible cambiar la contraseña."
    hash_actual = repositorio.obtener_hash(id_usuario)
    if not hash_actual or not check_password_hash(hash_actual, actual):
        return False, "La contraseña actual no es correcta."
    actualizado = repositorio.actualizar_contrasena(id_usuario, generate_password_hash(nueva))
    if not actualizado:
        return False, "No fue posible cambiar la contraseña. Vuelve a iniciar sesión."
    return True, "La contraseña se actualizó correctamente."


ROLES_INTERNOS = {"Administrador", "Recepcionista", "Profesional Veterinario"}
ROL_PROPIETARIO = "Propietario"
ROLES_SISTEMA = ROLES_INTERNOS | {ROL_PROPIETARIO}


def listar_usuarios(termino: str, pagina: int, por_pagina: int = 10):
    return repositorio.listar_usuarios(termino, pagina, por_pagina)


def roles_disponibles():
    return repositorio.listar_roles()


def roles_para_creacion(rol_actor: str) -> list[dict]:
    """Devuelve roles del catálogo que el actor está autorizado a asignar."""
    permitidos = ROLES_SISTEMA if rol_actor == "Administrador" else {ROL_PROPIETARIO}
    return [rol for rol in repositorio.listar_roles() if rol["nombre"] in permitidos]


def crear_cuenta(persona: dict, username: str, password: str, id_rol,
                 actor_id: int, rol_actor: str) -> tuple[bool, str]:
    # El rol se consulta de nuevo en BD; la sesión puede haber quedado obsoleta
    # tras un cambio de permisos realizado por otro administrador.
    rol_actor = repositorio.obtener_rol_usuario(actor_id) or ""
    valido, error = validaciones.validar_persona(persona)
    if not valido:
        return False, error or "Datos personales no válidos."
    valido, error = validaciones.validar_cuenta(username, password)
    if not valido:
        return False, error or "Datos de cuenta no válidos."
    if rol_actor == "Administrador":
        roles_permitidos = ROLES_SISTEMA
    elif rol_actor == "Recepcionista":
        roles_permitidos = {ROL_PROPIETARIO}
    else:
        return False, "No tienes permisos para crear cuentas."
    valido, id_rol, rol = validaciones.validar_id_rol(
        id_rol, repositorio.listar_roles(), roles_permitidos
    )
    if not valido:
        return False, "El rol solicitado no es válido o no está permitido."
    try:
        repositorio.crear_persona_y_usuario(persona, username.strip(), generate_password_hash(password), id_rol, actor_id)
    except Exception as exc:
        # No se exponen detalles internos ni valores de los campos enviados.
        from psycopg.errors import UniqueViolation
        if isinstance(exc, UniqueViolation):
            return False, "El nombre de usuario o documento ya está registrado."
        raise
    return True, "Persona y cuenta creadas correctamente."


def actualizar_cuenta(id_usuario: int, id_rol: int, estado: str, actor_id: int) -> tuple[bool, str]:
    if not validaciones.validar_estado(estado):
        return False, "Estado no permitido."
    actor_rol = repositorio.obtener_rol_usuario(actor_id)
    if actor_rol != "Administrador":
        return False, "Solo un administrador puede cambiar roles o estados."
    rol_destino = next((r["nombre"] for r in repositorio.listar_roles() if r["id_rol"] == id_rol), None)
    if rol_destino not in ROLES_INTERNOS | {ROL_PROPIETARIO}:
        return False, "Rol no permitido."
    if id_usuario == actor_id and (estado != "activo" or rol_destino != "Administrador"):
        return False, "No puedes desactivar ni cambiar tu propio rol de administrador."
    if not repositorio.actualizar_usuario(id_usuario, id_rol, estado):
        return False, "La cuenta indicada no existe."
    return True, "Cuenta actualizada correctamente."


def persona_id_de_usuario(id_usuario: int) -> int | None:
    return repositorio.persona_id_de_usuario(id_usuario)


def persona_id_de_usuario(id_usuario: int) -> int | None:
    return repositorio.persona_id_de_usuario(id_usuario)
def obtener_resumen_inicio(rol, id_persona=None):
    """Prepara los datos del panel y normaliza valores vacíos."""
    from . import repositorio

    resumen, citas = repositorio.obtener_resumen_inicio(rol, id_persona)
    return resumen or {}, citas or []

