"""Casos de uso CU_25 a CU_33 para citas."""
from datetime import date

from app.modulos.p5_citas import repositorio, validaciones


def tiene_citas_activas_mascota(id_mascota: int) -> bool:
    return repositorio.tiene_citas_activas_mascota(id_mascota)


def _persona_id(id_usuario: int) -> int | None:
    from app.modulos.p1_usuarios.servicio import persona_id_de_usuario
    return persona_id_de_usuario(id_usuario)


def _enriquecer(citas: list[dict]) -> list[dict]:
    from app.modulos.p2_profesionales.servicio import nombre_profesional
    from app.modulos.p3_propietarios.servicio import obtener_persona
    from app.modulos.p4_mascotas.servicio import obtener_mascota
    for cita in citas:
        mascota = obtener_mascota(cita["id_mascota"])
        persona = obtener_persona(cita["id_persona_solicitante"])
        cita["mascota"] = mascota["nombre"] if mascota else "Mascota"
        cita["solicitante"] = f"{persona['nombres']} {persona['apellidos']}" if persona else "Persona"
        cita["profesional"] = nombre_profesional(cita["id_profesional"]) if cita["id_profesional"] else "Sin asignar"
        if cita["id_persona_acompanante"]:
            acomp = obtener_persona(cita["id_persona_acompanante"])
            cita["acompanante"] = f"{acomp['nombres']} {acomp['apellidos']}" if acomp else ""
    return citas


def listar_agenda(rol: str, id_usuario: int, filtros: dict, pagina: int, por_pagina: int = 10):
    estados = {"Pendiente de aprobación","Programada","En espera","En atención","Atendida","Cancelada","No asistió","Rechazada"}
    estado = filtros.get("estado") or None
    if estado not in estados:
        estado = None
    fechas = {}
    for campo in ("desde", "hasta"):
        valor = filtros.get(campo)
        try:
            fechas[campo] = date.fromisoformat(valor) if valor else None
        except ValueError:
            fechas[campo] = None
    if fechas["desde"] and fechas["hasta"] and fechas["desde"] > fechas["hasta"]:
        return [], 0
    params = {"estado": estado, "desde": fechas["desde"], "hasta": fechas["hasta"]}
    if rol == "Propietario":
        persona_id = _persona_id(id_usuario)
        if not persona_id:
            return [], 0
        params["id_persona_solicitante"] = persona_id
    elif rol == "Profesional Veterinario":
        from app.modulos.p2_profesionales.servicio import profesional_id_por_persona
        persona_id = _persona_id(id_usuario)
        profesional_id = profesional_id_por_persona(persona_id) if persona_id else None
        if not profesional_id:
            return [], 0
        params["id_profesional"] = profesional_id
    citas, total = repositorio.listar_citas(**params, pagina=pagina, por_pagina=por_pagina)
    return _enriquecer(citas), total


def obtener_cita(id_cita: int):
    return repositorio.buscar_cita(id_cita)


def opciones_formulario(rol: str, id_usuario: int):
    from app.modulos.p2_profesionales.servicio import profesionales_vigentes
    from app.modulos.p3_propietarios.servicio import listar_personas_para_seleccion
    from app.modulos.p4_mascotas.servicio import mascotas_activas_para_cita
    persona_id = _persona_id(id_usuario)
    owner_id = persona_id if rol == "Propietario" else None
    mascotas = mascotas_activas_para_cita(owner_id)
    personas = [] if rol == "Propietario" else listar_personas_para_seleccion()
    return mascotas, personas, profesionales_vigentes()


def _validar_mascota_para_persona(id_mascota: int, id_persona: int, propietario: bool) -> tuple[bool, str]:
    from app.modulos.p4_mascotas.servicio import obtener_mascota
    mascota = obtener_mascota(id_mascota)
    if not mascota or mascota["estado"] != "activo":
        return False, "La mascota no existe o no está activa."
    if propietario and mascota["id_persona_propietario"] != id_persona:
        return False, "Solo puedes solicitar citas para tus mascotas."
    return True, ""


def solicitar_cita(id_usuario: int, datos: dict) -> tuple[bool, str]:
    persona_id = _persona_id(id_usuario)
    if not persona_id:
        return False, "No se encontró la persona asociada a tu cuenta."
    valido, error = validaciones.validar_solicitud(datos)
    if not valido:
        return False, error or "Datos de cita no válidos."
    valido, error = _validar_mascota_para_persona(datos["id_mascota"], persona_id, True)
    if not valido:
        return False, error
    from app.modulos.p3_propietarios.servicio import persona_existe
    if datos.get("id_persona_acompanante") and not persona_existe(datos["id_persona_acompanante"]):
        return False, "La persona acompañante no existe."
    datos["id_persona_solicitante"] = persona_id
    try:
        repositorio.crear_solicitud(datos)
    except Exception:
        return False, "No fue posible guardar la solicitud de cita."
    return True, "Solicitud enviada. Está pendiente de aprobación por recepción."


def aprobar(id_cita: int, id_profesional: str, fecha: str, hora: str, duracion: str):
    valido, error, datos = validaciones.validar_programacion(id_profesional, fecha, hora, duracion)
    if not valido:
        return False, error or "Datos de programación no válidos."
    from app.modulos.p2_profesionales.servicio import profesional_vigente
    if not profesional_vigente(datos["id_profesional"]):
        return False, "El profesional seleccionado no tiene contrato vigente o está inactivo."
    cita = repositorio.buscar_cita(id_cita)
    if not cita:
        return False, "La solicitud no existe."
    valido, error = _validar_mascota_para_persona(cita["id_mascota"], cita["id_persona_solicitante"], False)
    if not valido:
        return False, "La solicitud no puede aprobarse porque su mascota ya no está activa."
    resultado, mensaje = repositorio.aprobar_cita(id_cita, datos["id_profesional"], datos["fecha_programada"],
                                                  datos["hora_programada"], datos["duracion_min"])
    return resultado, mensaje


def rechazar(id_cita: int, motivo: str):
    valido, error = validaciones.validar_rechazo(motivo)
    if not valido:
        return False, error
    if not repositorio.rechazar_cita(id_cita, motivo.strip()):
        return False, "La solicitud ya no está pendiente."
    return True, "Solicitud rechazada."


def modificar_programada(id_cita: int, datos: dict):
    valido, error = validaciones.validar_solicitud(datos)
    if not valido:
        return False, error or "Datos de cita no válidos."
    from app.modulos.p2_profesionales.servicio import profesional_vigente
    if not datos.get("id_profesional") or not profesional_vigente(datos["id_profesional"]):
        return False, "Selecciona un profesional vigente."
    cita = repositorio.buscar_cita(id_cita)
    if not cita:
        return False, "La cita no existe."
    valido, mensaje = _validar_mascota_para_persona(cita["id_mascota"], cita["id_persona_solicitante"], False)
    if not valido:
        return False, "La mascota asociada ya no está activa."
    resultado, mensaje = repositorio.modificar_programada(
        id_cita, datos["id_profesional"], datos["fecha_programada"], datos["hora_programada"],
        datos["duracion_min"], datos["tipo_cita"], datos["motivo_consulta"], datos.get("observaciones_cita"))
    return resultado, mensaje


def cancelar_propia(id_cita: int, id_usuario: int, motivo: str):
    valido, error = validaciones.validar_cancelacion(motivo)
    if not valido:
        return False, error
    persona_id = _persona_id(id_usuario)
    if not persona_id or not repositorio.cancelar_cita_propietario(id_cita, persona_id, motivo.strip()):
        return False, "La cita no es tuya o ya no se puede cancelar."
    return True, "Cita cancelada correctamente."


def registrar_llegada(id_cita: int):
    if not repositorio.registrar_llegada(id_cita):
        return False, "Solo una cita Programada puede pasar a En espera."
    return True, "Llegada registrada. La cita está En espera."


def registrar_inasistencia(id_cita: int):
    if not repositorio.registrar_inasistencia(id_cita):
        return False, "Solo una cita Programada puede marcarse como No asistió."
    return True, "La inasistencia quedó registrada."


def _crear_walk_in_legacy(id_usuario: int, datos: dict):
    try:
        datos["id_mascota"] = int(datos.get("id_mascota", ""))
        datos["id_persona_solicitante"] = int(datos.get("id_persona_solicitante", ""))
        datos["duracion_min"] = int(datos.get("duracion_min", 30))
        if datos.get("id_persona_acompanante"):
            datos["id_persona_acompanante"] = int(datos["id_persona_acompanante"])
        else:
            datos["id_persona_acompanante"] = None
        if datos.get("id_profesional"):
            datos["id_profesional"] = int(datos["id_profesional"])
        else:
            datos["id_profesional"] = None
    except (ValueError, TypeError):
        return False, "Selecciona mascota, solicitante y duración válidos."
    if not 5 <= datos["duracion_min"] <= 240:
        return False, "La duración debe estar entre 5 y 240 minutos."
    if datos.get("tipo_cita") not in validaciones.TIPOS_CITA:
        return False, "Selecciona un tipo de cita válido."
    if not (datos.get("motivo_consulta") or "").strip() or len(datos["motivo_consulta"]) > 1000:
        return False, "El motivo de consulta es obligatorio y admite hasta 1000 caracteres."
    if len(datos.get("observaciones_cita") or "") > 1000:
        return False, "Las observaciones admiten hasta 1000 caracteres."
    valido, mensaje = _validar_mascota_para_persona(datos["id_mascota"], datos["id_persona_solicitante"], False)
    if not valido:
        return False, mensaje
    from app.modulos.p2_profesionales.servicio import profesional_vigente
    from app.modulos.p3_propietarios.servicio import persona_existe
    if not persona_existe(datos["id_persona_solicitante"]):
        return False, "El solicitante seleccionado no existe."
    if datos.get("id_persona_acompanante") and not persona_existe(datos["id_persona_acompanante"]):
        return False, "La persona acompañante no existe."
    if datos.get("id_profesional") and not profesional_vigente(datos["id_profesional"]):
        return False, "El profesional seleccionado no está vigente."
    if not datos.get("id_profesional"):
        return False, "Asigna un profesional vigente para el Walk-in."
    try:
        id_cita, error = repositorio.crear_walk_in(datos)
    except Exception:
        return False, "No fue posible registrar la cita Walk-in."
    if not id_cita:
        return False, error or "No fue posible registrar la cita Walk-in."
    return True, "Walk-in registrado y marcado En espera."


def citas_en_espera_profesional(id_profesional: int, pagina: int = 1, por_pagina: int = 10):
    citas, total = repositorio.citas_en_espera_profesional(id_profesional, pagina, por_pagina)
    from app.modulos.p4_mascotas.servicio import obtener_mascota
    for cita in citas:
        mascota = obtener_mascota(cita["id_mascota"])
        cita["mascota"] = mascota["nombre"] if mascota else "Mascota"
        cita["especie"] = mascota["especie"] if mascota else ""
    return citas, total


def iniciar_atencion_cita(id_cita: int, id_profesional: int) -> bool:
    return repositorio.iniciar_atencion_cita(id_cita, id_profesional)


def revertir_inicio_atencion(id_cita: int, id_profesional: int) -> bool:
    return repositorio.revertir_inicio_atencion(id_cita, id_profesional)


def finalizar_cita_vinculada(id_cita: int) -> bool:
    return repositorio.marcar_cita_atendida(id_cita)


def revertir_cita_finalizada(id_cita: int) -> bool:
    return repositorio.revertir_cita_atendida(id_cita)


def crear_walk_in(id_usuario: int, datos: dict):
    valido, error = validaciones.validar_walk_in(datos)
    if not valido:
        return False, error or "Los datos del Walk-in no son válidos."
    valido, mensaje = _validar_mascota_para_persona(datos["id_mascota"], datos["id_persona_solicitante"], False)
    if not valido:
        return False, mensaje
    from app.modulos.p2_profesionales.servicio import profesional_vigente
    from app.modulos.p3_propietarios.servicio import persona_existe
    if not persona_existe(datos["id_persona_solicitante"]):
        return False, "El solicitante seleccionado no existe."
    if datos.get("id_persona_acompanante") and not persona_existe(datos["id_persona_acompanante"]):
        return False, "La persona acompañante no existe."
    if not profesional_vigente(datos["id_profesional"]):
        return False, "El profesional seleccionado no está vigente."
    try:
        id_cita, error = repositorio.crear_walk_in(datos)
    except Exception:
        return False, "No fue posible registrar la cita Walk-in."
    if not id_cita:
        return False, error or "No fue posible registrar la cita Walk-in."
    return True, "Walk-in registrado y marcado En espera."
