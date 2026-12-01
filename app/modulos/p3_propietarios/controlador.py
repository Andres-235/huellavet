"""Rutas de propietarios: gestión administrativa y consulta propia."""
import hmac

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from app.compartido.sesion_permisos import login_required, rol_requerido
from app.modulos.p3_propietarios import servicio

bp = Blueprint("propietarios", __name__, url_prefix="/propietarios")


def _csrf_valido():
    token, enviado = session.get("csrf_token", ""), request.form.get("csrf_token", "")
    return bool(token and enviado and hmac.compare_digest(token, enviado))


@bp.get("/")
@login_required
@rol_requerido("Administrador", "Recepcionista")
def listado():
    termino = request.args.get("q", "")[:100]
    try:
        pagina = max(1, int(request.args.get("pagina", "1")))
    except ValueError:
        pagina = 1
    propietarios, total = servicio.listar_propietarios(termino, pagina)
    return render_template("p3_propietarios/listado.html", propietarios=propietarios,
                           termino=termino, pagina=pagina, total=total, por_pagina=10)


@bp.route("/<int:id_persona>/editar", methods=["GET", "POST"])
@login_required
@rol_requerido("Administrador", "Recepcionista")
def editar(id_persona: int):
    persona = servicio.obtener_persona(id_persona)
    if not persona:
        return "Persona no encontrada", 404
    from app.modulos.p4_mascotas.servicio import listar_ids_propietarios
    if id_persona not in listar_ids_propietarios():
        return "La persona no está asociada como propietaria", 404
    error = None
    if request.method == "POST":
        if not _csrf_valido():
            error = "La solicitud expiró. Vuelve a intentarlo."
        else:
            datos = {campo: request.form.get(campo, "") for campo in
                     ("tipo_documento", "numero_documento", "nombres", "apellidos", "telefono_principal", "telefono_secundario", "correo")}
            ok, mensaje = servicio.editar_propietario(id_persona, datos)
            if ok:
                flash(mensaje, "success")
                return redirect(url_for("propietarios.listado"))
            error = mensaje
    return render_template("p3_propietarios/formulario.html", persona=persona, error=error,
                           csrf_token=session.get("csrf_token", ""))


@bp.get("/mis-datos")
@login_required
@rol_requerido("Propietario")
def mis_datos():
    from app.modulos.p1_usuarios.servicio import persona_id_de_usuario
    persona_id = persona_id_de_usuario(session["id_usuario"])
    persona = servicio.obtener_persona(persona_id) if persona_id else None
    if not persona:
        return "No se encontraron datos personales", 404
    return render_template("p3_propietarios/mis_datos.html", persona=persona)
