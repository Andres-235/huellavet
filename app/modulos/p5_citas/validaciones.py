"""Validaciones de solicitudes y programación de citas."""
from datetime import date, datetime, time, timedelta

TIPOS_CITA = {"Consulta general", "Vacunación", "Cirugía", "Control", "Emergencia", "Otro"}


def validar_solicitud(datos: dict, validar_fecha_futura: bool = True) -> tuple[bool, str | None]:
    try:
        fecha = date.fromisoformat(datos.get("fecha_programada", ""))
        hora = time.fromisoformat(datos.get("hora_programada", ""))
        duracion = int(datos.get("duracion_min", 30))
    except (ValueError, TypeError):
        return False, "Indica una fecha, hora y duración válidas."
    if validar_fecha_futura and fecha < date.today():
        return False, "La fecha de la cita no puede estar en el pasado."
    if not 5 <= duracion <= 240:
        return False, "La duración debe estar entre 5 y 240 minutos."
    for campo, maximo in (("tipo_cita",50),("motivo_consulta",1000),("observaciones_cita",1000)):
        valor = (datos.get(campo) or "").strip()
        if campo != "observaciones_cita" and not valor:
            return False, f"El campo {campo.replace('_',' ')} es obligatorio."
        if len(valor) > maximo:
            return False, f"El campo {campo.replace('_',' ')} admite hasta {maximo} caracteres."
        datos[campo] = valor or None
    if datos.get("tipo_cita") not in TIPOS_CITA:
        return False, "Selecciona un tipo de cita válido."
    try:
        datos["id_mascota"] = int(datos["id_mascota"])
    except (KeyError, ValueError, TypeError):
        return False, "Selecciona una mascota válida."
    datos["fecha_programada"], datos["hora_programada"], datos["duracion_min"] = fecha, hora, duracion
    for campo in ("id_persona_acompanante", "id_profesional"):
        valor = datos.get(campo)
        if valor in (None, ""):
            datos[campo] = None
        else:
            try:
                datos[campo] = int(valor)
            except (ValueError, TypeError):
                return False, f"El campo {campo.replace('_',' ')} no es válido."
    return True, None


def validar_rechazo(motivo: str) -> tuple[bool, str | None]:
    motivo = (motivo or "").strip()
    if not motivo:
        return False, "El motivo de rechazo es obligatorio."
    if len(motivo) > 500:
        return False, "El motivo de rechazo admite hasta 500 caracteres."
    return True, None


def validar_cancelacion(motivo: str) -> tuple[bool, str | None]:
    motivo = (motivo or "").strip()
    if not motivo:
        return False, "El motivo de cancelación es obligatorio."
    if len(motivo) > 500:
        return False, "El motivo de cancelación admite hasta 500 caracteres."
    return True, None


def validar_walk_in(datos: dict) -> tuple[bool, str | None]:
    try:
        fecha = date.fromisoformat(str(datos.get("fecha_programada", "")))
        hora = time.fromisoformat(str(datos.get("hora_programada", "")))
        datos["id_mascota"] = int(datos.get("id_mascota", ""))
        datos["id_persona_solicitante"] = int(datos.get("id_persona_solicitante", ""))
        datos["duracion_min"] = int(datos.get("duracion_min", 30))
        datos["id_profesional"] = int(datos.get("id_profesional", ""))
        datos["id_persona_acompanante"] = int(datos["id_persona_acompanante"]) if datos.get("id_persona_acompanante") else None
    except (ValueError, TypeError):
        return False, "Indica fecha, hora, mascota, solicitante y profesional válidos."
    hoy = date.today()
    if not hoy - timedelta(days=7) <= fecha <= hoy:
        return False, "La fecha del Walk-in debe estar entre hoy y los siete días anteriores."
    if fecha == hoy and hora > datetime.now().time():
        return False, "La hora de un Walk-in de hoy no puede ser posterior a la hora actual."
    if datos["id_mascota"] <= 0 or datos["id_persona_solicitante"] <= 0 or datos["id_profesional"] <= 0:
        return False, "Selecciona una mascota, solicitante y profesional válidos."
    if not 5 <= datos["duracion_min"] <= 240:
        return False, "La duración debe estar entre 5 y 240 minutos."
    if datos.get("tipo_cita") not in TIPOS_CITA:
        return False, "Selecciona un tipo de cita válido."
    motivo = (datos.get("motivo_consulta") or "").strip()
    observaciones = (datos.get("observaciones_cita") or "").strip()
    if not motivo or len(motivo) > 1000:
        return False, "El motivo de consulta es obligatorio y admite hasta 1000 caracteres."
    if len(observaciones) > 1000:
        return False, "Las observaciones admiten hasta 1000 caracteres."
    datos["fecha_programada"], datos["hora_programada"] = fecha, hora
    datos["motivo_consulta"], datos["observaciones_cita"] = motivo, observaciones or None
    return True, None


def validar_programacion(profesional: str, fecha: str, hora: str, duracion: str):
    try:
        fecha_valida = date.fromisoformat(fecha)
        hora_valida = time.fromisoformat(hora)
        duracion_valida = int(duracion)
        id_profesional = int(profesional)
    except (ValueError, TypeError):
        return False, "Indica fecha, hora, duración y profesional válidos.", None
    if fecha_valida < date.today():
        return False, "La fecha de la cita no puede estar en el pasado.", None
    if not 5 <= duracion_valida <= 240:
        return False, "La duración debe estar entre 5 y 240 minutos.", None
    if id_profesional <= 0:
        return False, "Selecciona un profesional vigente.", None
    return True, None, {"id_profesional":id_profesional,"fecha_programada":fecha_valida,
                        "hora_programada":hora_valida,"duracion_min":duracion_valida}
