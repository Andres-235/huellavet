"""Rutas HTTP de autenticación, inicio y cambio de contraseña."""
import hmac
import secrets

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from app.compartido.sesion_permisos import login_required, rol_requerido
from app.modulos.p1_usuarios import servicio

bp = Blueprint("usuarios", __name__)


def _token_csrf() -> str:
    token = session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["csrf_token"] = token
    return token


def _csrf_valido() -> bool:
    enviado = request.form.get("csrf_token", "")
    esperado = session.get("csrf_token", "")
    return bool(enviado and esperado and hmac.compare_digest(enviado, esperado))


@bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("id_usuario"):
        return redirect(url_for("usuarios.inicio"))
    error = False
    if request.method == "POST":
        if not _csrf_valido():
            error = True
        else:
            usuario, mensaje = servicio.autenticar(request.form.get("username", ""), request.form.get("password", ""))
            if usuario:
                session.clear()
                session["id_usuario"] = usuario["id_usuario"]
                session["username"] = usuario["username"]
                session["nombre"] = f"{usuario['nombres']} {usuario['apellidos']}"
                session["rol"] = usuario["rol"]
                session["usuario"] = {
                    "id_usuario": usuario["id_usuario"],
                    "id_persona": usuario["id_persona"],
                    "username": usuario["username"],
                    "nombre": f"{usuario['nombres']} {usuario['apellidos']}",
                    "rol": usuario["rol"],
                }
                _token_csrf()
                return redirect(url_for("usuarios.inicio"))
            error = True
    if error:
        flash("No fue posible iniciar sesión. Verifica tus datos e inténtalo de nuevo.", "error")
    return render_template("p1_usuarios/login.html", error=error, csrf_token=_token_csrf())


@bp.get("/inicio")
@login_required
def inicio():
    usuario = session.get("usuario") or {
        "id_usuario": session.get("id_usuario"),
        "id_persona": session.get("id_persona"),
        "nombre": session.get("nombre", ""),
        "rol": session.get("rol", ""),
    }
    usuario["rol"] = session.get("rol", usuario.get("rol", ""))
    session["usuario"] = usuario
    rol = usuario.get("rol", usuario.get("nombre_rol", ""))
    id_persona = usuario.get("id_persona")
    from .servicio import obtener_resumen_inicio
    from datetime import date
    resumen, citas = obtener_resumen_inicio(rol, id_persona)
    return render_template(
        "p1_usuarios/inicio.html",
        usuario=usuario,
        resumen=resumen or {},
        citas=citas or [],
        citas_resumen=citas or [],
        fecha_actual=date.today().strftime("%d/%m/%Y"),
        dashboard_kpis=[],
    )


@bp.post("/logout")
@login_required
def logout():
    if not _csrf_valido():
        return "Solicitud no válida", 400
    session.clear()
    flash("La sesión se cerró correctamente.", "success")
    return redirect(url_for("usuarios.login"))


@bp.route("/cambiar-contrasena", methods=["GET", "POST"])
@login_required
def cambiar_contrasena():
    error = None
    if request.method == "POST":
        if not _csrf_valido():
            error = "La solicitud expiró. Inténtalo de nuevo."
        else:
            correcto, mensaje = servicio.cambiar_contrasena(
                session["id_usuario"], request.form.get("contrasena_actual", ""),
                request.form.get("contrasena_nueva", ""), request.form.get("confirmacion", ""),
            )
            if correcto:
                flash(mensaje, "success")
                return redirect(url_for("usuarios.inicio"))
            error = mensaje
    return render_template("p1_usuarios/cambiar_contrasena.html", error=error, csrf_token=_token_csrf())


@bp.get("/usuarios")
@login_required
@rol_requerido("Administrador")
def gestion_usuarios():
    termino = request.args.get("q", "")[:100]
    try:
        pagina = max(1, int(request.args.get("pagina", "1")))
    except ValueError:
        pagina = 1
    usuarios, total = servicio.listar_usuarios(termino, pagina)
    roles = servicio.roles_disponibles()
    return render_template("p1_usuarios/usuarios.html", usuarios=usuarios, roles=roles,
                           termino=termino, pagina=pagina, total=total, por_pagina=10)


@bp.route("/usuarios/nuevo", methods=["GET", "POST"])
@login_required
@rol_requerido("Administrador", "Recepcionista")
def crear_usuario():
    rol_actor = session.get("rol")
    roles = (sorted(servicio.ROLES_INTERNOS) if rol_actor == "Administrador" else [servicio.ROL_PROPIETARIO])
    error = None
    if request.method == "POST":
        if not _csrf_valido():
            error = "La solicitud expiró. Vuelve a intentarlo."
        else:
            persona = {campo: request.form.get(campo, "") for campo in (
                "tipo_documento", "numero_documento", "nombres", "apellidos", "telefono_principal",
                "telefono_secundario", "correo")}
            ok, mensaje = servicio.crear_cuenta(persona, request.form.get("username", ""),
                request.form.get("password", ""), request.form.get("rol", ""),
                session["id_usuario"], rol_actor or "")
            if ok:
                flash(mensaje, "success")
                return redirect(url_for("usuarios.gestion_usuarios") if rol_actor == "Administrador" else url_for("usuarios.inicio"))
            error = mensaje
    return render_template("p1_usuarios/usuario_formulario.html", roles=roles, error=error,
                           csrf_token=_token_csrf(), rol_actor=rol_actor)


@bp.post("/usuarios/<int:id_usuario>/actualizar")
@login_required
@rol_requerido("Administrador")
def actualizar_usuario(id_usuario: int):
    if not _csrf_valido():
        flash("La solicitud expiró. Inténtalo de nuevo.", "danger")
        return redirect(url_for("usuarios.gestion_usuarios"))
    try:
        id_rol = int(request.form.get("id_rol", ""))
    except ValueError:
        flash("Rol no válido.", "danger")
        return redirect(url_for("usuarios.gestion_usuarios"))
    ok, mensaje = servicio.actualizar_cuenta(id_usuario, id_rol, request.form.get("estado", ""), session["id_usuario"])
    flash(mensaje, "success" if ok else "danger")
    return redirect(url_for("usuarios.gestion_usuarios"))
