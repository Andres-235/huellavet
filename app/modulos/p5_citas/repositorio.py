"""SQL parametrizado de citas. No consulta tablas de otros procesos."""
from app.compartido.conexion import get_connection


def tiene_citas_activas_mascota(id_mascota: int) -> bool:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT EXISTS(SELECT 1 FROM CITA WHERE id_mascota=%s AND estado IN ('Programada','En espera'))", (id_mascota,))
        return bool(cur.fetchone()[0])


def _filtros(estado=None, desde=None, hasta=None, id_persona_solicitante=None, id_profesional=None, id_mascota=None):
    clauses, params = [], []
    for columna, operador, valor in (("c.estado","=",estado),("c.fecha_programada",">=",desde),("c.fecha_programada","<=",hasta),
                           ("c.id_persona_solicitante","=",id_persona_solicitante),("c.id_profesional","=",id_profesional),("c.id_mascota","=",id_mascota)):
        if valor is not None and valor != "":
            clauses.append(f"{columna} {operador} %s")
            params.append(valor)
    return (" WHERE " + " AND ".join(clauses) if clauses else ""), params


def listar_citas(estado=None, desde=None, hasta=None, id_persona_solicitante=None,
                 id_profesional=None, id_mascota=None, pagina=1, por_pagina=10):
    where, params = _filtros(estado, desde, hasta, id_persona_solicitante, id_profesional, id_mascota)
    offset = (pagina - 1) * por_pagina
    campos = ("c.id_cita,c.id_mascota,c.id_persona_solicitante,c.id_persona_acompanante,c.id_profesional,"
              "c.fecha_programada,c.hora_programada,c.duracion_min,c.tipo_cita,c.estado,c.hora_llegada,"
              "c.motivo_consulta,c.observaciones_cita,c.motivo_cancelacion,c.motivo_rechazo,c.es_sin_programacion_previa")
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM CITA c" + where, tuple(params))
        total = cur.fetchone()[0]
        cur.execute("SELECT " + campos + " FROM CITA c" + where +
                    " ORDER BY c.fecha_programada DESC,c.hora_programada DESC LIMIT %s OFFSET %s",
                    tuple(params + [por_pagina, offset]))
        rows = cur.fetchall()
    return [_cita(r) for r in rows], total


def _cita(r):
    return {"id_cita":r[0],"id_mascota":r[1],"id_persona_solicitante":r[2],"id_persona_acompanante":r[3],
            "id_profesional":r[4],"fecha_programada":r[5],"hora_programada":r[6],"duracion_min":r[7],
            "tipo_cita":r[8],"estado":r[9],"hora_llegada":r[10],"motivo_consulta":r[11],
            "observaciones_cita":r[12],"motivo_cancelacion":r[13],"motivo_rechazo":r[14],
            "es_sin_programacion_previa":r[15],"mascota":"","solicitante":"","profesional":"Sin asignar"}


def buscar_cita(id_cita: int):
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT id_cita,id_mascota,id_persona_solicitante,id_persona_acompanante,id_profesional,fecha_programada,hora_programada,duracion_min,tipo_cita,estado,motivo_consulta,observaciones_cita FROM CITA WHERE id_cita=%s", (id_cita,))
        row = cur.fetchone()
    if not row:
        return None
    return {"id_cita":row[0],"id_mascota":row[1],"id_persona_solicitante":row[2],"id_persona_acompanante":row[3],
            "id_profesional":row[4],"fecha_programada":row[5],"hora_programada":row[6],"duracion_min":row[7],
            "tipo_cita":row[8],"estado":row[9],"motivo_consulta":row[10],"observaciones_cita":row[11]}


def _hay_cruce(cur, id_profesional: int, fecha, hora, duracion_min: int, excluir_id: int | None = None) -> bool:
    cur.execute("SELECT pg_advisory_xact_lock(%s)", (id_profesional,))
    cur.execute(
        "SELECT EXISTS(SELECT 1 FROM CITA c WHERE c.id_profesional=%s AND c.estado IN ('Programada','En espera','En atención') "
        "AND c.id_cita<>COALESCE(%s,0) AND (c.fecha_programada+c.hora_programada)<(%s::date+%s::time+(%s*INTERVAL '1 minute')) "
        "AND (c.fecha_programada+c.hora_programada+(c.duracion_min*INTERVAL '1 minute'))>(%s::date+%s::time))",
        (id_profesional,excluir_id,fecha,hora,duracion_min,fecha,hora))
    return bool(cur.fetchone()[0])


def crear_solicitud(datos: dict) -> int:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "INSERT INTO CITA (id_mascota,id_persona_solicitante,id_persona_acompanante,id_profesional,fecha_programada,hora_programada,duracion_min,tipo_cita,estado,motivo_consulta,observaciones_cita,fecha_creacion) "
            "VALUES (%s,%s,%s,NULL,%s,%s,%s,%s,'Pendiente de aprobación',%s,%s,CURRENT_TIMESTAMP) RETURNING id_cita",
            (datos["id_mascota"],datos["id_persona_solicitante"],datos.get("id_persona_acompanante"),datos["fecha_programada"],
             datos["hora_programada"],datos["duracion_min"],datos["tipo_cita"],datos["motivo_consulta"],datos.get("observaciones_cita")))
        return cur.fetchone()[0]


def aprobar_cita(id_cita: int, id_profesional: int, fecha, hora, duracion_min: int):
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT estado FROM CITA WHERE id_cita=%s FOR UPDATE", (id_cita,))
        row = cur.fetchone()
        if not row or row[0] != "Pendiente de aprobación":
            return False, "La solicitud ya no está pendiente."
        if _hay_cruce(cur,id_profesional,fecha,hora,duracion_min,id_cita):
            return False, "El profesional ya tiene una cita que se cruza con ese horario."
        cur.execute("UPDATE CITA SET id_profesional=%s,fecha_programada=%s,hora_programada=%s,duracion_min=%s,estado='Programada',fecha_modificacion=CURRENT_TIMESTAMP WHERE id_cita=%s",
                    (id_profesional,fecha,hora,duracion_min,id_cita))
        return True, "Solicitud aprobada y cita programada."


def rechazar_cita(id_cita: int, motivo: str) -> bool:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("UPDATE CITA SET estado='Rechazada',motivo_rechazo=%s,fecha_modificacion=CURRENT_TIMESTAMP WHERE id_cita=%s AND estado='Pendiente de aprobación'", (motivo,id_cita))
        return cur.rowcount == 1


def modificar_programada(id_cita: int, id_profesional: int, fecha, hora, duracion_min: int,
                         tipo_cita: str, motivo_consulta: str, observaciones: str | None):
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT estado FROM CITA WHERE id_cita=%s FOR UPDATE", (id_cita,))
        row=cur.fetchone()
        if not row or row[0] != "Programada":
            return False, "Solo se pueden modificar citas Programadas."
        if _hay_cruce(cur,id_profesional,fecha,hora,duracion_min,id_cita):
            return False, "El profesional ya tiene una cita que se cruza con ese horario."
        cur.execute("UPDATE CITA SET id_profesional=%s,fecha_programada=%s,hora_programada=%s,duracion_min=%s,tipo_cita=%s,motivo_consulta=%s,observaciones_cita=%s,fecha_modificacion=CURRENT_TIMESTAMP WHERE id_cita=%s",
                    (id_profesional,fecha,hora,duracion_min,tipo_cita,motivo_consulta,observaciones,id_cita))
        return True, "Cita actualizada correctamente."


def cancelar_cita_propietario(id_cita: int, id_persona: int, motivo: str) -> bool:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("UPDATE CITA SET estado='Cancelada',motivo_cancelacion=%s,fecha_modificacion=CURRENT_TIMESTAMP WHERE id_cita=%s AND id_persona_solicitante=%s AND estado IN ('Pendiente de aprobación','Programada')",
                    (motivo,id_cita,id_persona))
        return cur.rowcount == 1


def registrar_llegada(id_cita: int) -> bool:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("UPDATE CITA SET estado='En espera',hora_llegada=CURRENT_TIMESTAMP,fecha_modificacion=CURRENT_TIMESTAMP WHERE id_cita=%s AND estado='Programada'", (id_cita,))
        return cur.rowcount == 1


def registrar_inasistencia(id_cita: int) -> bool:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("UPDATE CITA SET estado='No asistió',fecha_modificacion=CURRENT_TIMESTAMP WHERE id_cita=%s AND estado='Programada' AND (fecha_programada+hora_programada)<=LOCALTIMESTAMP", (id_cita,))
        return cur.rowcount == 1


def crear_walk_in(datos: dict) -> tuple[int | None, str | None]:
    with get_connection() as conn, conn.cursor() as cur:
        if datos.get("id_profesional"):
            fecha, hora = datos["fecha_programada"], datos["hora_programada"]
            if _hay_cruce(cur, datos["id_profesional"], fecha, hora, datos["duracion_min"]):
                return None, "El profesional ya tiene una cita que se cruza con este Walk-in."
        cur.execute(
            "INSERT INTO CITA (id_mascota,id_persona_solicitante,id_persona_acompanante,id_profesional,fecha_programada,hora_programada,duracion_min,tipo_cita,estado,hora_llegada,motivo_consulta,observaciones_cita,es_sin_programacion_previa,fecha_creacion) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,'En espera',CURRENT_TIMESTAMP,%s,%s,TRUE,CURRENT_TIMESTAMP) RETURNING id_cita",
            (datos["id_mascota"],datos["id_persona_solicitante"],datos.get("id_persona_acompanante"),datos.get("id_profesional"),
             datos["fecha_programada"],datos["hora_programada"],datos["duracion_min"],datos["tipo_cita"],
             datos["motivo_consulta"],datos.get("observaciones_cita")))
        return cur.fetchone()[0], None


def citas_en_espera_profesional(id_profesional: int, pagina: int = 1, por_pagina: int = 10):
    offset = (pagina - 1) * por_pagina
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM CITA WHERE id_profesional=%s AND estado='En espera'", (id_profesional,))
        total = cur.fetchone()[0]
        cur.execute(
            "SELECT id_cita,id_mascota,fecha_programada,hora_programada,duracion_min,tipo_cita,motivo_consulta,es_sin_programacion_previa "
            "FROM CITA WHERE id_profesional=%s AND estado='En espera' ORDER BY hora_llegada,fecha_programada,hora_programada LIMIT %s OFFSET %s",
            (id_profesional,por_pagina,offset))
        rows = cur.fetchall()
    citas = [{"id_cita":r[0],"id_mascota":r[1],"fecha_programada":r[2],"hora_programada":r[3],
              "duracion_min":r[4],"tipo_cita":r[5],"motivo_consulta":r[6],"walk_in":r[7]} for r in rows]
    return citas, total


def iniciar_atencion_cita(id_cita: int, id_profesional: int) -> bool:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("UPDATE CITA SET estado='En atención',fecha_modificacion=CURRENT_TIMESTAMP "
                    "WHERE id_cita=%s AND id_profesional=%s AND estado='En espera'", (id_cita,id_profesional))
        return cur.rowcount == 1


def revertir_inicio_atencion(id_cita: int, id_profesional: int) -> bool:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("UPDATE CITA SET estado='En espera',fecha_modificacion=CURRENT_TIMESTAMP "
                    "WHERE id_cita=%s AND id_profesional=%s AND estado='En atención'", (id_cita,id_profesional))
        return cur.rowcount == 1


def marcar_cita_atendida(id_cita: int) -> bool:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("UPDATE CITA SET estado='Atendida',fecha_modificacion=CURRENT_TIMESTAMP WHERE id_cita=%s AND estado='En atención'", (id_cita,))
        return cur.rowcount == 1


def revertir_cita_atendida(id_cita: int) -> bool:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("UPDATE CITA SET estado='En atención',fecha_modificacion=CURRENT_TIMESTAMP WHERE id_cita=%s AND estado='Atendida'", (id_cita,))
        return cur.rowcount == 1
