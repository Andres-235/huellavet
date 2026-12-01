"""Validaciones del proceso de profesionales."""
from datetime import date
import re

TIPOS_CONTRATO = {"Término indefinido", "Término fijo", "Prestación de servicios", "Por obra o labor", "Otro"}

def validar_perfil(colegiatura: str, ids_especialidad: list[str]) -> tuple[bool, str | None]:
    colegiatura = (colegiatura or "").strip()
    if colegiatura and len(colegiatura) > 30:
        return False, "La matrícula profesional admite hasta 30 caracteres."
    if colegiatura and not re.fullmatch(r"[A-Za-z0-9./-]+", colegiatura):
        return False, "La matrícula contiene caracteres no permitidos."
    try:
        ids = [int(valor) for valor in ids_especialidad]
    except (TypeError, ValueError):
        return False, "Selecciona especialidades válidas."
    if not ids or any(valor <= 0 for valor in ids):
        return False, "Selecciona al menos una especialidad."
    if len(set(ids)) != len(ids):
        return False, "No repitas especialidades."
    return True, None


def validar_contrato(datos: dict) -> tuple[bool, str | None]:
    codigo = (datos.get("codigo") or "").strip()
    tipo = (datos.get("tipo") or "").strip()
    if not codigo or len(codigo) > 30 or not re.fullmatch(r"[A-Za-z0-9._/-]+", codigo):
        return False, "El código de contrato es obligatorio y admite hasta 30 caracteres alfanuméricos."
    if tipo not in TIPOS_CONTRATO:
        return False, "Selecciona un tipo de contrato válido."
    detalle = (datos.get("detalle_tipo") or "").strip()
    if detalle and len(detalle) > 250:
        return False, "El detalle del tipo de contrato admite hasta 250 caracteres."
    if tipo != "Otro":
        detalle = ""
    try:
        inicio = date.fromisoformat(datos.get("fecha_inicio", ""))
        fin = date.fromisoformat(datos["fecha_finalizacion"]) if datos.get("fecha_finalizacion") else None
    except ValueError:
        return False, "Las fechas del contrato no son válidas."
    if fin and fin < inicio:
        return False, "La fecha de finalización no puede ser anterior al inicio."
    if tipo == "Término indefinido" and fin:
        return False, "Un contrato a término indefinido no lleva fecha de finalización."
    if tipo != "Término indefinido" and not fin:
        return False, "Indica la fecha de finalización para este tipo de contrato."
    descripcion = (datos.get("descripcion") or "").strip()
    if detalle:
        descripcion = f"Detalle del tipo de contrato: {detalle}" + (f"\n\n{descripcion}" if descripcion else "")
    if len(descripcion) > 10000:
        return False, "La descripción del contrato es demasiado extensa."
    datos["codigo"], datos["tipo"] = codigo, tipo
    datos["fecha_inicio"], datos["fecha_finalizacion"] = inicio, fin
    datos["detalle_tipo"] = detalle or None
    datos["descripcion"] = descripcion or None
    return True, None
