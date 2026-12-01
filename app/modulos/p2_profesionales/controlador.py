"""Rutas de gestión de profesionales; acceso reservado a administradores."""
import hmac

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from app.compartido.sesion_permisos import login_required, rol_requerido
from app.modulos.p2_profesionales import servicio

bp = Blueprint("profesionales", __name__, url_prefix="/profesionales")


def _csrf_valido() -> bool:
    esperado = session.get("csrf_token", "")
    enviado = request.form.get("csrf_token", "")
    return bool(esperado and enviado and hmac.compare_digest(esperado, enviado))


@bp.get("/")
@login_required
@rol_requerido("Administrador")
def listado():
    termino = request.args.get("q", "")[:100]
    try:
        pagina = max(1, int(request.args.get("pagina", "1")))
    except ValueError:
        pagina = 1
    profesionales, total = servicio.listar(termino, pagina)
    return render_template("p2_profesionales/listado.html", profesionales=profesionales,
                           termino=termino, pagina=pagina, total=total, por_pagina=10)


@bp.route("/nuevo", methods=["GET", "POST"])
@login_required
@rol_requerido("Administrador")
def crear():
    candidatos, especialidades = servicio.opciones_formulario()
    error = None
    if request.method == "POST":
        if not _csrf_valido():
            error = "La solicitud expiró. Vuelve a intentarlo."
        else:
            contrato = {campo: request.form.get(campo, "") for campo in
                        ("codigo", "tipo", "detalle_tipo", "fecha_inicio", "fecha_finalizacion", "descripcion")}
            try:
                id_persona = int(request.form.get("id_persona", ""))
            except ValueError:
                id_persona = 0
            ok, mensaje = servicio.registrar_perfil(id_persona, request.form.get("colegiatura", ""),
                request.form.get("observaciones", ""), session["id_usuario"],
                request.form.getlist("especialidades"), contrato)
            if ok:
                flash(mensaje, "success")
                return redirect(url_for("profesionales.listado"))
            error = mensaje
    return render_template("p2_profesionales/formulario.html", candidatos=candidatos,
                           especialidades=especialidades, error=error,
                           csrf_token=session.get("csrf_token", ""))


@bp.route("/<int:id_profesional>/contrato", methods=["GET", "POST"])
@login_required
@rol_requerido("Administrador")
def nuevo_contrato(id_profesional: int):
    error = None
    if request.method == "POST":
        if not _csrf_valido():
            error = "La solicitud expiró. Vuelve a intentarlo."
        else:
            contrato = {campo: request.form.get(campo, "") for campo in
                        ("codigo", "tipo", "detalle_tipo", "fecha_inicio", "fecha_finalizacion", "descripcion")}
            ok, mensaje = servicio.registrar_contrato(id_profesional, contrato)
            if ok:
                flash(mensaje, "success")
                return redirect(url_for("profesionales.listado"))
            error = mensaje
    return render_template("p2_profesionales/contrato_formulario.html", error=error,
                           id_profesional=id_profesional, csrf_token=session.get("csrf_token", ""))
