"""Rutas para administración de mascotas y consulta propia de propietarios."""
import hmac

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from app.compartido.sesion_permisos import login_required, rol_requerido
from app.modulos.p4_mascotas import servicio

bp = Blueprint("mascotas", __name__, url_prefix="/mascotas")
_ROLES = ("Administrador", "Recepcionista", "Propietario")
_ROLES_GESTION = ("Administrador", "Recepcionista")


def _csrf_valido():
    token, enviado = session.get("csrf_token", ""), request.form.get("csrf_token", "")
    return bool(token and enviado and hmac.compare_digest(token, enviado))


def _persona_actual():
    from app.modulos.p1_usuarios.servicio import persona_id_de_usuario
    return persona_id_de_usuario(session["id_usuario"])


@bp.get("/")
@login_required
@rol_requerido(*_ROLES)
def listado():
    termino = request.args.get("q", "")[:100]
    try:
        pagina = max(1, int(request.args.get("pagina", "1")))
    except ValueError:
        pagina = 1
    owner_id = _persona_actual() if session.get("rol") == "Propietario" else None
    mascotas, total = servicio.listar_mascotas(termino, pagina, owner_id)
    return render_template("p4_mascotas/listado.html", mascotas=mascotas, termino=termino,
                           pagina=pagina, total=total, por_pagina=10, solo_lectura=session.get("rol") == "Propietario")


def _datos_formulario():
    datos = {campo: request.form.get(campo, "") for campo in
             ("id_persona_propietario", "nombre", "especie", "raza", "sexo", "fecha_nacimiento", "color", "microchip", "situacion", "observaciones")}
    if not datos["id_persona_propietario"]:
        datos["id_persona_propietario"] = None
    return datos


@bp.route("/nuevo", methods=["GET", "POST"])
@login_required
@rol_requerido(*_ROLES_GESTION)
def crear():
    from app.modulos.p3_propietarios.servicio import listar_personas_para_seleccion
    personas = listar_personas_para_seleccion()
    error = None
    if request.method == "POST":
        if not _csrf_valido():
            error = "La solicitud expiró. Vuelve a intentarlo."
        else:
            ok, mensaje = servicio.crear_mascota(_datos_formulario())
            if ok:
                flash(mensaje, "success")
                return redirect(url_for("mascotas.listado"))
            error = mensaje
    return render_template("p4_mascotas/formulario.html", mascota=None, personas=personas,
                           error=error, csrf_token=session.get("csrf_token", ""), accion="crear")


@bp.route("/<int:id_mascota>/editar", methods=["GET", "POST"])
@login_required
@rol_requerido(*_ROLES_GESTION)
def editar(id_mascota: int):
    mascota = servicio.obtener_mascota(id_mascota)
    if not mascota:
        return "Mascota no encontrada", 404
    if mascota["estado"] != "activo":
        return "Solo se pueden editar mascotas activas", 409
    from app.modulos.p3_propietarios.servicio import listar_personas_para_seleccion
    personas = listar_personas_para_seleccion()
    error = None
    if request.method == "POST":
        if not _csrf_valido():
            error = "La solicitud expiró. Vuelve a intentarlo."
        else:
            ok, mensaje = servicio.actualizar_mascota(id_mascota, _datos_formulario())
            if ok:
                flash(mensaje, "success")
                return redirect(url_for("mascotas.listado"))
            error = mensaje
    return render_template("p4_mascotas/formulario.html", mascota=mascota, personas=personas,
                           error=error, csrf_token=session.get("csrf_token", ""), accion="editar")


@bp.post("/<int:id_mascota>/baja")
@login_required
@rol_requerido(*_ROLES_GESTION)
def baja(id_mascota: int):
    if not _csrf_valido():
        flash("La solicitud expiró. Inténtalo de nuevo.", "danger")
    else:
        ok, mensaje = servicio.dar_baja(id_mascota, request.form.get("estado", ""),
                                        request.form.get("fecha_fallecimiento", ""),
                                        request.form.get("motivo_fallecimiento", ""))
        flash(mensaje, "success" if ok else "danger")
    return redirect(url_for("mascotas.listado"))


@bp.get("/<int:id_mascota>/historial")
@login_required
@rol_requerido("Administrador", "Profesional Veterinario", "Propietario")
def historial(id_mascota: int):
    mascota, atenciones = servicio.historial_autorizado(id_mascota, session.get("rol", ""), _persona_actual())
    if not mascota:
        return "Mascota no encontrada", 404
    return render_template("p4_mascotas/historial.html", mascota=mascota, atenciones=atenciones)
