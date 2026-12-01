"""Acceso a datos del proceso P1 para autenticación."""
from app.compartido.conexion import get_connection


def buscar_por_username(username: str) -> dict | None:
    sql = """
        SELECT u.id_usuario, u.id_persona, u.username, u.password_hash, u.id_rol,
               u.estado, p.nombres, p.apellidos, r.nombre_rol
        FROM USUARIO u
        JOIN PERSONA p ON p.id_persona = u.id_persona
        JOIN ROL r ON r.id_rol = u.id_rol
        WHERE u.username = %s
    """
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(sql, (username,))
        row = cur.fetchone()
    if row is None:
        return None
    return {"id_usuario": row[0], "id_persona": row[1], "username": row[2],
            "password_hash": row[3], "id_rol": row[4], "estado": row[5],
            "nombres": row[6], "apellidos": row[7], "rol": row[8]}


def aplicar_vencimientos_profesional(id_usuario: int) -> None:
    """Inactiva contratos vencidos y bloquea cuentas profesionales sin vigencia."""
    sql_contratos = """
        UPDATE PROFESIONAL_CONTRATO pc
        SET estado_profesional = 'inactivo'
        FROM PROFESIONAL p, USUARIO u, CONTRATO c
        WHERE pc.id_profesional = p.id_profesional
          AND u.id_persona = p.id_persona
          AND c.id_contrato = pc.id_contrato
          AND u.id_usuario = %s
          AND c.fecha_finalizacion IS NOT NULL
          AND c.fecha_finalizacion < CURRENT_DATE
    """
    sql_usuario = """
        UPDATE USUARIO u
        SET estado = 'inactivo', fecha_modificacion = CURRENT_TIMESTAMP
        WHERE u.id_usuario = %s
          AND EXISTS (SELECT 1 FROM ROL r WHERE r.id_rol=u.id_rol AND r.nombre_rol='Profesional Veterinario')
          AND EXISTS (SELECT 1 FROM PROFESIONAL p WHERE p.id_persona = u.id_persona)
          AND NOT EXISTS (
              SELECT 1 FROM PROFESIONAL p
              JOIN PROFESIONAL_CONTRATO pc ON pc.id_profesional = p.id_profesional
              JOIN CONTRATO c ON c.id_contrato = pc.id_contrato
              WHERE p.id_persona = u.id_persona
                AND (c.fecha_finalizacion IS NULL OR c.fecha_finalizacion >= CURRENT_DATE)
          )
    """
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(sql_contratos, (id_usuario,))
        cur.execute(sql_usuario, (id_usuario,))


def registrar_acceso(id_usuario: int) -> None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("UPDATE USUARIO SET ultimo_acceso = CURRENT_TIMESTAMP, intentos_fallidos = 0 WHERE id_usuario = %s", (id_usuario,))


def obtener_hash(id_usuario: int) -> str | None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT password_hash FROM USUARIO WHERE id_usuario = %s AND estado = 'activo'", (id_usuario,))
        row = cur.fetchone()
    return row[0] if row else None


def actualizar_contrasena(id_usuario: int, password_hash: str) -> bool:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "UPDATE USUARIO SET password_hash = %s, fecha_modificacion = CURRENT_TIMESTAMP "
            "WHERE id_usuario = %s AND estado = 'activo'",
            (password_hash, id_usuario),
        )
        return cur.rowcount == 1


def listar_usuarios(termino: str = "", pagina: int = 1, por_pagina: int = 10) -> tuple[list[dict], int]:
    filtro = f"%{termino.strip()}%"
    offset = (pagina - 1) * por_pagina
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT COUNT(*) FROM USUARIO u JOIN PERSONA p ON p.id_persona=u.id_persona "
            "JOIN ROL r ON r.id_rol=u.id_rol WHERE u.username ILIKE %s OR p.nombres ILIKE %s OR p.apellidos ILIKE %s",
            (filtro, filtro, filtro),
        )
        total = cur.fetchone()[0]
        cur.execute(
            "SELECT u.id_usuario,u.id_persona,u.username,u.estado,r.nombre_rol,p.nombres,p.apellidos "
            "FROM USUARIO u JOIN PERSONA p ON p.id_persona=u.id_persona JOIN ROL r ON r.id_rol=u.id_rol "
            "WHERE u.username ILIKE %s OR p.nombres ILIKE %s OR p.apellidos ILIKE %s "
            "ORDER BY p.apellidos,p.nombres,u.username LIMIT %s OFFSET %s",
            (filtro, filtro, filtro, por_pagina, offset),
        )
        rows = cur.fetchall()
    return ([{"id_usuario": r[0], "id_persona": r[1], "username": r[2], "estado": r[3],
              "rol": r[4], "nombres": r[5], "apellidos": r[6]} for r in rows], total)


def listar_roles() -> list[dict]:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT id_rol,nombre_rol FROM ROL ORDER BY nombre_rol")
        return [{"id_rol": r[0], "nombre": r[1]} for r in cur.fetchall()]


def crear_persona_y_usuario(persona: dict, username: str, password_hash: str,
                            id_rol: int, id_usuario_creacion: int | None) -> int:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "INSERT INTO PERSONA (tipo_documento,numero_documento,nombres,apellidos,telefono_principal,telefono_secundario,correo) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING id_persona",
            (persona.get("tipo_documento"), persona.get("numero_documento"), persona["nombres"], persona["apellidos"],
             persona.get("telefono_principal"), persona.get("telefono_secundario"), persona.get("correo")),
        )
        id_persona = cur.fetchone()[0]
        cur.execute(
            "INSERT INTO USUARIO (id_persona,username,password_hash,id_rol,estado,fecha_creacion,usuario_creacion) "
            "VALUES (%s,%s,%s,%s,'activo',CURRENT_TIMESTAMP,%s) RETURNING id_usuario",
            (id_persona, username, password_hash, id_rol, id_usuario_creacion),
        )
        return cur.fetchone()[0]


def actualizar_usuario(id_usuario: int, id_rol: int, estado: str) -> bool:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "UPDATE USUARIO SET id_rol=%s,estado=%s,fecha_modificacion=CURRENT_TIMESTAMP WHERE id_usuario=%s",
            (id_rol, estado, id_usuario),
        )
        return cur.rowcount == 1


def obtener_rol_usuario(id_usuario: int) -> str | None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT r.nombre_rol FROM USUARIO u JOIN ROL r ON r.id_rol=u.id_rol WHERE u.id_usuario=%s AND u.estado='activo'", (id_usuario,))
        row = cur.fetchone()
    return row[0] if row else None


def usuario_activo(id_usuario: int) -> bool:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT 1 FROM USUARIO WHERE id_usuario=%s AND estado='activo'", (id_usuario,))
        return cur.fetchone() is not None


def datos_vigentes_sesion(id_usuario: int) -> dict | None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT u.id_usuario,u.id_rol,r.nombre_rol,u.estado FROM USUARIO u "
            "JOIN ROL r ON r.id_rol=u.id_rol WHERE u.id_usuario=%s",
            (id_usuario,))
        row = cur.fetchone()
    if not row:
        return None
    return {"id_usuario":row[0],"id_rol":row[1],"rol":row[2],"estado":row[3]}


def persona_id_de_usuario(id_usuario: int) -> int | None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT id_persona FROM USUARIO WHERE id_usuario=%s AND estado='activo'", (id_usuario,))
        row = cur.fetchone()
    return row[0] if row else None


def persona_id_de_usuario(id_usuario: int) -> int | None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT id_persona FROM USUARIO WHERE id_usuario=%s AND estado='activo'", (id_usuario,))
        row = cur.fetchone()
    return row[0] if row else None


def rol_id_por_nombre(nombre: str) -> int | None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT id_rol FROM ROL WHERE nombre_rol=%s", (nombre,))
        row = cur.fetchone()
    return row[0] if row else None
def obtener_resumen_inicio(rol, id_persona=None):
    """Obtiene los indicadores y citas visibles en el dashboard desde PostgreSQL."""
    from app.compartido.conexion import get_connection
    from psycopg.rows import dict_row

    resumen = {
        "usuarios_propietarios": 0, "profesionales_activos": 0,
        "mascotas_registradas": 0, "citas_hoy": 0,
        "citas_espera_hoy": 0, "en_atencion": 0, "atendidas_hoy": 0,
        "total_atendidas": 0, "mis_mascotas": 0, "citas_pendientes": 0,
        "citas_programadas": 0, "atenciones": 0,
    }
    citas = []
    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            if rol in ("Administrador", "Recepcionista"):
                cur.execute("""
                    SELECT COUNT(*) FILTER (WHERE r.nombre_rol = 'Propietario') AS usuarios_propietarios,
                           (SELECT COUNT(*) FROM PROFESIONAL_CONTRATO pc
                            JOIN CONTRATO co ON co.id_contrato = pc.id_contrato
                            WHERE pc.estado_profesional = 'activo'
                              AND (co.fecha_finalizacion IS NULL OR co.fecha_finalizacion >= CURRENT_DATE)) AS profesionales_activos,
                           (SELECT COUNT(*) FROM MASCOTA m WHERE m.estado = 'activo') AS mascotas_registradas,
                           (SELECT COUNT(*) FROM CITA c WHERE c.fecha_programada = CURRENT_DATE) AS citas_hoy
                    FROM USUARIO u JOIN ROL r ON r.id_rol = u.id_rol
                """)
                resumen.update(cur.fetchone() or {})
                cur.execute("""
                    SELECT c.id_cita, COALESCE(to_jsonb(m)->>'nombre', to_jsonb(m)->>'nombre_mascota', 'Mascota') AS nombre_mascota, c.tipo_cita, c.estado,
                           c.fecha_programada, c.hora_programada,
                           TO_CHAR(c.fecha_programada, 'DD/MM/YYYY') || ' ' || COALESCE(c.hora_programada::text, '') AS fecha_hora,
                           CONCAT_WS(' ', COALESCE(to_jsonb(p)->>'nombres', to_jsonb(p)->>'primer_nombre', to_jsonb(p)->>'nombre'),
                                     COALESCE(to_jsonb(p)->>'apellidos', to_jsonb(p)->>'primer_apellido')) AS nombre_persona
                    FROM CITA c
                    LEFT JOIN MASCOTA m ON m.id_mascota = c.id_mascota
                    LEFT JOIN PERSONA p ON p.id_persona = c.id_persona_solicitante
                    WHERE c.fecha_programada >= CURRENT_DATE
                      AND c.estado IN ('Pendiente de aprobación', 'Programada', 'En espera', 'En atención')
                    ORDER BY c.fecha_programada, c.hora_programada LIMIT 8
                """)
                citas = cur.fetchall() or []
            elif rol == "Profesional Veterinario" and id_persona:
                cur.execute("""
                    SELECT COUNT(*) FILTER (WHERE c.estado = 'En espera' AND c.fecha_programada = CURRENT_DATE) AS citas_espera_hoy,
                           COUNT(*) FILTER (WHERE c.estado = 'En atención') AS en_atencion,
                           COUNT(*) FILTER (WHERE c.estado = 'Atendida' AND c.fecha_programada = CURRENT_DATE) AS atendidas_hoy,
                           COUNT(*) FILTER (WHERE c.estado = 'Atendida') AS total_atendidas
                    FROM CITA c JOIN PROFESIONAL pr ON pr.id_profesional = c.id_profesional
                    JOIN PERSONA p ON p.id_persona = pr.id_persona
                    WHERE p.id_persona = %s
                """, (id_persona,))
                resumen.update(cur.fetchone() or {})
                cur.execute("""
                    SELECT c.id_cita, COALESCE(to_jsonb(m)->>'nombre', to_jsonb(m)->>'nombre_mascota', 'Mascota') AS nombre_mascota, c.tipo_cita, c.estado,
                           c.fecha_programada, c.hora_programada,
                           TO_CHAR(c.fecha_programada, 'DD/MM/YYYY') || ' ' || COALESCE(c.hora_programada::text, '') AS fecha_hora,
                           c.tipo_cita AS motivo
                    FROM CITA c JOIN PROFESIONAL pr ON pr.id_profesional = c.id_profesional
                    LEFT JOIN MASCOTA m ON m.id_mascota = c.id_mascota
                    WHERE pr.id_persona = %s
                    ORDER BY c.fecha_programada DESC, c.hora_programada DESC LIMIT 8
                """, (id_persona,))
                citas = cur.fetchall() or []
            elif rol == "Propietario" and id_persona:
                cur.execute("""
                    SELECT (SELECT COUNT(*) FROM MASCOTA m WHERE m.id_persona_propietario = %s AND m.estado = 'activo') AS mis_mascotas,
                           COUNT(*) FILTER (WHERE c.estado = 'Pendiente de aprobación') AS citas_pendientes,
                           COUNT(*) FILTER (WHERE c.estado = 'Programada') AS citas_programadas,
                           (SELECT COUNT(*) FROM ATENCION a JOIN MASCOTA m ON m.id_mascota = a.id_mascota
                            WHERE m.id_persona_propietario = %s AND a.estado = 'finalizada') AS atenciones
                    FROM CITA c WHERE c.id_persona_solicitante = %s
                """, (id_persona, id_persona, id_persona))
                resumen.update(cur.fetchone() or {})
                cur.execute("""
                    SELECT c.id_cita, COALESCE(to_jsonb(m)->>'nombre', to_jsonb(m)->>'nombre_mascota', 'Mascota') AS nombre_mascota, c.tipo_cita, c.estado,
                           c.fecha_programada, c.hora_programada,
                           TO_CHAR(c.fecha_programada, 'DD/MM/YYYY') || ' ' || COALESCE(c.hora_programada::text, '') AS fecha_hora,
                           CONCAT_WS(' ', COALESCE(to_jsonb(p)->>'nombres', to_jsonb(p)->>'primer_nombre', to_jsonb(p)->>'nombre'),
                                     COALESCE(to_jsonb(p)->>'apellidos', to_jsonb(p)->>'primer_apellido')) AS nombre_persona
                    FROM CITA c LEFT JOIN MASCOTA m ON m.id_mascota = c.id_mascota
                    LEFT JOIN PROFESIONAL pr ON pr.id_profesional = c.id_profesional
                    LEFT JOIN PERSONA p ON p.id_persona = pr.id_persona
                    WHERE c.id_persona_solicitante = %s
                      AND c.estado IN ('Pendiente de aprobación', 'Programada', 'En espera', 'En atención')
                    ORDER BY c.fecha_programada, c.hora_programada LIMIT 8
                """, (id_persona,))
                citas = cur.fetchall() or []
    return resumen, citas

