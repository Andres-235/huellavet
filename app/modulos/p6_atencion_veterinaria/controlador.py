"""Rutas de bandeja, formulario clínico y consulta de atenciones."""
import hmac

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from app.compartido.sesion_permisos import login_required, rol_requerido
from app.modulos.p6_atencion_veterinaria import servicio

bp = Blueprint("atenciones", __name__, url_prefix="/atenciones")


def _csrf_valido():
    esperado, enviado = session.get("csrf_token", ""), request.form.get("csrf_token", "")
    return bool(esperado and enviado and hmac.compare_digest(esperado, enviado))


def _pagina():
    try:
        return max(1, int(request.args.get("pagina", "1")))
    except ValueError:
        return 1


def _datos_clinicos():
    campos_anamnesis = ("dieta","enfermedades_previas","esterilizado","numero_partos","cirugias_previas",
        "esquema_vacunal","ultima_desparasitacion_producto","tratamientos_recientes","viajes_recientes",
        "vive_con_otros_animales","otros_animales_cuales","comportamiento_animal","motivo_consulta")
    campos_examen = ("condicion_corporal","temperatura_c","frecuencia_cardiaca_l_min","frecuencia_respiratoria_r_min",
        "tlcc_seg","trpc_seg","pulso","mucosas","porcentaje_deshidratacion","organos_sentidos","piel_pelaje",
        "ganglios_linfaticos","sistema_digestivo","sistema_respiratorio","sistema_endocrino",
        "sistema_musculo_esqueletico","sistema_nervioso","sistema_urinario","sistema_reproductivo","palpacion_rectal","otros")
    return {"peso_kg":request.form.get("peso_kg", ""),"observaciones":request.form.get("observaciones", ""),
            "anamnesis":{campo:request.form.get(f"anamnesis_{campo}", "") for campo in campos_anamnesis},
            "examen":{campo:request.form.get(f"examen_{campo}", "") for campo in campos_examen}}


@bp.get("/en-espera")
@login_required
@rol_requerido("Profesional Veterinario")
def en_espera():
    pagina = _pagina()
    profesional, citas, total = servicio.bandeja_en_espera(session["id_usuario"], pagina)
    return render_template("p6_atencion_veterinaria/en_espera.html", citas=citas, profesional=profesional,
                           pagina=pagina,total=total,por_pagina=10)


@bp.route("/cita/<int:id_cita>/iniciar", methods=["GET", "POST"])
@login_required
@rol_requerido("Profesional Veterinario")
def iniciar_cita(id_cita: int):
    cita = servicio.cita_en_espera_autorizada(session["id_usuario"], id_cita)
    if not cita:
        return "La cita no está disponible para iniciar atención", 409
    error = None
    if request.method == "POST":
        if not _csrf_valido():
            error = "La solicitud expiró. Vuelve a intentarlo."
        else:
            datos = {"peso_kg":request.form.get("peso_kg", ""),"observaciones":request.form.get("observaciones", "")}
            ok, mensaje, id_atencion = servicio.iniciar_desde_cita(session["id_usuario"], id_cita, datos)
            if ok:
                flash(mensaje, "success")
                return redirect(url_for("atenciones.editar", id_atencion=id_atencion))
            error = mensaje
    from app.modulos.p4_mascotas.servicio import obtener_mascota
    mascota = obtener_mascota(cita["id_mascota"])
    return render_template("p6_atencion_veterinaria/iniciar_cita.html", cita=cita, mascota=mascota,
                           error=error, csrf_token=session.get("csrf_token", ""))


@bp.route("/nueva", methods=["GET", "POST"])
@login_required
@rol_requerido("Profesional Veterinario")
def iniciar_directa():
    mascotas = servicio.mascotas_para_atencion(session["id_usuario"])
    error = None
    if request.method == "POST":
        if not _csrf_valido():
            error = "La solicitud expiró. Vuelve a intentarlo."
        else:
            datos = {campo:request.form.get(campo, "") for campo in
                     ("id_mascota","nombre_mascota_no_registrada","especie_no_registrada","sexo_no_registrado",
                      "edad_aproximada_no_registrada","peso_kg","observaciones")}
            ok, mensaje, id_atencion = servicio.iniciar_directa(session["id_usuario"], datos)
            if ok:
                flash(mensaje, "success")
                return redirect(url_for("atenciones.editar", id_atencion=id_atencion))
            error = mensaje
    return render_template("p6_atencion_veterinaria/iniciar_directa.html", mascotas=mascotas,
                           error=error, csrf_token=session.get("csrf_token", ""))


@bp.get("/")
@login_required
@rol_requerido("Profesional Veterinario")
def listado():
    atenciones, total = servicio.mis_atenciones(session["id_usuario"], _pagina())
    return render_template("p6_atencion_veterinaria/listado.html", atenciones=atenciones,
                           pagina=_pagina(), total=total, por_pagina=10)


@bp.route("/<int:id_atencion>/editar", methods=["GET", "POST"])
@login_required
@rol_requerido("Profesional Veterinario")
def editar(id_atencion: int):
    atencion = servicio.detalle_autorizado(id_atencion, session["rol"], session["id_usuario"])
    if not atencion:
        return "Atención no encontrada o sin permiso", 404
    if atencion["estado"] == "finalizada":
        return redirect(url_for("atenciones.detalle", id_atencion=id_atencion))
    error = None
    if request.method == "POST":
        if not _csrf_valido():
            error = "La solicitud expiró. Vuelve a intentarlo."
        else:
            datos = _datos_clinicos()
            accion = request.form.get("accion", "guardar")
            if accion == "finalizar":
                ok, mensaje = servicio.finalizar_atencion(session["id_usuario"], id_atencion, datos)
            else:
                ok, mensaje = servicio.guardar_evolucion(session["id_usuario"], id_atencion, datos)
            if ok:
                flash(mensaje, "success")
                return redirect(url_for("atenciones.detalle" if accion == "finalizar" else "atenciones.editar", id_atencion=id_atencion))
            error = mensaje
            atencion["peso_kg"] = datos.get("peso_kg", atencion["peso_kg"])
            atencion["observaciones"] = datos.get("observaciones")
            atencion["anamnesis"] = datos.get("anamnesis", {})
            atencion["examen"] = datos.get("examen", {})
    return render_template("p6_atencion_veterinaria/formulario_clinico.html", atencion=atencion,
                           error=error, csrf_token=session.get("csrf_token", ""))


@bp.get("/<int:id_atencion>")
@login_required
@rol_requerido("Administrador", "Profesional Veterinario", "Propietario")
def detalle(id_atencion: int):
    atencion = servicio.detalle_autorizado(id_atencion, session["rol"], session["id_usuario"])
    if not atencion:
        return "Atención no encontrada o sin permiso", 404
    return render_template("p6_atencion_veterinaria/detalle.html", atencion=atencion)
