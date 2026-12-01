"""Casos de uso de inicio, evolución, cierre y consulta de atenciones."""
from app.modulos.p6_atencion_veterinaria import repositorio, validaciones


def _profesional_de_usuario(id_usuario: int) -> int | None:
    from app.modulos.p1_usuarios.servicio import persona_id_de_usuario
    from app.modulos.p2_profesionales.servicio import profesional_id_por_persona, profesional_vigente
    persona_id = persona_id_de_usuario(id_usuario)
    id_profesional = profesional_id_por_persona(persona_id) if persona_id else None
    return id_profesional if id_profesional and profesional_vigente(id_profesional) else None


def bandeja_en_espera(id_usuario: int, pagina: int = 1, por_pagina: int = 10):
    id_profesional = _profesional_de_usuario(id_usuario)
    if not id_profesional:
        return None, [], 0
    from app.modulos.p5_citas.servicio import citas_en_espera_profesional
    citas, total = citas_en_espera_profesional(id_profesional, pagina, por_pagina)
    return id_profesional, citas, total


def cita_en_espera_autorizada(id_usuario: int, id_cita: int):
    id_profesional = _profesional_de_usuario(id_usuario)
    if not id_profesional:
        return None
    from app.modulos.p5_citas.servicio import obtener_cita
    cita = obtener_cita(id_cita)
    if not cita or cita["estado"] != "En espera" or cita["id_profesional"] != id_profesional:
        return None
    return cita


def mascotas_para_atencion(id_usuario: int):
    if not _profesional_de_usuario(id_usuario):
        return []
    from app.modulos.p4_mascotas.servicio import mascotas_activas_para_cita
    return mascotas_activas_para_cita()


def iniciar_desde_cita(id_usuario: int, id_cita: int, datos: dict) -> tuple[bool, str, int | None]:
    id_profesional = _profesional_de_usuario(id_usuario)
    if not id_profesional:
        return False, "La cuenta no tiene un perfil veterinario vigente.", None
    from app.modulos.p5_citas.servicio import iniciar_atencion_cita, obtener_cita, revertir_inicio_atencion
    cita = obtener_cita(id_cita)
    if not cita or cita["estado"] != "En espera" or cita["id_profesional"] != id_profesional:
        return False, "La cita no está En espera o no pertenece a tu agenda.", None
    datos = dict(datos)
    datos["id_mascota"] = str(cita["id_mascota"])
    datos["nombre_mascota_no_registrada"] = ""
    datos["especie_no_registrada"] = ""
    valido, error = validaciones.validar_inicio(datos)
    if not valido:
        return False, error or "Datos iniciales no válidos.", None
    if not iniciar_atencion_cita(id_cita, id_profesional):
        return False, "La cita ya fue tomada o cambió de estado.", None
    try:
        id_atencion = repositorio.crear_atencion(datos, id_profesional, id_cita)
    except Exception:
        revertir_inicio_atencion(id_cita, id_profesional)
        return False, "No fue posible iniciar la atención. La cita volvió a En espera.", None
    return True, "Atención iniciada.", id_atencion


def iniciar_directa(id_usuario: int, datos: dict) -> tuple[bool, str, int | None]:
    id_profesional = _profesional_de_usuario(id_usuario)
    if not id_profesional:
        return False, "La cuenta no tiene un perfil veterinario vigente.", None
    datos = dict(datos)
    valido, error = validaciones.validar_inicio(datos)
    if not valido:
        return False, error or "Datos iniciales no válidos.", None
    if datos.get("id_mascota"):
        from app.modulos.p4_mascotas.servicio import obtener_mascota
        mascota = obtener_mascota(datos["id_mascota"])
        if not mascota or mascota["estado"] != "activo":
            return False, "La mascota no existe o no está activa.", None
    try:
        id_atencion = repositorio.crear_atencion(datos, id_profesional)
    except Exception:
        return False, "No fue posible iniciar la atención.", None
    return True, "Atención iniciada.", id_atencion


def obtener_atencion(id_atencion: int):
    atencion = repositorio.obtener_atencion(id_atencion)
    if not atencion:
        return None
    from app.modulos.p2_profesionales.servicio import nombre_profesional
    atencion["profesional"] = nombre_profesional(atencion["id_profesional"]) or "Profesional"
    if atencion["id_mascota"]:
        from app.modulos.p4_mascotas.servicio import obtener_mascota
        mascota = obtener_mascota(atencion["id_mascota"])
        atencion["nombre_mascota"] = mascota["nombre"] if mascota else "Mascota"
        atencion["especie_mascota"] = mascota["especie"] if mascota else ""
    else:
        atencion["nombre_mascota"] = atencion["nombre_mascota_no_registrada"]
        atencion["especie_mascota"] = atencion["especie_no_registrada"]
    return atencion


def guardar_evolucion(id_usuario: int, id_atencion: int, datos: dict) -> tuple[bool, str]:
    id_profesional = _profesional_de_usuario(id_usuario)
    if not id_profesional:
        return False, "La cuenta no tiene un perfil veterinario vigente."
    valido, error = validaciones.validar_datos_clinicos(datos)
    if not valido:
        return False, error or "Los datos clínicos no son válidos."
    if not repositorio.guardar_datos_clinicos(id_atencion, id_profesional, datos):
        return False, "La atención no existe, no te pertenece o ya fue finalizada."
    return True, "Datos clínicos guardados."


def finalizar_atencion(id_usuario: int, id_atencion: int, datos: dict) -> tuple[bool, str]:
    id_profesional = _profesional_de_usuario(id_usuario)
    if not id_profesional:
        return False, "La cuenta no tiene un perfil veterinario vigente."
    valido, error = validaciones.validar_datos_clinicos(datos)
    if not valido:
        return False, error or "Los datos clínicos no son válidos."
    atencion = repositorio.obtener_atencion(id_atencion)
    if not atencion or atencion["id_profesional"] != id_profesional or atencion["estado"] != "en_curso":
        return False, "La atención no existe, no te pertenece o ya fue finalizada."
    if not repositorio.guardar_datos_clinicos(id_atencion, id_profesional, datos):
        return False, "No se pudieron guardar los datos clínicos."
    if not repositorio.finalizar_atencion(id_atencion, id_profesional):
        return False, "No se pudo finalizar la atención."
    if atencion["id_cita"]:
        from app.modulos.p5_citas.servicio import finalizar_cita_vinculada
        if not finalizar_cita_vinculada(atencion["id_cita"]):
            repositorio.reabrir_atencion(id_atencion, id_profesional)
            return False, "La cita vinculada no estaba En atención; la atención quedó abierta para revisar el estado."
    return True, "Atención finalizada. La información quedó en solo lectura."


def detalle_autorizado(id_atencion: int, rol: str, id_usuario: int):
    atencion = obtener_atencion(id_atencion)
    if not atencion:
        return None
    if rol == "Administrador":
        return atencion
    if rol == "Profesional Veterinario":
        if _profesional_de_usuario(id_usuario) == atencion["id_profesional"]:
            return atencion
        return None
    if rol == "Propietario" and atencion["id_mascota"] and atencion["estado"] == "finalizada":
        from app.modulos.p1_usuarios.servicio import persona_id_de_usuario
        from app.modulos.p4_mascotas.servicio import obtener_mascota
        persona_id = persona_id_de_usuario(id_usuario)
        mascota = obtener_mascota(atencion["id_mascota"])
        if persona_id and mascota and mascota["id_persona_propietario"] == persona_id:
            return atencion
    return None


def mis_atenciones(id_usuario: int, pagina: int = 1, por_pagina: int = 10):
    id_profesional = _profesional_de_usuario(id_usuario)
    if not id_profesional:
        return [], 0
    filas, total = repositorio.listar_atenciones_profesional(id_profesional, pagina, por_pagina)
    from app.modulos.p4_mascotas.servicio import obtener_mascota
    for fila in filas:
        if fila["id_mascota"]:
            mascota = obtener_mascota(fila["id_mascota"])
            fila["nombre_mascota"] = mascota["nombre"] if mascota else "Mascota"
            fila["especie"] = mascota["especie"] if mascota else ""
        else:
            fila["nombre_mascota"] = fila["nombre_mascota"]
    return filas, total


def historial_mascota(id_mascota: int) -> list[dict]:
    atenciones = repositorio.historial_mascota(id_mascota)
    from app.modulos.p2_profesionales.servicio import nombre_profesional
    nombres = {}
    for atencion in atenciones:
        id_profesional = atencion.pop("id_profesional")
        if id_profesional not in nombres:
            nombres[id_profesional] = nombre_profesional(id_profesional) or "Profesional"
        atencion["profesional"] = nombres[id_profesional]
    return atenciones
