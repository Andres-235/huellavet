"""Inicialización de HuellaVet."""
from flask import Flask, redirect, url_for
from werkzeug.middleware.proxy_fix import ProxyFix


def create_app(config_object="app.config.Config"):
    app = Flask(__name__, template_folder="vistas", static_folder="static")
    app.config.from_object(config_object)
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

    from app.compartido.navegacion import registrar_contexto_navegacion
    from app.modulos.p1_usuarios.controlador import bp as usuarios_bp
    from app.modulos.p2_profesionales.controlador import bp as profesionales_bp
    from app.modulos.p3_propietarios.controlador import bp as propietarios_bp
    from app.modulos.p4_mascotas.controlador import bp as mascotas_bp
    from app.modulos.p5_citas.controlador import bp as citas_bp
    from app.modulos.p6_atencion_veterinaria.controlador import bp as atenciones_bp
    app.register_blueprint(usuarios_bp)
    app.register_blueprint(profesionales_bp)
    app.register_blueprint(propietarios_bp)
    app.register_blueprint(mascotas_bp)
    app.register_blueprint(citas_bp)
    app.register_blueprint(atenciones_bp)
    registrar_contexto_navegacion(app)

    @app.get("/")
    def index():
        return redirect(url_for("usuarios.inicio"))

    @app.get("/health")
    def health():
        return {"status": "ok", "service": "HuellaVet"}

    return app
