"""SQL de atención veterinaria limitada a ATENCION y sus dos tablas clínicas."""
from app.compartido.conexion import get_connection


def crear_atencion(datos: dict, id_profesional: int, id_cita: int | None = None) -> int:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "INSERT INTO ATENCION (id_cita,id_mascota,id_profesional,nombre_mascota_no_registrada,especie_no_registrada,sexo_no_registrado,edad_aproximada_no_registrada,fecha,hora_inicio,peso_kg,observaciones,estado,fecha_creacion) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,CURRENT_DATE,LOCALTIME,%s,%s,'en_curso',CURRENT_TIMESTAMP) RETURNING id_atencion",
            (id_cita,datos.get("id_mascota"),id_profesional,datos.get("nombre_mascota_no_registrada"),
             datos.get("especie_no_registrada"),datos.get("sexo_no_registrado"),datos.get("edad_aproximada_no_registrada"),
             datos["peso_kg"],datos.get("observaciones")))
        return cur.fetchone()[0]


def obtener_atencion(id_atencion: int) -> dict | None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT a.id_atencion,a.id_cita,a.id_mascota,a.id_profesional,a.nombre_mascota_no_registrada,"
            "a.especie_no_registrada,a.sexo_no_registrado,a.edad_aproximada_no_registrada,a.fecha,a.hora_inicio,"
            "a.hora_fin,a.peso_kg,a.observaciones,a.estado,a.fecha_creacion,a.fecha_modificacion,"
            "jsonb_strip_nulls(to_jsonb(an)-'id_anamnesis'-'id_atencion'),"
            "jsonb_strip_nulls(to_jsonb(ex)-'id_examen_fisico'-'id_atencion') "
            "FROM ATENCION a LEFT JOIN ANAMNESIS an ON an.id_atencion=a.id_atencion "
            "LEFT JOIN EXAMEN_FISICO_GENERAL ex ON ex.id_atencion=a.id_atencion WHERE a.id_atencion=%s",
            (id_atencion,))
        row = cur.fetchone()
    if not row:
        return None
    return {"id_atencion":row[0],"id_cita":row[1],"id_mascota":row[2],"id_profesional":row[3],
            "nombre_mascota_no_registrada":row[4],"especie_no_registrada":row[5],"sexo_no_registrado":row[6],
            "edad_aproximada_no_registrada":row[7],"fecha":row[8],"hora_inicio":row[9],"hora_fin":row[10],
            "peso_kg":row[11],"observaciones":row[12],"estado":row[13],"fecha_creacion":row[14],
            "fecha_modificacion":row[15],"anamnesis":row[16] or {},"examen":row[17] or {}}


def guardar_datos_clinicos(id_atencion: int, id_profesional: int, datos: dict) -> bool:
    anamnesis = datos["anamnesis"]
    examen = datos["examen"]
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "UPDATE ATENCION SET peso_kg=%s,observaciones=%s,fecha_modificacion=CURRENT_TIMESTAMP "
            "WHERE id_atencion=%s AND id_profesional=%s AND estado='en_curso'",
            (datos["peso_kg"],datos.get("observaciones"),id_atencion,id_profesional))
        if cur.rowcount != 1:
            return False
        cur.execute(
            "INSERT INTO ANAMNESIS (id_atencion,dieta,enfermedades_previas,esterilizado,numero_partos,cirugias_previas,esquema_vacunal,ultima_desparasitacion_producto,tratamientos_recientes,viajes_recientes,vive_con_otros_animales,otros_animales_cuales,comportamiento_animal,motivo_consulta) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) "
            "ON CONFLICT (id_atencion) DO UPDATE SET dieta=EXCLUDED.dieta,enfermedades_previas=EXCLUDED.enfermedades_previas,esterilizado=EXCLUDED.esterilizado,numero_partos=EXCLUDED.numero_partos,cirugias_previas=EXCLUDED.cirugias_previas,esquema_vacunal=EXCLUDED.esquema_vacunal,ultima_desparasitacion_producto=EXCLUDED.ultima_desparasitacion_producto,tratamientos_recientes=EXCLUDED.tratamientos_recientes,viajes_recientes=EXCLUDED.viajes_recientes,vive_con_otros_animales=EXCLUDED.vive_con_otros_animales,otros_animales_cuales=EXCLUDED.otros_animales_cuales,comportamiento_animal=EXCLUDED.comportamiento_animal,motivo_consulta=EXCLUDED.motivo_consulta",
            (id_atencion,anamnesis.get("dieta"),anamnesis.get("enfermedades_previas"),anamnesis.get("esterilizado"),
             anamnesis.get("numero_partos"),anamnesis.get("cirugias_previas"),anamnesis.get("esquema_vacunal"),
             anamnesis.get("ultima_desparasitacion_producto"),anamnesis.get("tratamientos_recientes"),anamnesis.get("viajes_recientes"),
             anamnesis.get("vive_con_otros_animales"),anamnesis.get("otros_animales_cuales"),anamnesis.get("comportamiento_animal"),anamnesis.get("motivo_consulta")))
        cur.execute(
            "INSERT INTO EXAMEN_FISICO_GENERAL (id_atencion,condicion_corporal,temperatura_c,frecuencia_cardiaca_l_min,frecuencia_respiratoria_r_min,tlcc_seg,trpc_seg,pulso,mucosas,porcentaje_deshidratacion,organos_sentidos,piel_pelaje,ganglios_linfaticos,sistema_digestivo,sistema_respiratorio,sistema_endocrino,sistema_musculo_esqueletico,sistema_nervioso,sistema_urinario,sistema_reproductivo,palpacion_rectal,otros) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) "
            "ON CONFLICT (id_atencion) DO UPDATE SET condicion_corporal=EXCLUDED.condicion_corporal,temperatura_c=EXCLUDED.temperatura_c,frecuencia_cardiaca_l_min=EXCLUDED.frecuencia_cardiaca_l_min,frecuencia_respiratoria_r_min=EXCLUDED.frecuencia_respiratoria_r_min,tlcc_seg=EXCLUDED.tlcc_seg,trpc_seg=EXCLUDED.trpc_seg,pulso=EXCLUDED.pulso,mucosas=EXCLUDED.mucosas,porcentaje_deshidratacion=EXCLUDED.porcentaje_deshidratacion,organos_sentidos=EXCLUDED.organos_sentidos,piel_pelaje=EXCLUDED.piel_pelaje,ganglios_linfaticos=EXCLUDED.ganglios_linfaticos,sistema_digestivo=EXCLUDED.sistema_digestivo,sistema_respiratorio=EXCLUDED.sistema_respiratorio,sistema_endocrino=EXCLUDED.sistema_endocrino,sistema_musculo_esqueletico=EXCLUDED.sistema_musculo_esqueletico,sistema_nervioso=EXCLUDED.sistema_nervioso,sistema_urinario=EXCLUDED.sistema_urinario,sistema_reproductivo=EXCLUDED.sistema_reproductivo,palpacion_rectal=EXCLUDED.palpacion_rectal,otros=EXCLUDED.otros",
            (id_atencion,examen.get("condicion_corporal"),examen.get("temperatura_c"),examen.get("frecuencia_cardiaca_l_min"),
             examen.get("frecuencia_respiratoria_r_min"),examen.get("tlcc_seg"),examen.get("trpc_seg"),examen.get("pulso"),
             examen.get("mucosas"),examen.get("porcentaje_deshidratacion"),examen.get("organos_sentidos"),examen.get("piel_pelaje"),
             examen.get("ganglios_linfaticos"),examen.get("sistema_digestivo"),examen.get("sistema_respiratorio"),
             examen.get("sistema_endocrino"),examen.get("sistema_musculo_esqueletico"),examen.get("sistema_nervioso"),
             examen.get("sistema_urinario"),examen.get("sistema_reproductivo"),examen.get("palpacion_rectal"),examen.get("otros")))
        return True


def finalizar_atencion(id_atencion: int, id_profesional: int) -> bool:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("UPDATE ATENCION SET estado='finalizada',hora_fin=LOCALTIME,fecha_modificacion=CURRENT_TIMESTAMP "
                    "WHERE id_atencion=%s AND id_profesional=%s AND estado='en_curso'", (id_atencion,id_profesional))
        return cur.rowcount == 1


def reabrir_atencion(id_atencion: int, id_profesional: int) -> bool:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("UPDATE ATENCION SET estado='en_curso',hora_fin=NULL,fecha_modificacion=CURRENT_TIMESTAMP "
                    "WHERE id_atencion=%s AND id_profesional=%s AND estado='finalizada'", (id_atencion,id_profesional))
        return cur.rowcount == 1


def listar_atenciones_profesional(id_profesional: int, pagina: int = 1, por_pagina: int = 10):
    offset = (pagina - 1) * por_pagina
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM ATENCION WHERE id_profesional=%s", (id_profesional,))
        total = cur.fetchone()[0]
        cur.execute("SELECT id_atencion,id_cita,id_mascota,nombre_mascota_no_registrada,especie_no_registrada,fecha,hora_inicio,estado "
                    "FROM ATENCION WHERE id_profesional=%s ORDER BY fecha DESC,hora_inicio DESC LIMIT %s OFFSET %s",
                    (id_profesional,por_pagina,offset))
        rows = cur.fetchall()
    return [{"id_atencion":r[0],"id_cita":r[1],"id_mascota":r[2],"nombre_mascota":r[3],"especie":r[4],
             "fecha":r[5],"hora_inicio":r[6],"estado":r[7]} for r in rows], total


def historial_mascota(id_mascota: int) -> list[dict]:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT a.id_atencion,a.fecha,a.hora_inicio,a.hora_fin,a.peso_kg,a.observaciones,a.estado, "
            "jsonb_strip_nulls(to_jsonb(an)-'id_anamnesis'-'id_atencion'), "
            "jsonb_strip_nulls(to_jsonb(ex)-'id_examen_fisico'-'id_atencion'),a.id_profesional "
            "FROM ATENCION a LEFT JOIN ANAMNESIS an ON an.id_atencion=a.id_atencion "
            "LEFT JOIN EXAMEN_FISICO_GENERAL ex ON ex.id_atencion=a.id_atencion "
            "WHERE a.id_mascota=%s AND a.estado='finalizada' ORDER BY a.fecha DESC,a.hora_inicio DESC", (id_mascota,))
        rows = cur.fetchall()
    return [{"id_atencion":r[0],"fecha":r[1],"hora_inicio":r[2],"hora_fin":r[3],"peso_kg":r[4],
             "observaciones":r[5],"estado":r[6],"anamnesis":r[7] or {},"examen":r[8] or {},"id_profesional":r[9]} for r in rows]
