"""Menú contextual según el rol autenticado."""
from flask import session

_MENU = {
    "Administrador": [("Inicio", "usuarios.inicio"), ("Usuarios", "usuarios.gestion_usuarios"), ("Profesionales", "profesionales.listado"), ("Propietarios", "propietarios.listado"), ("Mascotas", "mascotas.listado"), ("Agenda", "citas.agenda")],
    "Recepcionista": [("Inicio", "usuarios.inicio"), ("Registrar persona", "usuarios.crear_usuario"), ("Propietarios", "propietarios.listado"), ("Mascotas", "mascotas.listado"), ("Agenda", "citas.agenda"), ("Solicitudes pendientes", "citas.pendientes"), ("Walk-in", "citas.walk_in")],
    "Profesional Veterinario": [("Inicio", "usuarios.inicio"), ("Mi agenda", "citas.agenda"), ("Citas en espera", "atenciones.en_espera"), ("Iniciar atención directa", "atenciones.iniciar_directa"), ("Mis atenciones", "atenciones.listado")],
    "Propietario": [("Inicio", "usuarios.inicio"), ("Mis datos", "propietarios.mis_datos"), ("Mis mascotas", "mascotas.listado"), ("Mis citas", "citas.agenda"), ("Solicitar cita", "citas.solicitar")],
}


def obtener_menu(rol: str | None = None) -> list[dict[str, str]]:
    return [{"label": label, "endpoint": endpoint} for label, endpoint in _MENU.get(rol or session.get("rol", ""), [])]


def registrar_contexto_navegacion(app):
    @app.context_processor
    def contexto_navegacion():
        from app.compartido.sesion_permisos import usuario_en_sesion
        return {"menu_navegacion": obtener_menu(), "current_user": usuario_en_sesion()}
