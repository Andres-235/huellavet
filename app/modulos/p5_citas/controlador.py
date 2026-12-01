"""Rutas para solicitud, agenda y operación de citas."""
import hmac
from datetime import date, datetime, timedelta

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from app.compartido.sesion_permisos import login_required, rol_requerido
from app.modulos.p5_citas import servicio

bp = Blueprint("citas", __name__, url_prefix="/citas")
_ROLES_AGENDA = ("Administrador", "Recepcionista", "Profesional Veterinario", "Propietario")


def _csrf_valido():
    esperado, enviado = session.get("csrf_token", ""), request.form.get("csrf_token", "")
    return bool(esperado and enviado and hmac.compare_digest(esperado, enviado))


def _pagina():
    try:
        return max(1, int(request.args.get("pagina", "1")))
    except ValueError:
        return 1


@bp.get("/")
@login_required
@rol_requerido(*_ROLES_AGENDA)
def agenda():
    filtros = {k: request.args.get(k, "")[:40] for k in ("estado", "desde", "hasta")}
    citas, total = servicio.listar_agenda(session["rol"], session["id_usuario"], filtros, _pagina())
    return render_template("p5_citas/agenda.html", citas=citas, filtros=filtros,
                           pagina=_pagina(), total=total, por_pagina=10, rol=session["rol"])


@bp.get("/pendientes")
@login_required
@rol_requerido("Recepcionista")
def pendientes():
    filtros = {"estado": "Pendiente de aprobación"}
    citas, total = servicio.listar_agenda("Recepcionista", session["id_usuario"], filtros, _pagina())
    from app.modulos.p2_profesionales.servicio import profesionales_vigentes
    return render_template("p5_citas/pendientes.html", citas=citas, profesionales=profesionales_vigentes(),
                           pagina=_pagina(), total=total, por_pagina=10)


def _formulario_opciones():
    return servicio.opciones_formulario(session["rol"], session["id_usuario"])


@bp.route("/solicitar", methods=["GET", "POST"])
@login_required
@rol_requerido("Propietario")
def solicitar():
    mascotas, personas, _ = _formulario_opciones()
    error = None
    if request.method == "POST":
        if not _csrf_valido():
            error = "La solicitud expiró. Vuelve a intentarlo."
        else:
            datos = {campo: request.form.get(campo, "") for campo in
                     ("id_mascota", "id_persona_acompanante", "fecha_programada", "hora_programada", "duracion_min", "tipo_cita", "motivo_consulta", "observaciones_cita")}
            ok, mensaje = servicio.solicitar_cita(session["id_usuario"], datos)
            if ok:
                flash(mensaje, "success")
                return redirect(url_for("citas.agenda"))
            error = mensaje
    return render_template("p5_citas/solicitar.html", mascotas=mascotas, personas=personas,
                           error=error, csrf_token=session.get("csrf_token", ""), today=date.today().isoformat())


@bp.post("/<int:id_cita>/cancelar")
@login_required
@rol_requerido("Propietario")
def cancelar(id_cita: int):
    if not _csrf_valido():
        flash("La solicitud expiró. Inténtalo de nuevo.", "danger")
    else:
        ok, mensaje = servicio.cancelar_propia(id_cita, session["id_usuario"], request.form.get("motivo", ""))
        flash(mensaje, "success" if ok else "danger")
    return redirect(url_for("citas.agenda"))


@bp.route("/walk-in", methods=["GET", "POST"])
@login_required
@rol_requerido("Recepcionista")
def walk_in():
    mascotas, personas, profesionales = _formulario_opciones()
    error = None
    if request.method == "POST":
        if not _csrf_valido():
            error = "La solicitud expiró. Vuelve a intentarlo."
        else:
            datos = {campo: request.form.get(campo, "") for campo in
                     ("id_mascota", "id_persona_solicitante", "id_persona_acompanante", "id_profesional", "fecha_programada", "hora_programada", "duracion_min", "tipo_cita", "motivo_consulta", "observaciones_cita")}
            ok, mensaje = servicio.crear_walk_in(session["id_usuario"], datos)
            if ok:
                flash(mensaje, "success")
                return redirect(url_for("citas.agenda"))
            error = mensaje
    return render_template("p5_citas/walk_in.html", mascotas=mascotas, personas=personas,
                           profesionales=profesionales, error=error, csrf_token=session.get("csrf_token", ""),
                           today=date.today().isoformat(), week_ago=(date.today()-timedelta(days=7)).isoformat(),
                           current_time=datetime.now().strftime("%H:%M"))


@bp.post("/<int:id_cita>/aprobar")
@login_required
@rol_requerido("Recepcionista")
def aprobar(id_cita: int):
    if not _csrf_valido():
        ok, mensaje = False, "La solicitud expiró. Inténtalo de nuevo."
    else:
        ok, mensaje = servicio.aprobar(id_cita, request.form.get("id_profesional", ""),
                                       request.form.get("fecha_programada", ""),
                                       request.form.get("hora_programada", ""),
                                       request.form.get("duracion_min", ""))
    flash(mensaje, "success" if ok else "danger")
    return redirect(url_for("citas.pendientes"))


@bp.post("/<int:id_cita>/rechazar")
@login_required
@rol_requerido("Recepcionista")
def rechazar(id_cita: int):
    if not _csrf_valido():
        ok, mensaje = False, "La solicitud expiró. Inténtalo de nuevo."
    else:
        ok, mensaje = servicio.rechazar(id_cita, request.form.get("motivo_rechazo", ""))
    flash(mensaje, "success" if ok else "danger")
    return redirect(url_for("citas.pendientes"))


@bp.route("/<int:id_cita>/editar", methods=["GET", "POST"])
@login_required
@rol_requerido("Recepcionista")
def editar(id_cita: int):
    cita = servicio.obtener_cita(id_cita)
    if not cita:
        return "Cita no encontrada", 404
    if cita["estado"] != "Programada":
        return "Solo se pueden modificar citas Programadas", 409
    _, _, profesionales = _formulario_opciones()
    error = None
    if request.method == "POST":
        if not _csrf_valido():
            error = "La solicitud expiró. Vuelve a intentarlo."
        else:
            datos = {campo: request.form.get(campo, "") for campo in
                     ("id_mascota", "id_profesional", "fecha_programada", "hora_programada", "duracion_min", "tipo_cita", "motivo_consulta", "observaciones_cita")}
            ok, mensaje = servicio.modificar_programada(id_cita, datos)
            if ok:
                flash(mensaje, "success")
                return redirect(url_for("citas.agenda"))
            error = mensaje
    return render_template("p5_citas/editar.html", cita=cita, profesionales=profesionales,
                           error=error, csrf_token=session.get("csrf_token", ""), today=date.today().isoformat())


@bp.post("/<int:id_cita>/llegada")
@login_required
@rol_requerido("Recepcionista")
def llegada(id_cita: int):
    ok, mensaje = servicio.registrar_llegada(id_cita) if _csrf_valido() else (False, "La solicitud expiró.")
    flash(mensaje, "success" if ok else "danger")
    return redirect(url_for("citas.agenda"))


@bp.post("/<int:id_cita>/inasistencia")
@login_required
@rol_requerido("Recepcionista")
def inasistencia(id_cita: int):
    ok, mensaje = servicio.registrar_inasistencia(id_cita) if _csrf_valido() else (False, "La solicitud expiró.")
    flash(mensaje, "success" if ok else "danger")
    return redirect(url_for("citas.agenda"))
