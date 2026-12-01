"""Consultas de PERSONA para el proceso de propietarios."""
from app.compartido.conexion import get_connection


def personas_por_ids(ids_persona: list[int]) -> list[dict]:
    if not ids_persona:
        return []
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT id_persona,tipo_documento,numero_documento,nombres,apellidos,telefono_principal,telefono_secundario,correo "
            "FROM PERSONA WHERE id_persona = ANY(%s) ORDER BY apellidos,nombres",
            (ids_persona,),
        )
        rows = cur.fetchall()
    return [_persona(row) for row in rows]


def obtener_persona(id_persona: int) -> dict | None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT id_persona,tipo_documento,numero_documento,nombres,apellidos,telefono_principal,telefono_secundario,correo "
            "FROM PERSONA WHERE id_persona=%s", (id_persona,))
        row = cur.fetchone()
    return _persona(row) if row else None


def personas_para_seleccion(termino: str = "") -> list[dict]:
    patron = f"%{termino.strip()}%"
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT id_persona,tipo_documento,numero_documento,nombres,apellidos,telefono_principal,telefono_secundario,correo "
            "FROM PERSONA WHERE nombres ILIKE %s OR apellidos ILIKE %s OR COALESCE(numero_documento,'') ILIKE %s "
            "ORDER BY apellidos,nombres LIMIT 500", (patron, patron, patron))
        rows = cur.fetchall()
    return [_persona(row) for row in rows]


def actualizar_persona(id_persona: int, datos: dict) -> bool:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "UPDATE PERSONA SET tipo_documento=%s,numero_documento=%s,nombres=%s,apellidos=%s, "
            "telefono_principal=%s,telefono_secundario=%s,correo=%s WHERE id_persona=%s",
            (datos.get("tipo_documento"), datos.get("numero_documento"), datos["nombres"], datos["apellidos"],
             datos.get("telefono_principal"), datos.get("telefono_secundario"), datos.get("correo"), id_persona))
        return cur.rowcount == 1


def _persona(row) -> dict:
    return {"id_persona": row[0], "tipo_documento": row[1], "numero_documento": row[2],
            "nombres": row[3], "apellidos": row[4], "telefono_principal": row[5],
            "telefono_secundario": row[6], "correo": row[7]}
