"""Consultas del proceso de profesionales, especialidades y contratos."""
from app.compartido.conexion import get_connection


def sincronizar_vencimientos() -> None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "UPDATE PROFESIONAL_CONTRATO pc SET estado_profesional='inactivo' "
            "FROM CONTRATO c WHERE c.id_contrato=pc.id_contrato "
            "AND c.fecha_finalizacion IS NOT NULL AND c.fecha_finalizacion < CURRENT_DATE"
        )
        cur.execute(
            "UPDATE USUARIO u SET estado='inactivo',fecha_modificacion=CURRENT_TIMESTAMP "
            "FROM PROFESIONAL p WHERE p.id_persona=u.id_persona "
            "AND EXISTS (SELECT 1 FROM ROL r WHERE r.id_rol=u.id_rol AND r.nombre_rol='Profesional Veterinario') "
            "AND NOT EXISTS (SELECT 1 FROM PROFESIONAL_CONTRATO pc JOIN CONTRATO c ON c.id_contrato=pc.id_contrato "
            "WHERE pc.id_profesional=p.id_profesional AND (c.fecha_finalizacion IS NULL OR c.fecha_finalizacion >= CURRENT_DATE))"
        )


def listar_profesionales(termino: str = "", pagina: int = 1, por_pagina: int = 10):
    sincronizar_vencimientos()
    patron, offset = f"%{termino.strip()}%", (pagina - 1) * por_pagina
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT COUNT(DISTINCT p.id_profesional) FROM PROFESIONAL p JOIN PERSONA pe ON pe.id_persona=p.id_persona "
            "WHERE pe.nombres ILIKE %s OR pe.apellidos ILIKE %s OR COALESCE(p.numero_colegiatura,'') ILIKE %s",
            (patron, patron, patron),
        )
        total = cur.fetchone()[0]
        cur.execute(
            "SELECT p.id_profesional,p.id_persona,pe.nombres,pe.apellidos,p.numero_colegiatura,u.estado,"
            "COALESCE(string_agg(DISTINCT e.nombre_especialidad, ', ' ORDER BY e.nombre_especialidad),''),"
            "COALESCE(bool_or(c.fecha_finalizacion IS NULL OR c.fecha_finalizacion >= CURRENT_DATE),FALSE) "
            "FROM PROFESIONAL p JOIN PERSONA pe ON pe.id_persona=p.id_persona LEFT JOIN USUARIO u ON u.id_persona=pe.id_persona "
            "LEFT JOIN PROFESIONAL_ESPECIALIDAD pe2 ON pe2.id_profesional=p.id_profesional "
            "LEFT JOIN ESPECIALIDAD e ON e.id_especialidad=pe2.id_especialidad "
            "LEFT JOIN PROFESIONAL_CONTRATO pc ON pc.id_profesional=p.id_profesional LEFT JOIN CONTRATO c ON c.id_contrato=pc.id_contrato "
            "WHERE pe.nombres ILIKE %s OR pe.apellidos ILIKE %s OR COALESCE(p.numero_colegiatura,'') ILIKE %s "
            "GROUP BY p.id_profesional,p.id_persona,pe.nombres,pe.apellidos,p.numero_colegiatura,u.estado "
            "ORDER BY pe.apellidos,pe.nombres LIMIT %s OFFSET %s",
            (patron, patron, patron, por_pagina, offset),
        )
        rows = cur.fetchall()
    result = [{"id_profesional": r[0], "id_persona": r[1], "nombres": r[2], "apellidos": r[3],
               "colegiatura": r[4], "estado": r[5] or "sin cuenta", "especialidades": r[6], "contrato_vigente": r[7]} for r in rows]
    return result, total


def listar_candidatos():
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT pe.id_persona,pe.nombres,pe.apellidos FROM PERSONA pe JOIN USUARIO u ON u.id_persona=pe.id_persona "
            "JOIN ROL r ON r.id_rol=u.id_rol LEFT JOIN PROFESIONAL p ON p.id_persona=pe.id_persona "
            "WHERE r.nombre_rol='Profesional Veterinario' AND p.id_profesional IS NULL AND u.estado='activo' ORDER BY pe.apellidos,pe.nombres"
        )
        return [{"id_persona": r[0], "nombre": f"{r[1]} {r[2]}"} for r in cur.fetchall()]


def listar_especialidades():
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT id_especialidad,nombre_especialidad FROM ESPECIALIDAD ORDER BY nombre_especialidad")
        return [{"id": r[0], "nombre": r[1]} for r in cur.fetchall()]


def nombre_profesional(id_profesional: int) -> str | None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT pe.nombres,pe.apellidos FROM PROFESIONAL p JOIN PERSONA pe ON pe.id_persona=p.id_persona WHERE p.id_profesional=%s", (id_profesional,))
        row = cur.fetchone()
    return f"{row[0]} {row[1]}" if row else None


def profesionales_vigentes() -> list[dict]:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT p.id_profesional,pe.nombres,pe.apellidos FROM PROFESIONAL p "
            "JOIN PERSONA pe ON pe.id_persona=p.id_persona JOIN USUARIO u ON u.id_persona=p.id_persona "
            "JOIN ROL r ON r.id_rol=u.id_rol WHERE u.estado='activo' AND r.nombre_rol='Profesional Veterinario' "
            "AND EXISTS (SELECT 1 FROM PROFESIONAL_CONTRATO pc JOIN CONTRATO c ON c.id_contrato=pc.id_contrato "
            "WHERE pc.id_profesional=p.id_profesional AND (c.fecha_finalizacion IS NULL OR c.fecha_finalizacion>=CURRENT_DATE)) "
            "ORDER BY pe.apellidos,pe.nombres")
        return [{"id_profesional":r[0],"nombre":f"{r[1]} {r[2]}"} for r in cur.fetchall()]


def profesional_id_por_persona(id_persona: int) -> int | None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT id_profesional FROM PROFESIONAL WHERE id_persona=%s", (id_persona,))
        row = cur.fetchone()
    return row[0] if row else None


def nombre_profesional(id_profesional: int) -> str | None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT pe.nombres,pe.apellidos FROM PROFESIONAL p JOIN PERSONA pe ON pe.id_persona=p.id_persona WHERE p.id_profesional=%s", (id_profesional,))
        row = cur.fetchone()
    return f"{row[0]} {row[1]}" if row else None


def crear_perfil_con_contrato(id_persona: int, colegiatura: str, observaciones: str,
                              usuario_registro: int, especialidades: list[int], contrato: dict) -> int:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "INSERT INTO PROFESIONAL (id_persona,numero_colegiatura,observaciones,usuario_registro) "
            "SELECT %s,%s,%s,%s WHERE EXISTS (SELECT 1 FROM USUARIO u JOIN ROL r ON r.id_rol=u.id_rol "
            "WHERE u.id_persona=%s AND r.nombre_rol='Profesional Veterinario' AND u.estado='activo') RETURNING id_profesional",
            (id_persona, colegiatura or None, observaciones or None, usuario_registro, id_persona),
        )
        row = cur.fetchone()
        if not row:
            raise ValueError("La persona no tiene una cuenta veterinaria activa.")
        id_profesional = row[0]
        for id_especialidad in sorted(set(especialidades)):
            cur.execute("INSERT INTO PROFESIONAL_ESPECIALIDAD (id_profesional,id_especialidad) VALUES (%s,%s)", (id_profesional, id_especialidad))
        fin = contrato.get("fecha_finalizacion")
        cur.execute(
            "INSERT INTO CONTRATO (codigo_contrato,tipo_contrato,fecha_inicio,fecha_finalizacion,descripcion,estado) "
            "VALUES (%s,%s,%s,%s,%s,CASE WHEN %s::date IS NULL OR %s::date >= CURRENT_DATE THEN 'activo' ELSE 'inactivo' END) RETURNING id_contrato",
            (contrato["codigo"], contrato["tipo"], contrato["fecha_inicio"], fin, contrato.get("descripcion") or None, fin, fin),
        )
        id_contrato = cur.fetchone()[0]
        cur.execute(
            "INSERT INTO PROFESIONAL_CONTRATO (id_profesional,id_contrato,estado_profesional) "
            "VALUES (%s,%s,CASE WHEN %s::date IS NULL OR %s::date >= CURRENT_DATE THEN 'activo' ELSE 'inactivo' END)",
            (id_profesional, id_contrato, fin, fin),
        )
        cur.execute(
            "UPDATE USUARIO SET estado=CASE WHEN %s::date IS NULL OR %s::date >= CURRENT_DATE THEN 'activo' ELSE 'inactivo' END, "
            "fecha_modificacion=CURRENT_TIMESTAMP WHERE id_persona=%s AND id_rol=(SELECT r.id_rol FROM ROL r WHERE r.nombre_rol='Profesional Veterinario')",
            (fin, fin, id_persona),
        )
        return id_profesional


def agregar_contrato(id_profesional: int, contrato: dict) -> None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT id_persona FROM PROFESIONAL WHERE id_profesional=%s", (id_profesional,))
        profesional = cur.fetchone()
        if not profesional:
            raise ValueError("El profesional indicado no existe.")
        fin = contrato.get("fecha_finalizacion")
        cur.execute(
            "INSERT INTO CONTRATO (codigo_contrato,tipo_contrato,fecha_inicio,fecha_finalizacion,descripcion,estado) "
            "VALUES (%s,%s,%s,%s,%s,CASE WHEN %s::date IS NULL OR %s::date >= CURRENT_DATE THEN 'activo' ELSE 'inactivo' END) RETURNING id_contrato",
            (contrato["codigo"], contrato["tipo"], contrato["fecha_inicio"], fin, contrato.get("descripcion") or None, fin, fin),
        )
        id_contrato = cur.fetchone()[0]
        cur.execute(
            "INSERT INTO PROFESIONAL_CONTRATO (id_profesional,id_contrato,estado_profesional) "
            "VALUES (%s,%s,CASE WHEN %s::date IS NULL OR %s::date >= CURRENT_DATE THEN 'activo' ELSE 'inactivo' END)",
            (id_profesional, id_contrato, fin, fin),
        )
        cur.execute(
            "UPDATE USUARIO SET estado=CASE WHEN %s::date IS NULL OR %s::date >= CURRENT_DATE THEN 'activo' ELSE 'inactivo' END, "
            "fecha_modificacion=CURRENT_TIMESTAMP WHERE id_persona=%s AND id_rol=(SELECT r.id_rol FROM ROL r WHERE r.nombre_rol='Profesional Veterinario')",
            (fin, fin, profesional[0]),
        )
