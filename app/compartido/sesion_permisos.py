"""Autenticación de sesión y autorización por rol."""
from functools import wraps

from flask import g, redirect, session, url_for


def _refrescar_usuario_sesion():
    """Lee rol y estado actuales una vez por petición, sin confiar en la cookie."""
    id_usuario = session.get("id_usuario")
    if not id_usuario:
        return None
    cache = getattr(g, "usuario_sesion_vigente", None)
    if cache and cache.get("id_usuario") == id_usuario:
        return cache
    from app.modulos.p1_usuarios import repositorio
    usuario = repositorio.datos_vigentes_sesion(id_usuario)
    if not usuario or usuario["estado"] != "activo":
        session.clear()
        g.usuario_sesion_vigente = None
        return None
    session["id_rol"] = usuario["id_rol"]
    session["rol"] = usuario["rol"]
    g.usuario_sesion_vigente = usuario
    return usuario


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not _refrescar_usuario_sesion():
            return redirect(url_for("usuarios.login"))
        return view(*args, **kwargs)
    return wrapped


def rol_requerido(*roles):
    """Restringe la vista a uno o más nombres de rol exactos."""
    if len(roles) == 1 and not isinstance(roles[0], str):
        roles = tuple(roles[0])

    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            usuario = _refrescar_usuario_sesion()
            if not usuario:
                return redirect(url_for("usuarios.login"))
            rol_actual = usuario["rol"]
            if rol_actual not in roles:
                return "Acceso denegado", 403
            return view(*args, **kwargs)
        return wrapped
    return decorator


def usuario_en_sesion() -> dict | None:
    if not session.get("id_usuario"):
        return None
    return {"id_usuario": session["id_usuario"], "username": session.get("username", ""),
            "nombre": session.get("nombre", ""), "rol": session.get("rol", "")}
