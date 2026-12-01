"""Consultas SQL del proceso de mascotas."""
from app.compartido.conexion import get_connection

_CAMPOS = "id_mascota,id_persona_propietario,nombre,especie,raza,sexo,fecha_nacimiento,color,microchip,situacion,fecha_fallecimiento,motivo_fallecimiento,observaciones,estado"


def _mapear(r):
    return {"id_mascota":r[0],"id_persona_propietario":r[1],"nombre":r[2],"especie":r[3],"raza":r[4],"sexo":r[5],
            "fecha_nacimiento":r[6],"color":r[7],"microchip":r[8],"situacion":r[9],"fecha_fallecimiento":r[10],
            "motivo_fallecimiento":r[11],"observaciones":r[12],"estado":r[13]}


def listar_ids_propietarios() -> list[int]:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT DISTINCT id_persona_propietario FROM MASCOTA WHERE id_persona_propietario IS NOT NULL ORDER BY id_persona_propietario")
        return [r[0] for r in cur.fetchall()]


def listar_mascotas(termino: str = "", pagina: int = 1, por_pagina: int = 10, id_persona_propietario: int | None = None):
    patron, offset = f"%{termino.strip()}%", (pagina - 1) * por_pagina
    filtro_propietario = " AND id_persona_propietario=%s" if id_persona_propietario is not None else ""
    params = [patron, patron, patron]
    if id_persona_propietario is not None:
        params.append(id_persona_propietario)
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT COUNT(*) FROM MASCOTA WHERE (nombre ILIKE %s OR especie ILIKE %s OR COALESCE(microchip,'') ILIKE %s)" + filtro_propietario,
            tuple(params))
        total = cur.fetchone()[0]
        cur.execute(
            "SELECT " + _CAMPOS + " FROM MASCOTA WHERE (nombre ILIKE %s OR especie ILIKE %s OR COALESCE(microchip,'') ILIKE %s)" +
            filtro_propietario + " ORDER BY nombre,id_mascota LIMIT %s OFFSET %s",
            tuple(params + [por_pagina, offset]))
        rows = cur.fetchall()
    return [_mapear(r) for r in rows], total


def obtener_mascota(id_mascota: int) -> dict | None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT " + _CAMPOS + " FROM MASCOTA WHERE id_mascota=%s", (id_mascota,))
        row = cur.fetchone()
    return _mapear(row) if row else None


def mascotas_activas_para_cita(id_persona_propietario: int | None = None) -> list[dict]:
    filtro = " AND id_persona_propietario=%s" if id_persona_propietario is not None else ""
    params = (id_persona_propietario,) if id_persona_propietario is not None else ()
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT " + _CAMPOS + " FROM MASCOTA WHERE estado='activo'" + filtro + " ORDER BY nombre LIMIT 500", params)
        return [_mapear(r) for r in cur.fetchall()]


def crear_mascota(datos: dict) -> int:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "INSERT INTO MASCOTA (id_persona_propietario,nombre,especie,raza,sexo,fecha_nacimiento,color,microchip,situacion,observaciones,estado,fecha_registro) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'activo',CURRENT_TIMESTAMP) RETURNING id_mascota",
            (datos.get("id_persona_propietario"),datos["nombre"],datos["especie"],datos.get("raza"),datos["sexo"],
             datos.get("fecha_nacimiento"),datos.get("color"),datos.get("microchip"),datos["situacion"],datos.get("observaciones")))
        return cur.fetchone()[0]


def actualizar_mascota(id_mascota: int, datos: dict) -> bool:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "UPDATE MASCOTA SET id_persona_propietario=%s,nombre=%s,especie=%s,raza=%s,sexo=%s,fecha_nacimiento=%s, "
            "color=%s,microchip=%s,situacion=%s,observaciones=%s,fecha_modificacion=CURRENT_TIMESTAMP "
            "WHERE id_mascota=%s AND estado='activo'",
            (datos.get("id_persona_propietario"),datos["nombre"],datos["especie"],datos.get("raza"),datos["sexo"],
             datos.get("fecha_nacimiento"),datos.get("color"),datos.get("microchip"),datos["situacion"],datos.get("observaciones"),id_mascota))
        return cur.rowcount == 1


def dar_baja(id_mascota: int, estado: str, fecha_fallecimiento, motivo_fallecimiento: str | None) -> bool:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "UPDATE MASCOTA SET estado=%s,fecha_fallecimiento=%s,motivo_fallecimiento=%s,fecha_modificacion=CURRENT_TIMESTAMP "
            "WHERE id_mascota=%s AND estado='activo'",
            (estado,fecha_fallecimiento,motivo_fallecimiento,id_mascota))
        return cur.rowcount == 1
