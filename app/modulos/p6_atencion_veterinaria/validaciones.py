"""Validaciones del formulario de atención, anamnesis y examen general."""
from decimal import Decimal, InvalidOperation


ANAMNESIS_TEXTOS = {
    "dieta":500,"enfermedades_previas":10000,"cirugias_previas":10000,"esquema_vacunal":500,
    "ultima_desparasitacion_producto":500,"tratamientos_recientes":10000,"viajes_recientes":10000,
    "otros_animales_cuales":500,"comportamiento_animal":10000,"motivo_consulta":10000,
}
EXAMEN_TEXTOS = {
    "pulso":100,"mucosas":500,"organos_sentidos":10000,"piel_pelaje":10000,"ganglios_linfaticos":10000,
    "sistema_digestivo":10000,"sistema_respiratorio":10000,"sistema_endocrino":10000,
    "sistema_musculo_esqueletico":10000,"sistema_nervioso":10000,"sistema_urinario":10000,
    "sistema_reproductivo":10000,"palpacion_rectal":10000,"otros":10000,
}


def validar_inicio(datos: dict) -> tuple[bool, str | None]:
    try:
        peso = Decimal(str(datos.get("peso_kg", "")))
    except (InvalidOperation, TypeError):
        return False, "El peso es obligatorio y debe ser numérico."
    if not peso.is_finite() or peso <= 0 or peso > Decimal("999.99") or peso.as_tuple().exponent < -2:
        return False, "El peso debe estar entre 0.01 y 999.99 kg con máximo dos decimales."
    datos["peso_kg"] = peso
    pet_id = str(datos.get("id_mascota") or "").strip()
    if pet_id:
        try:
            datos["id_mascota"] = int(pet_id)
        except ValueError:
            return False, "La mascota seleccionada no es válida."
        if datos["id_mascota"] <= 0:
            return False, "La mascota seleccionada no es válida."
        for key in ("nombre_mascota_no_registrada","especie_no_registrada","sexo_no_registrado","edad_aproximada_no_registrada"):
            datos[key] = None
    else:
        datos["id_mascota"] = None
        nombre = (datos.get("nombre_mascota_no_registrada") or "").strip()
        especie = (datos.get("especie_no_registrada") or "").strip()
        if not nombre or len(nombre) > 100 or not especie or len(especie) > 50:
            return False, "Para una mascota no registrada, el nombre (100) y la especie (50) son obligatorios."
        datos["nombre_mascota_no_registrada"], datos["especie_no_registrada"] = nombre, especie
        sexo = (datos.get("sexo_no_registrado") or "").strip() or None
        edad = (datos.get("edad_aproximada_no_registrada") or "").strip() or None
        if (sexo and len(sexo) > 20) or (edad and len(edad) > 50):
            return False, "El sexo admite 20 caracteres y la edad aproximada 50."
        datos["sexo_no_registrado"], datos["edad_aproximada_no_registrada"] = sexo, edad
    try:
        datos["observaciones"] = (datos.get("observaciones") or "").strip() or None
    except AttributeError:
        return False, "Las observaciones no son válidas."
    return True, None


def _decimal_opcional(datos: dict, campo: str, maximo: str, decimales: int):
    valor = (datos.get(campo) or "").strip()
    if not valor:
        datos[campo] = None
        return None
    try:
        numero = Decimal(valor)
    except (InvalidOperation, TypeError):
        return f"{campo.replace('_',' ')} debe ser numérico."
    if not numero.is_finite() or abs(numero) > Decimal(maximo) or numero.as_tuple().exponent < -decimales:
        return f"{campo.replace('_',' ')} excede el rango de precisión permitido."
    datos[campo] = numero
    return None


def _entero_opcional(datos: dict, campo: str, minimo: int, maximo: int):
    valor = (datos.get(campo) or "").strip()
    if not valor:
        datos[campo] = None
        return None
    try:
        numero = int(valor)
    except (ValueError, TypeError):
        return f"{campo.replace('_',' ')} debe ser un número entero."
    if not minimo <= numero <= maximo:
        return f"{campo.replace('_',' ')} está fuera de rango."
    datos[campo] = numero
    return None


def _bool_opcional(datos: dict, campo: str):
    valor = datos.get(campo)
    if valor in (None, ""):
        datos[campo] = None
    elif valor is True or str(valor).lower() in {"true","1","si","sí"}:
        datos[campo] = True
    elif valor is False or str(valor).lower() in {"false","0","no"}:
        datos[campo] = False
    else:
        return f"El campo {campo.replace('_',' ')} no es válido."
    return None


def validar_datos_clinicos(datos: dict) -> tuple[bool, str | None]:
    try:
        peso = Decimal(str(datos.get("peso_kg", "")))
    except (InvalidOperation, TypeError):
        return False, "El peso es obligatorio y debe ser numérico."
    if not peso.is_finite() or peso <= 0 or peso > Decimal("999.99") or peso.as_tuple().exponent < -2:
        return False, "El peso debe estar entre 0.01 y 999.99 kg con máximo dos decimales."
    datos["peso_kg"] = peso
    obs = (datos.get("observaciones") or "").strip()
    datos["observaciones"] = obs or None
    if len(obs) > 100000:
        return False, "Las observaciones generales son demasiado extensas."
    anamnesis = datos.setdefault("anamnesis", {})
    examen = datos.setdefault("examen", {})
    for campo, limite in ANAMNESIS_TEXTOS.items():
        valor = (anamnesis.get(campo) or "").strip()
        if len(valor) > limite:
            return False, f"{campo.replace('_',' ')} admite hasta {limite} caracteres."
        anamnesis[campo] = valor or None
    for campo, limite in EXAMEN_TEXTOS.items():
        valor = (examen.get(campo) or "").strip()
        if len(valor) > limite:
            return False, f"{campo.replace('_',' ')} admite hasta {limite} caracteres."
        examen[campo] = valor or None
    for campo in ("esterilizado","vive_con_otros_animales"):
        error = _bool_opcional(anamnesis, campo)
        if error:
            return False, error
    error = _entero_opcional(anamnesis, "numero_partos", 0, 2147483647)
    if error:
        return False, error
    error = _entero_opcional(examen, "condicion_corporal", 1, 5)
    if error:
        return False, "La condición corporal debe ser un entero entre 1 y 5." if error else error
    for campo, maximo, decimals in (("temperatura_c","999.9",1),("tlcc_seg","999.99",2),
                                    ("trpc_seg","999.99",2),("porcentaje_deshidratacion","999.99",2)):
        error = _decimal_opcional(examen, campo, maximo, decimals)
        if error:
            return False, error
    for campo in ("frecuencia_cardiaca_l_min","frecuencia_respiratoria_r_min"):
        error = _entero_opcional(examen, campo, 0, 2147483647)
        if error:
            return False, error
    return True, None
