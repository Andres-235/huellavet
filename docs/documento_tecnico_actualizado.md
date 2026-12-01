# HuellaVet — Documento técnico actualizado

**Versión documental:** actualización del 24 de noviembre de 2026  
**Cobertura de esta revisión:** marco legal, introducción, alcance, arquitectura y tecnologías, los seis procesos (P1–P6) y los 39 casos de uso (CU_01–CU_39).

> Este documento describe el diseño y el comportamiento implementado en el código y en `database/schema.sql`. La referencia a protección de datos expresa el marco que debe observar el sistema; no constituye una certificación de cumplimiento legal.

## 1. Marco legal

HuellaVet trata datos personales de propietarios, acompañantes, usuarios y profesionales, además de información de mascotas y registros de atención veterinaria. Para el tratamiento de datos personales en Colombia se toma como marco general la **Ley Estatutaria 1581 de 2012**, que reconoce los derechos de conocer, actualizar y rectificar información personal, define principios y establece deberes para responsables y encargados. Su reglamentación parcial incluye el **Decreto 1377 de 2013**, con las modificaciones y disposiciones reglamentarias posteriores aplicables. [Ley 1581 de 2012 — Gestor Normativo de Función Pública](https://www.funcionpublica.gov.co/eva/gestornormativo/norma.php?i=49981) · [Decreto 1377 de 2013 — Gestor Normativo de Función Pública](https://www.funcionpublica.gov.co/eva/gestornormativo/norma.php?i=53646)

El diseño aplica control de acceso por autenticación y rol, limita las consultas de propietarios a sus propios datos y mascotas, almacena las contraseñas como hashes de Werkzeug y valida permisos en el servidor. En rutas protegidas, los decoradores vuelven a consultar en PostgreSQL el estado y el rol vigente del usuario; un cambio de rol o la desactivación se refleja en la siguiente petición.

El esquema no contiene una tabla de consentimiento o una bitácora universal de tratamiento. Por eso, los controles técnicos descritos no sustituyen la autorización, los avisos, las políticas de tratamiento, la atención de consultas/reclamos ni otros procedimientos que deba definir el responsable de la información. La auditoría se limita a las columnas de fecha y usuario que existen realmente en cada tabla; no se inventan columnas para completar esos registros.

## 2. Introducción

HuellaVet es un sistema web para gestionar la operación de una clínica veterinaria: usuarios, profesionales, propietarios, mascotas, citas y atenciones. La interfaz se presenta mediante páginas HTML renderizadas por Flask/Jinja2. El navegador envía formularios al servidor, el servidor autentica y autoriza la operación, los servicios aplican reglas del caso de uso y los repositorios ejecutan SQL parametrizado en PostgreSQL.

El sistema es un monolito modular. La organización en seis procesos de negocio mantiene las responsabilidades separadas dentro de una aplicación Flask. La información de una persona se conserva en `PERSONA`; el rol de propietario se determina por la relación de esa persona con una o más filas de `MASCOTA`. **No existe una tabla `PROPIETARIO`**.

## 3. Alcance funcional de esta actualización

Este documento cubre los seis procesos implementados:

- **P1 — Usuarios (CU_01–CU_08):** gestión de personas y cuentas, autenticación, cierre de sesión, cambio de contraseña y gestión de roles/estados de cuenta.
- **P2 — Profesionales (CU_09–CU_13):** creación del perfil veterinario asociado a una persona, asignación de especialidades y registro y vigencia de contratos.
- **P3 — Propietarios (CU_14–CU_18):** búsqueda y edición administrativa de los datos de personas asociadas como propietarias a mascotas y consulta de solo lectura de los datos propios.
- **P4 — Mascotas (CU_19–CU_24):** alta, edición, consulta, baja lógica e historial clínico de las fichas de mascota.
- **P5 — Citas (CU_25–CU_33):** solicitud, aprobación, rechazo, modificación, cancelación, llegada, inasistencia, walk-in y consulta de agenda.
- **P6 — Atención Veterinaria (CU_34–CU_39):** apertura de la atención, registro clínico, cierre y consulta del detalle.

Los registros de P1 y P3 usan la misma entidad `PERSONA`. La creación de una cuenta puede crear en una transacción la persona y el usuario asociado. Una persona propietaria sin cuenta de acceso puede existir en `PERSONA` y asociarse a una mascota; las pantallas de selección consultan personas desde ese mismo origen.

## 4. Arquitectura y tecnologías

### 4.1 Arquitectura

El sistema sigue MVC por capas, con reglas de comunicación entre procesos:

| Capa | Ubicación | Responsabilidad |
|---|---|---|
| Vista | `app/vistas/` | HTML/Jinja2 y Bootstrap 5; presenta formularios, listados y mensajes. No ejecuta SQL ni reglas de negocio. |
| Controlador | `app/modulos/pX_.../controlador.py` | Define rutas y Blueprints, valida la petición HTTP, comprueba CSRF en operaciones de formulario, invoca servicios y renderiza vistas o redirige. |
| Servicio | `app/modulos/pX_.../servicio.py` | Ejecuta reglas de negocio, valida transiciones y coordina dependencias entre procesos mediante otros servicios. |
| Repositorio | `app/modulos/pX_.../repositorio.py` | Ejecuta consultas PostgreSQL parametrizadas con psycopg 3. Es la única capa del módulo que contiene SQL. |
| Validaciones | `app/modulos/pX_.../validaciones.py` | Comprueba formatos, campos obligatorios, longitudes, rangos y catálogos cerrados antes de escribir. |

La infraestructura común está en `app/compartido/`: conexión PostgreSQL, decoradores de sesión/roles y navegación dinámica. Los módulos P1–P6 están bajo `app/modulos/`; sus plantillas se separan en `app/vistas/p1_usuarios/` a `app/vistas/p6_atencion_veterinaria/`. La fábrica Flask registra los Blueprints de los procesos.

Un proceso no incorpora SQL sobre las tablas de otro proceso. Cuando necesita un dato o una transición ajenos, llama al servicio del proceso propietario de esa operación. Por ejemplo, la autorización de sesión consulta P1; la creación de un perfil profesional usa P2; y P3 determina el conjunto de personas propietarias mediante el servicio de mascotas, sin crear una tabla `PROPIETARIO`.

### 4.2 Tecnologías

- **Lenguaje y servidor:** Python 3.11 o superior, Flask y Jinja2.
- **Interfaz:** Bootstrap 5 y `app/static/css/huellavet.css`; no se usa Tailwind CSS. El fondo general aplica `--hv-bg: #F5F7F8`, las tarjetas usan `--hv-surface: #FFFFFF` y los controles enfocados muestran borde primario de 2 px, halo y fondo `#FAFCFC`.
- **Base de datos:** PostgreSQL 15 o superior, con nombres de tablas y columnas definidos en `database/schema.sql`.
- **Acceso a datos:** psycopg 3 y sentencias parametrizadas con `%s`; no se usa ORM.
- **Configuración:** `app/config.py` carga variables del archivo `.env`; `.env.example` documenta las variables requeridas. `app/compartido/conexion.py` crea conexiones psycopg a partir de `DATABASE_URL` o de los campos `DB_*`.
- **Contraseñas:** `werkzeug.security.generate_password_hash` y `check_password_hash`. La contraseña nunca se compara ni se almacena como texto plano en la tabla `USUARIO`.

### 4.3 Autenticación y permisos

La sesión conserva el identificador del usuario y datos de presentación. `login_required` y `rol_requerido` consultan el usuario vigente en PostgreSQL en cada petición protegida, actualizan el rol de sesión y rechazan cuentas inactivas. Los formularios con escritura incluyen un token CSRF de sesión comprobado en el servidor. La autenticación solo acepta usuarios cuyo `USUARIO.estado` sea `activo` y presenta un mensaje genérico cuando las credenciales no se validan.

## 5. Modelo de datos

El esquema no declara una tabla `PROPIETARIO`. Las relaciones principales son:

- `PERSONA`: datos de identificación y contacto. `tipo_documento` y `numero_documento` pueden ser ambos `NULL`; si uno se informa, el otro también. Un índice único parcial evita duplicar el par informado.
- `ROL`: catálogo de nombres de rol. El sistema usa `Administrador`, `Recepcionista`, `Profesional Veterinario` y `Propietario`.
- `USUARIO`: cuenta ligada de forma única a una persona, con `username`, `password_hash`, rol y estado. Incluye `fecha_creacion`, `fecha_modificacion` y `usuario_creacion` según el esquema.
- `PROFESIONAL`: perfil veterinario único por persona, número de colegiatura opcional y usuario que registra el perfil.
- `ESPECIALIDAD` y `PROFESIONAL_ESPECIALIDAD`: catálogo y asociación de varias especialidades a un profesional.
- `CONTRATO` y `PROFESIONAL_CONTRATO`: datos contractuales y relación entre profesional y contratos.
- `MASCOTA.id_persona_propietario`: relación que permite identificar personas propietarias; admite `NULL` para mascotas rescatadas.
- `MASCOTA`: ficha de la mascota. `situacion` es obligatoria y describe el estado del animal en el centro; el peso no se guarda aquí, sino en `ATENCION.peso_kg`.
- `CITA`: fecha y hora de la cita, duración, tipo, estado, motivo de consulta, observaciones, motivos de cancelación y rechazo, `hora_llegada` y el indicador `es_sin_programacion_previa`.
- `ATENCION`: fecha, horas de inicio y fin, `peso_kg`, observaciones y estado. Admite atenciones de mascotas no registradas mediante `nombre_mascota_no_registrada` y `especie_no_registrada`.
- `ANAMNESIS` y `EXAMEN_FISICO_GENERAL`: registro clínico de la atención, en relación uno a uno con `ATENCION` mediante `id_atencion`.
- El esquema tiene 13 tablas y cuatro restricciones `CHECK`: `CK_PERSONA_DOCUMENTO_COMPLETO`, `CK_ATENCION_IDENTIFICACION_MASCOTA`, `CK_ATENCION_CITA_REQUIERE_MASCOTA` y `CK_EXAMEN_CONDICION_CORPORAL`. Los índices únicos parciales `UQ_PERSONA_documento` y `UQ_ATENCION_CITA_NO_NULA` permiten convivir valores `NULL` sin duplicarlos.

No se atribuyen columnas de auditoría a `PERSONA`, `CONTRATO` o las tablas de relación cuando no existen en `schema.sql`.

## 6. Proceso 1 — Usuarios (CU_01–CU_08)

### 6.1 Personas y creación de cuentas

El Administrador puede crear cuentas con rol `Administrador`, `Recepcionista` o `Profesional Veterinario`. El Recepcionista puede registrar a una persona y crear una cuenta con rol `Propietario`. La operación que crea una cuenta inserta `PERSONA` y `USUARIO` en el mismo flujo transaccional; la clave inicial se transforma con Werkzeug antes de guardar `password_hash`.

La identificación es opcional, pero `tipo_documento` y `numero_documento` deben diligenciarse juntos. Los límites de longitudes y el formato básico del correo se comprueban en servidor. El esquema permite personas sin documento, por ejemplo menores de edad o personas acompañantes.

### 6.2 Consulta y mantenimiento de cuentas

El Administrador dispone de un listado paginado y búsqueda por nombre o username. Desde el listado puede cambiar rol y estado (`activo` o `inactivo`). La autorización se vuelve a comprobar en PostgreSQL al procesar la operación; el servicio impide que el administrador que opera se quite a sí mismo el rol de Administrador o desactive su propia cuenta.

El rol `Profesional Veterinario` en `USUARIO` habilita el acceso como profesional; el perfil de negocio se completa en P2. El usuario propietario consulta sus datos personales en modo solo lectura mediante P3. El Recepcionista puede crear su cuenta desde P1.

### 6.3 Inicio y cierre de sesión, cambio de contraseña

El inicio busca el username, verifica el hash con `check_password_hash` y exige `estado = 'activo'`. Si se autentica correctamente, registra `ultimo_acceso` y reinicia el contador de intentos fallidos que existe en `USUARIO`. El mensaje de fallo no revela si el username existe. El cierre elimina los datos de sesión. El cambio de contraseña exige la contraseña actual y valida confirmación, longitud y combinación de caracteres antes de generar un nuevo hash.

Al autenticar un usuario profesional se aplica la regla de vigencia descrita en P2. Los decoradores vuelven a consultar rol y estado actual para que una revocación o desactivación realizada por un Administrador surta efecto en la siguiente petición protegida.

## 7. Proceso 2 — Profesionales (CU_09–CU_13)

### 7.1 Perfil profesional

El Administrador registra un perfil `PROFESIONAL` para una persona con una cuenta activa de rol `Profesional Veterinario`. El perfil se asocia una sola vez a la persona; `numero_colegiatura` es único cuando se informa y puede ser nulo, conforme a `schema.sql`. Si una persona vuelve a trabajar, se conserva el `id_profesional` existente y se agrega otro contrato, en lugar de duplicar su perfil.

### 7.2 Especialidades

Durante el registro del perfil se asigna al menos una especialidad y se admiten varias. Los valores proceden de `ESPECIALIDAD`; el repositorio inserta las relaciones en `PROFESIONAL_ESPECIALIDAD`, que impide duplicar la misma relación por su clave primaria compuesta. El seed del proyecto proporciona cinco especialidades iniciales, pero el catálogo válido en operación es la tabla PostgreSQL.

### 7.3 Contratos y vigencia

El perfil inicial se guarda junto con su contrato y sus especialidades. Los contratos posteriores se asocian mediante `PROFESIONAL_CONTRATO`. El formulario y el servidor limitan `tipo_contrato` a:

1. `Término indefinido`
2. `Término fijo`
3. `Prestación de servicios`
4. `Por obra o labor`
5. `Otro`

Para `Otro`, un detalle opcional se incorpora a `CONTRATO.descripcion`; el esquema no tiene una columna `detalle_tipo_contrato`. Un contrato indefinido no lleva `fecha_finalizacion`. Los otros tipos requieren fecha final y esta no puede ser anterior a `fecha_inicio`.

La sincronización de vencimientos marca inactivo el vínculo de un contrato cuya fecha final ya pasó. Si el profesional no conserva contrato con `fecha_finalizacion IS NULL OR fecha_finalizacion >= CURRENT_DATE`, se inactiva su cuenta. La consulta de profesionales disponibles aplica esta sincronización y solo entrega perfiles con cuenta activa y al menos un contrato dentro de esa condición. El Administrador puede registrar un nuevo contrato para reactivar una cuenta veterinaria asociada.

El listado de profesionales es paginado y muestra matrícula, especialidades, estado de cuenta y existencia de contrato vigente. El perfil profesional registra `usuario_registro`; el esquema no incorpora auditoría universal para `CONTRATO` ni para la tabla de relación contractual.

## 8. Proceso 3 — Propietarios (CU_14–CU_18)

### 8.1 Identidad de propietario

Un propietario es una fila de `PERSONA` asociada a una o más mascotas mediante `MASCOTA.id_persona_propietario`. La aplicación no crea ni consulta una entidad o tabla `PROPIETARIO`. `NULL` en `id_persona_propietario` representa una mascota rescatada sin propietario asociado.

La creación de una persona propietaria y su cuenta de acceso se realiza desde P1 por el Recepcionista. El acceso al perfil de propietario se deriva de la persona vinculada al `USUARIO`; para la búsqueda administrativa, P3 obtiene los identificadores propietarios a través del servicio P4 y lee los datos personales desde `PERSONA`.

### 8.2 Búsqueda, edición y consulta propia

Administrador y Recepcionista pueden buscar personas que actualmente estén asociadas a mascotas, paginar resultados y editar nombre, documento y datos de contacto. La edición vuelve a validar que tipo y número de documento sean ambos nulos o ambos informados y controla el índice único parcial de documentos.

El propietario autenticado puede consultar **Mis datos** en modo solo lectura. No edita `PERSONA` desde su cuenta; las correcciones se solicitan a Recepción. La asociación, el alta y la edición de mascotas se realizan en P4 y se guardan únicamente en las columnas existentes de `MASCOTA`.

## 9. Proceso 4 — Mascotas (CU_19–CU_24)

### 9.1 Alta y edición de la ficha

Administrador y Recepcionista gestionan las mascotas. La ficha se guarda en `MASCOTA`, que
identifica a la persona propietaria mediante `id_persona_propietario`; ese vínculo admite `NULL`
para animales rescatados sin dueño registrado. Son obligatorios el nombre, la especie, el sexo y
la `situacion`, que describe el estado de la mascota en el centro —adopción, rescate, tránsito u
hospitalización— y no un catálogo cerrado. La especie se registra como texto libre y el sexo
admite `Macho`, `Hembra` o `No especificado`. El microchip es opcional y único cuando se
informa; el `estado` de la ficha se inicia en `activo` y admite `inactivo` o `fallecido`. El
peso no forma parte de la ficha: se mide y se conserva en cada atención, en `ATENCION.peso_kg`.

El formulario y el servidor comprueban longitudes, la fecha de nacimiento no futura, el formato
del microchip y la no duplicación de este. El propietario es una persona ya registrada en
`PERSONA`; la aplicación no valida contra una tabla de propietarios porque no existe.

### 9.2 Baja lógica

La baja se registra en `MASCOTA.estado` y nunca elimina información. Se admiten `inactivo` y
`fallecido`. El fallecimiento exige `fecha_fallecimiento` y `motivo_fallecimiento`. No se puede
dar de baja una mascota que tenga citas en estado `Programada` o `En espera`: el sistema informa
que existen y bloquea la operación.

### 9.3 Consulta e historial

El listado general filtra por texto, especie y estado, con paginación. El propietario autenticado
consulta únicamente las mascotas asociadas a su persona, en modo de solo lectura. El historial
consulta las atenciones de una mascota con su fecha, peso, profesional y estado, y respeta la
misma autorización: el profesional y el administrador ven la ficha completa; el propietario, solo
las atenciones de sus propias mascotas.

## 10. Proceso 5 — Citas (CU_25–CU_33)

### 10.1 Estados y transiciones

`CITA.estado` es texto sin restricción de catálogo en el esquema; el servidor reconoce ocho
estados: `Pendiente de aprobación`, `Programada`, `En espera`, `En atención`, `Atendida`,
`Cancelada`, `No asistió` y `Rechazada`. Una solicitud del propietario nace `Pendiente de
aprobación` y solo Recepción la aprueba —queda `Programada`— o la rechaza —queda `Rechazada` con
`motivo_rechazo` obligatorio—. Al llegar el paciente la cita pasa de `Programada` a `En espera`
y se registra `hora_llegada`. El profesional la mueve a `En atención` y, al cerrar la atención, a
`Atendida`. El propietario puede cancelar su propia cita mientras esté `Pendiente de aprobación`
o `Programada`, y el sistema exige `motivo_cancelacion`. Una cita `Programada` cuya fecha y hora
ya pasaron puede marcarse `No asistió`, desde la bandeja de seguimiento.

### 10.2 Solicitud y agenda

La solicitud requiere mascota, profesional, fecha, hora, duración, tipo de cita y motivo de
consulta. La fecha no puede estar en el pasado y la duración se valida entre 5 y 240 minutos. El
`tipo_cita` se limita a `Consulta general`, `Vacunación`, `Cirugía`, `Control`, `Emergencia` y
`Otro` mediante una restricción `CHECK`. No se admiten citas superpuestas para un mismo
profesional: la comprobación compara `fecha_programada`, `hora_programada` y `duracion_min` sobre
los profesionales activos. El historial del paciente se arma a partir de `CITA.id_persona_solicitante`
e `id_persona_acompanante`, por lo que un mismo hecho puede tener solicitante y acompañante.

### 10.3 Walk-in

Recepción registra la atención sin cita previa desde el módulo de citas. El registro se crea
directamente en `En espera` con `es_sin_programacion_previa = TRUE` y `hora_llegada` en el
momento actual. La fecha de la atención es editable: admite desde hoy hasta los siete días
anteriores y, si se elige hoy, la hora no puede ser posterior a la actual. Los valores elegidos
se guardan en `fecha_programada` y `hora_programada`.

## 11. Proceso 6 — Atención Veterinaria (CU_34–CU_39)

### 11.1 Apertura de la atención

El profesional inicia la atención desde una cita en `En espera` o registra una atención directa.
El peso es obligatorio y se valida entre 0,01 y 999,99 kg. La atención puede referirse a una
mascota registrada —`id_mascota`— o a un animal no registrado, en cuyo caso se informa el
nombre y la especie en `nombre_mascota_no_registrada` y `especie_no_registrada`, y opcionalmente
el sexo y la edad aproximada. La restricción `CK_ATENCION_IDENTIFICACION_MASCOTA` impide
mezclar ambos casos, y `CK_ATENCION_CITA_REQUIERE_MASCOTA` obliga a que una atención con cita
tenga mascota registrada. Una atención con cita se identifica con `id_cita`, sobre el que existe
un índice único parcial que admite varias atenciones sin cita.

### 11.2 Registro clínico

El esquema de esta versión tiene tres tablas: `ATENCION`, `ANAMNESIS` y `EXAMEN_FISICO_GENERAL`.
La anamnesis registra dieta, enfermedades previas, esterilización, número de partos, cirugías
previas, esquema vacunal, última desparasitación, tratamientos recientes, viajes recientes,
convivencia con otros animales, comportamiento y motivo de consulta. El examen físico general
registra condición corporal —un entero entre 1 y 5 según `CK_EXAMEN_CONDICION_CORPORAL`—,
temperatura, frecuencias cardiaca y respiratoria, tiempos alveolares y de perfusión, pulso,
mucosas, porcentaje de deshidratación y la exploración por sistemas. La anamnesis y el examen se
relacionan con la atención por `id_atencion`, de forma única en ambos casos.

El diagnóstico, el tratamiento y las recomendaciones no tienen tablas propias en esta versión:
se registran como texto en `ATENCION.observaciones`, campo que acompaña a cada atención. El
peso se corrige en la misma acción y queda asociado a la atención, nunca a la ficha de la
mascota.

### 11.3 Cierre y consulta

Al finalizar se registra `hora_fin`, la atención pasa a `finalizada` y queda en solo lectura: una
atención finalizada ya no admite edición clínica. Si la atención tiene `id_cita`, la cita
vinculada pasa a `Atendida`; si la cita no estaba en `En atención`, la operación se revierte y la
atención permanece abierta para revisión. La consulta del detalle devuelve la atención con su
anamnesis, su examen físico y la información de la mascota y del profesional responsable, y
aplica autorización por rol: el profesional ve sus atenciones, el propietario solo las de sus
mascotas y únicamente en estado finalizada.

## 12. Referencias de implementación

- Esquema: `database/schema.sql`.
- Seed inicial: `database/seed.sql`.
- Configuración y aplicación: `app/config.py`, `app/__init__.py`, `main.py`.
- Infraestructura común: `app/compartido/conexion.py`, `app/compartido/sesion_permisos.py`, `app/compartido/navegacion.py`.
- Proceso 1: `app/modulos/p1_usuarios/` y `app/vistas/p1_usuarios/`.
- Proceso 2: `app/modulos/p2_profesionales/` y `app/vistas/p2_profesionales/`.
- Proceso 3: `app/modulos/p3_propietarios/` y `app/vistas/p3_propietarios/`.
- Proceso 4: `app/modulos/p4_mascotas/` y `app/vistas/p4_mascotas/`.
- Proceso 5: `app/modulos/p5_citas/` y `app/vistas/p5_citas/`.
- Proceso 6: `app/modulos/p6_atencion_veterinaria/` y `app/vistas/p6_atencion_veterinaria/`.
- Estilos globales: `app/static/css/huellavet.css`.


## 13. Trazabilidad entre casos de uso y rutas de la aplicación

La tabla siguiente vincula cada caso de uso con la ruta Flask que lo implementa en el código
actual. Cuando un caso de uso se resuelve con una ruta compartida, se indican todas las que
participan. Los casos marcados como **sin ruta propia** se resuelven dentro de otra pantalla o
aún no tienen una acción independiente en el controlador.

| Caso de uso | Ruta | Observación |
|---|---|---|
| CU_01 Registrar Usuario | `GET/POST /usuarios/nuevo` | Crea `PERSONA` y `USUARIO` en la misma transacción. |
| CU_02 Consultar Usuarios | `GET /usuarios` | Listado paginado con búsqueda. |
| CU_03 Actualizar Datos del Usuario | `POST /usuarios/<id_usuario>/actualizar` | Ruta compartida con CU_07 y CU_08. |
| CU_04 Iniciar Sesión | `GET/POST /login` | Sincroniza la vigencia de contratos del profesional. |
| CU_05 Cerrar Sesión | `POST /logout` | Elimina los datos de sesión. |
| CU_06 Cambiar Contraseña | `GET/POST /cambiar-contrasena` | Exige la contraseña actual. |
| CU_07 Asignar / Modificar Rol | `POST /usuarios/<id_usuario>/actualizar` | Ruta compartida con CU_03 y CU_08. |
| CU_08 Activar / Desactivar Usuario | `POST /usuarios/<id_usuario>/actualizar` | Solo `activo` e `inactivo`; no existe estado `bloqueado`. |
| CU_09 Registrar Profesional | `GET/POST /profesionales/nuevo` | Registra perfil, contrato y especialidades. |
| CU_10 Consultar Profesional | `GET /profesionales` | Aplica la sincronización de contratos vencidos. |
| CU_11 Actualizar Datos del Profesional | `GET/POST /profesionales/<id>/contrato` | Ruta compartida con CU_12. |
| CU_12 Gestionar Contrato del Profesional | `GET/POST /profesionales/<id>/contrato` | El estado profesional se deriva del contrato. |
| CU_13 Consultar Mis Datos (Profesional) | `GET /profesionales` | Sin ruta propia: se resuelve dentro del listado por rol. |
| CU_14 Registrar Propietario | `GET/POST /usuarios/nuevo` | Recepción crea la persona y la cuenta con rol `Propietario`. |
| CU_15 Consultar Propietario | `GET /propietarios` | Obtiene los propietarios mediante el servicio de P4. |
| CU_16 Actualizar Datos del Propietario | `GET/POST /propietarios/<id_persona>/editar` | |
| CU_17 Desactivar Propietario | — | **Sin ruta propia** en el controlador actual. |
| CU_18 Consultar Mis Datos (Propietario) | `GET /propietarios/mis-datos` | Solo lectura. |
| CU_19 Registrar Mascota | `GET/POST /mascotas/nuevo` | |
| CU_20 Consultar Mascota | `GET /mascotas` | |
| CU_21 Actualizar Datos de Mascota | `GET/POST /mascotas/<id_mascota>/editar` | |
| CU_22 Desactivar Mascota | `POST /mascotas/<id_mascota>/baja` | Bloquea si hay citas `Programada` o `En espera`. |
| CU_23 Consultar Mis Mascotas (Propietario) | `GET /mascotas` | Se resuelve dentro del listado por rol. |
| CU_24 Consultar Historial de Atenciones | `GET /mascotas/<id_mascota>/historial` | |
| CU_25 Solicitar Cita | `GET/POST /citas/solicitar` | Solo el rol `Propietario`. |
| CU_26 Consultar Mis Solicitudes de Cita | `GET /citas` | Se resuelve dentro de la agenda por rol. |
| CU_27 Gestionar Solicitud de Cita | `GET /citas/pendientes`, `POST /citas/<id>/aprobar`, `POST /citas/<id>/rechazar` | |
| CU_28 Modificar Cita | `GET/POST /citas/<id_cita>/editar` | |
| CU_29 Cancelar Cita | `POST /citas/<id_cita>/cancelar` | Solo el rol `Propietario` y sobre citas propias. |
| CU_30 Registrar Hora de Llegada | `POST /citas/<id_cita>/llegada` | Solo desde `Programada`. |
| CU_31 Registrar Inasistencia | `POST /citas/<id_cita>/inasistencia` | Solo desde `Programada`. |
| CU_32 Registrar Cita Walk-in | `GET/POST /citas/walk-in` | Crea la cita en `En espera`. |
| CU_33 Consultar Agenda | `GET /citas` | Filtros por fecha, profesional y estado. |
| CU_34 Iniciar Atención Veterinaria | `GET/POST /atenciones/cita/<id_cita>/iniciar`, `GET/POST /atenciones/nueva` | Atención desde cita o directa. |
| CU_35 Registrar Síntomas y Observaciones | `GET/POST /atenciones/<id_atencion>/editar` | Guarda `ANAMNESIS` y `EXAMEN_FISICO_GENERAL`. |
| CU_36 Registrar Diagnóstico | `POST /atenciones/<id_atencion>/editar` | Se registra en `ATENCION.observaciones`. |
| CU_37 Registrar Tratamiento y Recomendaciones | `POST /atenciones/<id_atencion>/editar` | Se registra en `ATENCION.observaciones`. |
| CU_38 Finalizar Atención Veterinaria | `POST /atenciones/<id_atencion>/editar` | Acción `finalizar`; cierra y marca la cita como `Atendida`. |
| CU_39 Consultar Detalle de Atención | `GET /atenciones/<id_atencion>` | Autorización por rol. |

---

# Anexo — Casos de uso detallados (CU_01–CU_39)

## Proceso 1 — Gestión de usuarios

CU_01 — Registrar Usuario
INFORMACIÓN GENERAL
Código	CU_01
Nombre	Registrar Usuario
Módulo	Gestión de usuarios
Actores	Administrador
Tipo	Primario
CU relacionados	CU_02 (Consultar usuarios), CU_03 (Actualizar datos), CU_07 (Asignar/modificar rol), CU_08 (Activar/desactivar cuenta).
DESCRIPCIÓN
Permite al administrador crear la cuenta de acceso de un profesional, propietario o miembro del personal, asociarla con la persona correspondiente y asignarle un rol. La cuenta queda activa.

PRECONDICIONES
- El administrador inició sesión.
- La persona a asociar existe en el sistema y no tiene una cuenta de usuario.

POSTCONDICIONES
- Existe una nueva cuenta de usuario activa con el rol asignado.
- El usuario puede iniciar sesión en el sistema (CU_04).

FLUJO NORMAL
Paso	Actor	Acción
1	Administrador	El administrador accede a “Gestión de usuarios” → “Registrar usuario”.
2	Sistema	El sistema muestra el formulario en blanco.
3	Administrador	El administrador selecciona la persona asociada e ingresa nombre de usuario, contraseña y rol.
4	Sistema	El sistema valida en tiempo real los campos obligatorios y su formato.
5	Administrador	El administrador confirma el registro.
6	Sistema	El sistema valida que el nombre de usuario sea único y que la persona no tenga ya una cuenta.
7	Sistema	El sistema crea la cuenta en estado activo, con la contraseña cifrada, y devuelve el id_usuario.
8	Sistema	El sistema muestra “Usuario registrado correctamente”.
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
FA-01	El administrador cancela la operación. (paso 5)	El sistema descarta los datos ingresados y vuelve al listado sin guardar nada.
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	Falta un campo obligatorio. (paso 4)	El sistema marca el campo con “Campo obligatorio”.
FE-02	El nombre de usuario ya existe. (paso 6)	El sistema muestra “El nombre de usuario ya está en uso”.
FE-03	La persona ya tiene una cuenta de usuario. (paso 6)	El sistema muestra “La persona seleccionada ya tiene una cuenta” y no guarda los cambios.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
nombres	Cadena (string)	100	SQL: NOT NULL (nombres)	Sí	Obligatorio en el modelo. [PERSONA]
apellidos	Cadena (string)	100	SQL: NOT NULL (apellidos)	Sí	Obligatorio en el modelo. [PERSONA]
tipo_documento	Cadena (string)	20	SQL: UNIQUE (tipo_documento); SQL: CHECK CK_PERSONA_DOCUMENTO_COMPLETO; App: texto libre de hasta 20 caracteres.	No	Tipo de documento de identidad. [PERSONA]
numero_documento	Cadena (string)	20	SQL: UNIQUE (numero_documento); SQL: CHECK CK_PERSONA_DOCUMENTO_COMPLETO; App: texto libre de hasta 20 caracteres.	No	Número del documento de identidad. [PERSONA]
telefono_principal	Cadena (string)	20	App: sin restricción adicional	No	Opcional en el modelo. [PERSONA]
telefono_secundario	Cadena (string)	20	App: sin restricción adicional	No	Opcional en el modelo. [PERSONA]
correo	Cadena (string)	100	App: formato de correo válido.	No	Correo electrónico de contacto. [PERSONA]
username	Cadena (string)	30	SQL: NOT NULL (username); SQL: UNIQUE (username); App: hasta 30 caracteres; solo letras, números, punto, guion y guion bajo.	Sí	Nombre de acceso del usuario. [USUARIO]
password	Cadena (string)	—	App: validación de formulario en el servidor	Sí	Contraseña de acceso. Se transforma con hash antes de guardarse; nunca se almacena en texto plano.
id_rol	Entero (int)	—	SQL: NOT NULL (id_rol); SQL: GENERATED BY DEFAULT AS IDENTITY (id_rol)	Sí	Identificador único autogenerado por la base de datos. [ROL]
estado	Cadena (string)	15	SQL: NOT NULL (estado); SQL: DEFAULT 'activo'; App: activo o inactivo.	Sí	Estado de la cuenta de acceso. [USUARIO]
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
id_usuario	Entero (int)	—	SQL: NOT NULL (id_usuario); SQL: GENERATED BY DEFAULT AS IDENTITY (id_usuario)	Identificador único autogenerado por la base de datos. [USUARIO]
id_persona	Entero (int)	—	SQL: NOT NULL (id_persona); SQL: GENERATED BY DEFAULT AS IDENTITY (id_persona)	Identificador único autogenerado por la base de datos. [PERSONA]
username	Cadena (string)	30	SQL: NOT NULL (username); SQL: UNIQUE (username); App: hasta 30 caracteres; solo letras, números, punto, guion y guion bajo.	Nombre de acceso del usuario. [USUARIO]
id_rol	Entero (int)	—	SQL: NOT NULL (id_rol); SQL: GENERATED BY DEFAULT AS IDENTITY (id_rol)	Identificador único autogenerado por la base de datos. [ROL]
nombre_rol	Cadena (string)	30	SQL: NOT NULL (nombre_rol); SQL: UNIQUE (nombre_rol)	Obligatorio en el modelo. [ROL]
estado	Cadena (string)	15	SQL: NOT NULL (estado); SQL: DEFAULT 'activo'; App: activo o inactivo.	Estado de la cuenta de acceso. [USUARIO]
fecha_creacion	Fecha y hora (datetime)	—	SQL: NOT NULL (fecha_creacion)	Obligatorio en el modelo. [USUARIO]
usuario_creacion	Entero (int)	—	SQL: FK REFERENCES USUARIO(id_usuario)	Opcional en el modelo. [USUARIO]
REGLAS DE NEGOCIO
ID	Descripción
RN-01	El nombre de usuario debe ser único en el sistema.
RN-02	Cada persona puede tener una sola cuenta de usuario.
RN-03	Toda cuenta se asocia a una persona y tiene un rol asignado.
RN-04	La cuenta se crea en estado activo y la contraseña se almacena cifrada.

DIAGRAMA DE FLUJO

CU_02 — Consultar Usuarios
INFORMACIÓN GENERAL
Código	CU_02
Nombre	Consultar Usuarios
Módulo	Gestión de usuarios
Actores	Administrador
Tipo	Secundario
CU relacionados	CU_01 (Registrar usuario), CU_03 (Actualizar datos), CU_07 (Asignar/modificar rol), CU_08 (Cambiar estado de cuenta).
DESCRIPCIÓN
Permite al administrador buscar cuentas registradas mediante filtros y consultar su información, persona asociada, rol, estado y último acceso, sin modificar los datos.

PRECONDICIONES
- El administrador inició sesión y cuenta con permisos para gestionar usuarios.

POSTCONDICIONES
- Se visualiza la información de la cuenta seleccionada.
- La consulta no modifica datos.

FLUJO NORMAL
Paso	Actor	Acción
1	Administrador	El administrador ingresa a “Gestión de usuarios” y selecciona “Consultar usuarios”.
2	Sistema	El sistema permite buscar por nombre de usuario, persona asociada, rol o estado.
3	Administrador	El administrador ingresa uno o más criterios y ejecuta la búsqueda.
4	Sistema	El sistema muestra las cuentas coincidentes y permite seleccionar una para ver el detalle.
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
No aplica	—	—
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	No se ingresan criterios de búsqueda.	El sistema solicita ingresar al menos un criterio.
FE-02	No existen coincidencias.	El sistema informa que no se encontraron usuarios con esos criterios.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
termino_busqueda	Cadena (string)	—	App: validación de formulario en el servidor	Sí	Texto de búsqueda por nombre, apellido, documento o username.
estado	Cadena (string)	15	SQL: NOT NULL (estado); SQL: DEFAULT 'activo'; App: activo o inactivo.	Sí	Estado de la cuenta de acceso. [USUARIO]
rol	Cadena (string)	—	App: validación de formulario en el servidor	Sí	Rol asignado: Administrador, Recepcionista, Profesional Veterinario o Propietario.
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
usuarios	Cadena (string)	—	App: validación de formulario en el servidor	Listado paginado de cuentas con id, username, persona asociada, rol y estado.
total_registros	Cadena (string)	—	App: validación de formulario en el servidor	Cantidad total de registros que cumplen el filtro.
pagina	Cadena (string)	—	App: validación de formulario en el servidor	Página actual del listado paginado.
por_pagina	Cadena (string)	—	App: validación de formulario en el servidor	Cantidad de registros por página.
REGLAS DE NEGOCIO
ID	Descripción
RN-01	Solo el administrador puede consultar el listado completo de cuentas.
RN-02	La consulta respeta los roles y permisos definidos en el sistema.
RN-03	La consulta no modifica información.

DIAGRAMA DE FLUJO

CU_03 — Actualizar Datos del Usuario
INFORMACIÓN GENERAL
Código	CU_03
Nombre	Actualizar Datos del Usuario
Módulo	Gestión de usuarios
Actores	Administrador
Tipo	Primario
CU relacionados	CU_01 (Registrar usuario), CU_02 (Consultar usuarios), CU_06 (Cambiar contraseña), CU_07 (Asignar/modificar rol).
DESCRIPCIÓN
Permite al administrador modificar los datos de acceso de una cuenta existente, como el nombre de usuario. La cuenta conserva su identificador y su asociación con la persona.

PRECONDICIONES
- El administrador inició sesión.
- La cuenta de usuario existe.

POSTCONDICIONES
- Los datos de acceso quedan actualizados.
- Se registra la fecha de modificación.

FLUJO NORMAL
Paso	Actor	Acción
1	Administrador	El administrador busca la cuenta y selecciona “Actualizar”.
2	Sistema	El sistema muestra los datos actuales en modo edición.
3	Administrador	El administrador modifica los datos de acceso necesarios.
4	Sistema	El sistema valida el formato de los datos modificados.
5	Administrador	El administrador confirma los cambios.
6	Sistema	El sistema valida que el nombre de usuario siga siendo único.
7	Sistema	El sistema guarda los cambios, registra la fecha_modificacion y muestra “Datos actualizados correctamente”.
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
FA-01	El administrador cancela la edición. (paso 5)	El sistema descarta los cambios y vuelve a mostrar la ficha en modo lectura.
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	Algún dato no cumple el formato esperado. (paso 4)	El sistema muestra el mensaje de error en el campo afectado.
FE-02	El nuevo nombre de usuario ya existe. (paso 6)	El sistema muestra “El nombre de usuario ya está en uso” y no guarda los cambios.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
id_usuario	Entero (int)	—	SQL: NOT NULL (id_usuario); SQL: GENERATED BY DEFAULT AS IDENTITY (id_usuario)	Sí	Identificador de la cuenta de usuario. [USUARIO]
telefono_principal	Cadena (string)	20	App: sin restricción adicional	No	Opcional en el modelo. [PERSONA]
telefono_secundario	Cadena (string)	20	App: sin restricción adicional	No	Opcional en el modelo. [PERSONA]
correo	Cadena (string)	100	App: formato de correo válido.	No	Correo electrónico de contacto. [PERSONA]
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
id_usuario	Entero (int)	—	SQL: NOT NULL (id_usuario); SQL: GENERATED BY DEFAULT AS IDENTITY (id_usuario)	Identificador único autogenerado por la base de datos. [USUARIO]
fecha_modificacion	Fecha y hora (datetime)	—	App: sin restricción adicional	Opcional en el modelo. [USUARIO]
mensaje	Cadena (string)	—	App: validación de formulario en el servidor	Texto fijo que confirma la operación realizada.
REGLAS DE NEGOCIO
ID	Descripción
RN-01	El nombre de usuario debe seguir siendo único.
RN-02	La cuenta conserva su id_usuario y su asociación con la persona.
RN-03	Cada modificación registra la fecha_modificacion.

DIAGRAMA DE FLUJO

CU_04 — Iniciar Sesión (Login)
INFORMACIÓN GENERAL
Código	CU_04
Nombre	Iniciar Sesión (Login)
Módulo	Gestión de usuarios
Actores	Administrador, Recepcionista, Profesional, Propietario
Tipo	Primario
CU relacionados	CU_05 (Cerrar sesión), CU_06 (Cambiar contraseña), CU_08 (Estado de cuenta).
DESCRIPCIÓN
Permite a los usuarios registrados acceder al sistema mediante su usuario y contraseña. El sistema valida las credenciales y el estado de la cuenta, y habilita las funciones correspondientes a su rol.

PRECONDICIONES
- El usuario tiene una cuenta registrada.
- La cuenta se encuentra activa.

POSTCONDICIONES
- Se inicia una sesión activa.
- Se registra la fecha y hora del último acceso.
- Se cargan las funciones correspondientes al rol del usuario.

FLUJO NORMAL
Paso	Actor	Acción
1	Usuario	El usuario ingresa al sistema.
2	Sistema	El sistema muestra la ventana de inicio de sesión.
3	Usuario	El usuario ingresa su nombre de usuario y contraseña y selecciona “Iniciar sesión”.
4	Sistema	El sistema valida que los campos no estén vacíos.
5	Sistema	El sistema valida las credenciales ingresadas.
6	Sistema	El sistema verifica que la cuenta esté activa.
7	Sistema	El sistema inicia la sesión y registra el ultimo_acceso.
8	Sistema	El sistema muestra la ventana principal según el rol asignado.
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
No aplica	—	—
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	Campos vacíos. (paso 4)	El sistema solicita diligenciar todos los campos obligatorios.
FE-02	Credenciales incorrectas. (paso 5)	El sistema muestra un mensaje de error y permite reintentar el ingreso.
FE-03	La cuenta está inactiva. (paso 6)	El sistema muestra un mensaje indicando que no tiene acceso al sistema.
FE-04	La cuenta se desactivó al vencer el contrato del profesional. (paso 6)	El sistema muestra un mensaje indicando que la cuenta está inactiva y que debe contactar al administrador.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
username	Cadena (string)	30	SQL: NOT NULL (username); SQL: UNIQUE (username); App: hasta 30 caracteres; solo letras, números, punto, guion y guion bajo.	Sí	Nombre de acceso del usuario. [USUARIO]
password	Cadena (string)	—	App: validación de formulario en el servidor	Sí	Contraseña de acceso. Se transforma con hash antes de guardarse; nunca se almacena en texto plano.
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
id_usuario	Entero (int)	—	SQL: NOT NULL (id_usuario); SQL: GENERATED BY DEFAULT AS IDENTITY (id_usuario)	Identificador único autogenerado por la base de datos. [USUARIO]
id_persona	Entero (int)	—	SQL: NOT NULL (id_persona); SQL: GENERATED BY DEFAULT AS IDENTITY (id_persona)	Identificador único autogenerado por la base de datos. [PERSONA]
nombre_rol	Cadena (string)	30	SQL: NOT NULL (nombre_rol); SQL: UNIQUE (nombre_rol)	Obligatorio en el modelo. [ROL]
ultimo_acceso	Fecha y hora (datetime)	—	App: sin restricción adicional	Opcional en el modelo. [USUARIO]
mensaje	Cadena (string)	—	App: validación de formulario en el servidor	Texto fijo que confirma la operación realizada.
REGLAS DE NEGOCIO
ID	Descripción
RN-01	Solo los usuarios registrados pueden acceder al sistema.
RN-02	La cuenta debe estar en estado activo.
RN-03	Cada usuario accede únicamente a las funciones permitidas por su rol.
RN-04	El sistema registra la fecha y hora del último acceso.

DIAGRAMA DE FLUJO

CU_05 — Cerrar Sesión (Logout)
INFORMACIÓN GENERAL
Código	CU_05
Nombre	Cerrar Sesión (Logout)
Módulo	Gestión de usuarios
Actores	Administrador, Recepcionista, Profesional, Propietario
Tipo	Primario
CU relacionados	CU_04 (Iniciar sesión).
DESCRIPCIÓN
Permite a un usuario autenticado finalizar su sesión de forma segura, de modo que nadie más pueda usar el sistema con su cuenta.

PRECONDICIONES
- El usuario tiene una sesión activa.

POSTCONDICIONES
- La sesión queda cerrada.
- El sistema vuelve a la pantalla de inicio de sesión.

FLUJO NORMAL
Paso	Actor	Acción
1	Usuario	El usuario selecciona la opción “Cerrar sesión”.
2	Sistema	El sistema finaliza la sesión activa.
3	Sistema	El sistema limpia los datos de la sesión y muestra la ventana de inicio de sesión.
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
No aplica	—	—
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	La sesión ya expiró. (paso 2)	El sistema redirige a la ventana de inicio de sesión.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
id_usuario	Entero (int)	—	SQL: NOT NULL (id_usuario); SQL: GENERATED BY DEFAULT AS IDENTITY (id_usuario)	Sí	Usuario autenticado. [USUARIO]
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
mensaje	Cadena (string)	—	App: validación de formulario en el servidor	Texto fijo que confirma la operación realizada.
REGLAS DE NEGOCIO
ID	Descripción
RN-01	Solo un usuario con sesión activa puede cerrar sesión.
RN-02	Al cerrar sesión se pierde el acceso a las funciones hasta un nuevo ingreso.

DIAGRAMA DE FLUJO

CU_06 — Cambiar Contraseña
INFORMACIÓN GENERAL
Código	CU_06
Nombre	Cambiar Contraseña
Módulo	Gestión de usuarios
Actores	Administrador, Recepcionista, Profesional, Propietario
Tipo	Primario
CU relacionados	CU_04 (Iniciar sesión).
DESCRIPCIÓN
Permite a un usuario autenticado cambiar la contraseña de su propia cuenta, validando primero su contraseña actual.

PRECONDICIONES
- El usuario tiene una sesión activa.

POSTCONDICIONES
- La contraseña de la cuenta queda actualizada y cifrada.
- Se registra la fecha de modificación.

FLUJO NORMAL
Paso	Actor	Acción
1	Usuario	El usuario accede a “Cambiar contraseña”.
2	Sistema	El sistema muestra el formulario de cambio de contraseña.
3	Usuario	El usuario ingresa la contraseña actual, la nueva contraseña y su confirmación, y confirma.
4	Sistema	El sistema valida los campos obligatorios y que la nueva contraseña coincida con su confirmación.
5	Sistema	El sistema verifica la contraseña actual.
6	Sistema	El sistema guarda la nueva contraseña cifrada, registra la fecha_modificacion y muestra “Contraseña actualizada correctamente”.
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
No aplica	—	—
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	Falta un campo obligatorio. (paso 4)	El sistema marca el campo con “Campo obligatorio”.
FE-02	La nueva contraseña y su confirmación no coinciden. (paso 4)	El sistema muestra “Las contraseñas no coinciden”.
FE-03	La contraseña actual es incorrecta. (paso 5)	El sistema muestra “La contraseña actual es incorrecta” y no realiza el cambio.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
contrasena_actual	Cadena (string)	—	App: validación de formulario en el servidor	Sí	Contraseña actual del usuario. Se verifica contra el hash almacenado.
contrasena_nueva	Cadena (string)	—	App: validación de formulario en el servidor	Sí	Nueva contraseña. Entre 8 y 256 caracteres, con al menos una mayúscula, una minúscula, un número y un símbolo.
confirmacion	Cadena (string)	—	App: validación de formulario en el servidor	Sí	Repetición de la nueva contraseña. Debe coincidir con ella.
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
password_hash	Cadena (string)	255	SQL: NOT NULL (password_hash)	Obligatorio en el modelo. [USUARIO]
fecha_modificacion	Fecha y hora (datetime)	—	App: sin restricción adicional	Opcional en el modelo. [USUARIO]
mensaje	Cadena (string)	—	App: validación de formulario en el servidor	Texto fijo que confirma la operación realizada.
REGLAS DE NEGOCIO
ID	Descripción
RN-01	Cada usuario solo puede cambiar la contraseña de su propia cuenta.
RN-02	Para cambiarla debe validarse la contraseña actual.
RN-03	La contraseña se almacena cifrada.

DIAGRAMA DE FLUJO

CU_07 — Asignar / Modificar Rol de Usuario
INFORMACIÓN GENERAL
Código	CU_07
Nombre	Asignar / Modificar Rol de Usuario
Módulo	Gestión de usuarios
Actores	Administrador
Tipo	Primario
CU relacionados	CU_01 (Registrar usuario), CU_02 (Consultar usuarios), CU_08 (Estado de cuenta).
DESCRIPCIÓN
Permite al administrador asignar o cambiar el rol de una cuenta de usuario. El rol determina las funciones y permisos a los que puede acceder el usuario.

PRECONDICIONES
- El administrador inició sesión.
- La cuenta de usuario existe.

POSTCONDICIONES
- La cuenta queda con el nuevo rol asignado.
- Se registra la fecha de modificación.

FLUJO NORMAL
Paso	Actor	Acción
1	Administrador	El administrador busca la cuenta y selecciona “Asignar rol”.
2	Sistema	El sistema muestra el rol actual y los roles disponibles.
3	Administrador	El administrador selecciona el nuevo rol y confirma.
4	Sistema	El sistema valida que el rol seleccionado sea válido.
5	Sistema	El sistema actualiza el rol, registra la fecha_modificacion y muestra “Rol actualizado correctamente”.
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
FA-01	El administrador cancela la operación. (paso 3)	El sistema cierra el formulario y mantiene el rol actual.
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	No se selecciona un rol. (paso 4)	El sistema solicita seleccionar un rol antes de continuar.
FE-02	La cuenta ya tiene el rol seleccionado. (paso 4)	El sistema muestra “El usuario ya tiene asignado ese rol” y no realiza cambios.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
id_usuario	Entero (int)	—	SQL: NOT NULL (id_usuario); SQL: GENERATED BY DEFAULT AS IDENTITY (id_usuario)	Sí	Identificador de la cuenta de usuario. [USUARIO]
id_rol	Entero (int)	—	SQL: NOT NULL (id_rol); SQL: GENERATED BY DEFAULT AS IDENTITY (id_rol)	Sí	Identificador único autogenerado por la base de datos. [ROL]
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
id_usuario	Entero (int)	—	SQL: NOT NULL (id_usuario); SQL: GENERATED BY DEFAULT AS IDENTITY (id_usuario)	Identificador único autogenerado por la base de datos. [USUARIO]
id_rol	Entero (int)	—	SQL: NOT NULL (id_rol); SQL: GENERATED BY DEFAULT AS IDENTITY (id_rol)	Identificador único autogenerado por la base de datos. [ROL]
nombre_rol	Cadena (string)	30	SQL: NOT NULL (nombre_rol); SQL: UNIQUE (nombre_rol)	Obligatorio en el modelo. [ROL]
fecha_modificacion	Fecha y hora (datetime)	—	App: sin restricción adicional	Opcional en el modelo. [USUARIO]
mensaje	Cadena (string)	—	App: validación de formulario en el servidor	Texto fijo que confirma la operación realizada.
REGLAS DE NEGOCIO
ID	Descripción
RN-01	Cada usuario tiene un único rol.
RN-02	El rol determina las funciones a las que puede acceder el usuario.
RN-03	El sistema evita que un usuario acceda a funciones que no correspondan a su rol.

DIAGRAMA DE FLUJO

CU_08 — Activar / Desactivar Usuario
INFORMACIÓN GENERAL
Código	CU_08
Nombre	Activar / Desactivar Usuario
Módulo	Gestión de usuarios
Actores	Administrador
Tipo	Primario
CU relacionados	CU_01 (Registrar usuario), CU_02 (Consultar usuarios), CU_07 (Asignar/modificar rol).
DESCRIPCIÓN
Permite al administrador cambiar el estado de una cuenta entre activo e inactivo. Una cuenta inactiva no puede iniciar sesión, pero su información relacionada se conserva.

PRECONDICIONES
- El administrador inició sesión.
- La cuenta de usuario existe.

POSTCONDICIONES
- La cuenta queda en el nuevo estado.
- La información relacionada con el usuario se conserva.

FLUJO NORMAL
Paso	Actor	Acción
1	Administrador	El administrador busca la cuenta y selecciona “Cambiar estado”.
2	Sistema	El sistema muestra el estado actual y los estados disponibles.
3	Administrador	El administrador selecciona el nuevo estado y confirma.
4	Sistema	El sistema valida que el estado sea distinto al actual.
5	Sistema	El sistema cambia el estado, registra la fecha_modificacion y muestra “Estado actualizado correctamente”.
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
FA-01	El administrador cancela la operación. (paso 3)	El sistema cierra el diálogo y mantiene el estado actual.
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	La cuenta ya está en el estado seleccionado. (paso 4)	El sistema muestra “La cuenta ya se encuentra en ese estado” y no realiza cambios.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
id_usuario	Entero (int)	—	SQL: NOT NULL (id_usuario); SQL: GENERATED BY DEFAULT AS IDENTITY (id_usuario)	Sí	Identificador de la cuenta de usuario. [USUARIO]
estado	Cadena (string)	15	SQL: NOT NULL (estado); SQL: DEFAULT 'activo'; App: activo o inactivo.	Sí	Estado de la cuenta de acceso. [USUARIO]
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
id_usuario	Entero (int)	—	SQL: NOT NULL (id_usuario); SQL: GENERATED BY DEFAULT AS IDENTITY (id_usuario)	Identificador único autogenerado por la base de datos. [USUARIO]
estado	Cadena (string)	15	SQL: NOT NULL (estado); SQL: DEFAULT 'activo'; App: activo o inactivo.	Estado de la cuenta de acceso. [USUARIO]
fecha_modificacion	Fecha y hora (datetime)	—	App: sin restricción adicional	Opcional en el modelo. [USUARIO]
mensaje	Cadena (string)	—	App: validación de formulario en el servidor	Texto fijo que confirma la operación realizada.
REGLAS DE NEGOCIO
ID	Descripción
RN-01	Las cuentas se activan o desactivan sin eliminar la información relacionada.
RN-02	Una cuenta inactiva no puede iniciar sesión (CU_04).
RN-03	Cada cambio registra la fecha_modificacion.

DIAGRAMA DE FLUJO

## Proceso 2 — Gestión de Profesionales

CU_09 — Registrar Profesional
INFORMACIÓN GENERAL
Código	CU_09
Nombre	Registrar Profesional
Módulo	Gestión de Profesionales
Actores	Administrador
Tipo	Primario
CU relacionados	CU_10 (Consultar profesional), CU_12 (Activar/desactivar profesional).
DESCRIPCIÓN
Permite al administrador dar de alta un profesional de la clínica, capturando datos personales, especialidad y, si aplica, número de colegiatura. Queda automáticamente en estado activo.

PRECONDICIONES
- El administrador inició sesión.

POSTCONDICIONES
- Existe un nuevo profesional activo.
- Queda habilitado para ser asignado a citas (Proceso 5).

FLUJO NORMAL
Paso	Actor	Acción
1	Administrador	El administrador accede a “Gestión de Profesionales” → “Registrar”.
2	Sistema	El sistema muestra el formulario en blanco.
3	Administrador	El administrador ingresa nombre, apellido, tipo y número de documento, especialidad, colegiatura (si tiene), email y teléfono.
4	Sistema	El sistema valida en tiempo real: campos obligatorios, formato de documento y teléfono, formato de email si se ingresa.
5	Administrador	El administrador confirma.
6	Sistema	El sistema valida unicidad del documento y de la colegiatura (si se ingresó).
7	Sistema	El sistema crea el registro con estado activo y devuelve id_profesional.
8	Sistema	El sistema muestra “Profesional registrado correctamente” y queda disponible para asignar a citas.
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
No aplica	—	—
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	Falta un campo obligatorio. (paso 4)	El sistema marca el campo con “Campo obligatorio”.
FE-02	Documento duplicado. (paso 6)	“Ya existe un profesional con ese documento”.
FE-03	Colegiatura duplicada (si se ingresó). (paso 6)	“La colegiatura ingresada ya está registrada”.
FE-04	Email no cumple formato. (paso 4)	“Formato de correo inválido”.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
id_persona	Entero (int)	—	SQL: NOT NULL (id_persona); SQL: GENERATED BY DEFAULT AS IDENTITY (id_persona)	Sí	Identificador único autogenerado por la base de datos. [PERSONA]
nombres	Cadena (string)	100	SQL: NOT NULL (nombres)	Sí	Obligatorio en el modelo. [PERSONA]
apellidos	Cadena (string)	100	SQL: NOT NULL (apellidos)	Sí	Apellido del profesional. [PERSONA]
tipo_documento	Cadena (string)	20	SQL: UNIQUE (tipo_documento); SQL: CHECK CK_PERSONA_DOCUMENTO_COMPLETO; App: texto libre de hasta 20 caracteres.	No	Tipo de documento de identidad. [PERSONA]
numero_documento	Cadena (string)	20	SQL: UNIQUE (numero_documento); SQL: CHECK CK_PERSONA_DOCUMENTO_COMPLETO; App: texto libre de hasta 20 caracteres.	No	Número del documento de identidad. [PERSONA]
telefono_principal	Cadena (string)	20	App: sin restricción adicional	No	Solo dígitos, espacios y +. [PERSONA]
correo	Cadena (string)	100	App: formato de correo válido.	No	Correo electrónico de contacto. [PERSONA]
numero_colegiatura	Cadena (string)	30	SQL: UNIQUE (numero_colegiatura)	No	Número de registro profesional. Único si se ingresa. [PROFESIONAL]
observaciones	Cadena (string)	500	App: sin restricción adicional	No	Opcional en el modelo. [PROFESIONAL]
id_especialidad	Entero (int)	—	SQL: NOT NULL (id_especialidad); SQL: GENERATED BY DEFAULT AS IDENTITY (id_especialidad)	Sí	Ej: Medicina general, Cirugía, Dermatología. [ESPECIALIDAD]
id_especialidad	Entero (int)	—	SQL: NOT NULL (id_especialidad); SQL: PRIMARY KEY (id_especialidad); SQL: FK REFERENCES ESPECIALIDAD(id_especialidad)	Sí	Ej: Medicina general, Cirugía, Dermatología. [PROFESIONAL_ESPECIALIDAD]
codigo_contrato	Cadena (string)	30	SQL: NOT NULL (codigo_contrato); SQL: UNIQUE (codigo_contrato)	Sí	Obligatorio en el modelo. [CONTRATO]
tipo_contrato	Cadena (string)	50	SQL: NOT NULL (tipo_contrato); App: Término indefinido, Término fijo, Prestación de servicios, Por obra o labor u Otro.	Sí	Modalidad del contrato. [CONTRATO]
fecha_inicio	Fecha (date)	—	SQL: NOT NULL (fecha_inicio)	Sí	Obligatorio en el modelo. [CONTRATO]
fecha_finalizacion	Fecha (date)	—	App: sin restricción adicional	No	Opcional en el modelo. [CONTRATO]
descripcion	Texto (text)	—	App: sin restricción adicional	No	Opcional en el modelo. [CONTRATO]
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
id_profesional	Entero (int)	—	SQL: NOT NULL (id_profesional); SQL: GENERATED BY DEFAULT AS IDENTITY (id_profesional)	Identificador único autogenerado por la base de datos. [PROFESIONAL]
id_persona	Entero (int)	—	SQL: NOT NULL (id_persona); SQL: GENERATED BY DEFAULT AS IDENTITY (id_persona)	Identificador único autogenerado por la base de datos. [PERSONA]
numero_colegiatura	Cadena (string)	30	SQL: UNIQUE (numero_colegiatura)	Opcional en el modelo. [PROFESIONAL]
especialidades	Cadena (string)	—	App: validación de formulario en el servidor	Nombres de las especialidades asociadas al profesional.
id_contrato	Entero (int)	—	SQL: NOT NULL (id_contrato); SQL: GENERATED BY DEFAULT AS IDENTITY (id_contrato)	Identificador único autogenerado por la base de datos. [CONTRATO]
codigo_contrato	Cadena (string)	30	SQL: NOT NULL (codigo_contrato); SQL: UNIQUE (codigo_contrato)	Obligatorio en el modelo. [CONTRATO]
estado_profesional	Cadena (string)	10	SQL: NOT NULL (estado_profesional); SQL: DEFAULT 'activo'; App: activo o inactivo.	Estado de la vinculación del profesional con el contrato. [PROFESIONAL_CONTRATO]
mensaje	Cadena (string)	—	App: validación de formulario en el servidor	Texto fijo que confirma la operación realizada.
REGLAS DE NEGOCIO
ID	Descripción
RN-01	El tipo y número de documento del profesional deben ser únicos en el sistema.
RN-02	La colegiatura, si se ingresa, debe ser única.
RN-03	El profesional se registra automáticamente en estado activo.
RN-04	Solo los profesionales activos pueden asignarse a citas.

DIAGRAMA DE FLUJO

CU_10 — Consultar Profesional
INFORMACIÓN GENERAL
Código	CU_10
Nombre	Consultar Profesional
Módulo	Gestión de Profesionales
Actores	Administrador
Tipo	Secundario
CU relacionados	CU_09 (Registrar profesional), CU_11 (Actualizar datos), CU_12 (Activar/desactivar profesional), CU_25 (Solicitar cita), CU_27 (Gestionar solicitud).
DESCRIPCIÓN
Permite al administrador buscar profesionales por filtros (nombre, documento, especialidad, estado) y ver su ficha. La ficha incluye el resumen de citas atendidas.

PRECONDICIONES
- El administrador inició sesión.

POSTCONDICIONES
- Se visualiza la información.
- No se modifican datos.

FLUJO NORMAL
Paso	Actor	Acción
1	Administrador	El administrador accede a “Consultar profesional” e ingresa al menos un filtro.
2	Sistema	El sistema lista profesionales coincidentes (paginado).
3	Administrador	El administrador selecciona uno.
4	Sistema	El sistema muestra la ficha completa + cantidad de citas del día y próximas citas.
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
No aplica	—	—
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	Sin filtros. (paso 1)	“Ingrese al menos un criterio”.
FE-02	Sin coincidencias. (paso 2)	“No se encontraron profesionales con esos criterios”.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
termino_busqueda	Cadena (string)	—	App: validación de formulario en el servidor	Sí	Texto de búsqueda por nombre, apellido, documento o username.
estado_profesional	Cadena (string)	10	SQL: NOT NULL (estado_profesional); SQL: DEFAULT 'activo'; App: activo o inactivo.	Sí	Estado de la vinculación del profesional con el contrato. [PROFESIONAL_CONTRATO]
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
profesionales	Cadena (string)	—	App: validación de formulario en el servidor	Listado paginado de profesionales con matrícula, especialidades, estado de cuenta y contrato vigente.
total_registros	Cadena (string)	—	App: validación de formulario en el servidor	Cantidad total de registros que cumplen el filtro.
pagina	Cadena (string)	—	App: validación de formulario en el servidor	Página actual del listado paginado.
REGLAS DE NEGOCIO
ID	Descripción
RN-01	Debe ingresarse al menos un filtro de búsqueda.
RN-02	El listado de resultados es paginado.
RN-03	La consulta no modifica datos.

DIAGRAMA DE FLUJO

CU_11 — Actualizar Datos del Profesional
INFORMACIÓN GENERAL
Código	CU_11
Nombre	Actualizar Datos del Profesional
Módulo	Gestión de Profesionales
Actores	Administrador
Tipo	Primario
CU relacionados	CU_10 (Consultar profesional), CU_12 (Activar/desactivar profesional).
DESCRIPCIÓN
Permite al administrador modificar los datos de un profesional existente (especialidad, teléfono, email, observaciones). El documento y la colegiatura son más sensibles y se cambian solo en casos justificados.

PRECONDICIONES
- El profesional existe.
- El administrador inició sesión.

POSTCONDICIONES
- Datos actualizados, con el id_profesional conservado para no romper citas previas.

FLUJO NORMAL
Paso	Actor	Acción
1	Administrador	El administrador localiza al profesional (CU_10) y selecciona “Actualizar”.
2	Sistema	El sistema carga los datos en modo edición.
3	Administrador	El administrador modifica uno o varios campos.
4	Sistema	Validación de formatos y de unicidad si cambió documento o colegiatura.
5	Administrador	Confirma.
6	Sistema	El sistema guarda los cambios, registra fecha_modificacion y muestra “Datos actualizados”.
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
No aplica	—	—
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	Cambia documento o colegiatura y ya existe otro profesional con esos valores. (paso 4)	El sistema rechaza y muestra mensaje específico.
FE-02	El profesional está inactivo. (paso 1)	El sistema permite la edición pero advierte “El profesional está inactivo. Las modificaciones no lo reactivarán”.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
id_profesional	Entero (int)	—	SQL: NOT NULL (id_profesional); SQL: GENERATED BY DEFAULT AS IDENTITY (id_profesional)	Sí	PK autogenerado. [PROFESIONAL]
nombres	Cadena (string)	100	SQL: NOT NULL (nombres)	Sí	Obligatorio en el modelo. [PERSONA]
apellidos	Cadena (string)	100	SQL: NOT NULL (apellidos)	Sí	Obligatorio en el modelo. [PERSONA]
numero_colegiatura	Cadena (string)	30	SQL: UNIQUE (numero_colegiatura)	No	Número de registro profesional. Único si se ingresa. [PROFESIONAL]
observaciones	Cadena (string)	500	App: sin restricción adicional	No	Notas internas (turnos, disponibilidades). [PROFESIONAL]
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
id_profesional	Entero (int)	—	SQL: NOT NULL (id_profesional); SQL: GENERATED BY DEFAULT AS IDENTITY (id_profesional)	Identificador único autogenerado por la base de datos. [PROFESIONAL]
observaciones	Cadena (string)	500	App: sin restricción adicional	Opcional en el modelo. [PROFESIONAL]
fecha_modificacion	Fecha y hora (datetime)	—	App: sin restricción adicional	Opcional en el modelo. [PROFESIONAL]
mensaje	Cadena (string)	—	App: validación de formulario en el servidor	Texto fijo que confirma la operación realizada.
REGLAS DE NEGOCIO
ID	Descripción
RN-01	Si se modifica el documento o la colegiatura, debe validarse que sigan siendo únicos.
RN-02	El id_profesional se conserva para no afectar las citas previas.
RN-03	Editar un profesional inactivo no lo reactiva.
RN-04	Cada modificación registra la fecha_modificacion.

DIAGRAMA DE FLUJO

CU_12 — Gestionar Contrato del Profesional
INFORMACIÓN GENERAL
Código	CU_12
Nombre	Gestionar Contrato del Profesional
Módulo	Gestión de Profesionales
Actores	Administrador
Tipo	Primario
CU relacionados	CU_10 (Consultar profesional), CU_25 (Solicitar cita), CU_27 (Gestionar solicitud), CU_28 (Modificar cita).
DESCRIPCIÓN
Permite al administrador registrar el contrato del profesional con su código, tipo, fecha de inicio y fecha de finalización opcional. Al registrar el contrato, la vigencia profesional queda activa en PROFESIONAL_CONTRATO; el vínculo pasa a inactivo cuando vence CONTRATO.fecha_finalizacion y, si no queda otro contrato vigente, la cuenta asociada queda inactiva.

PRECONDICIONES
- El profesional existe.
- El administrador inició sesión.

POSTCONDICIONES
- El contrato queda registrado en CONTRATO y vinculado al profesional con estado profesional activo.
- El profesional queda habilitado para ser asignado a citas (Proceso 5).

FLUJO NORMAL
Paso	Actor	Acción
1	Administrador	El administrador localiza al profesional (CU_10) y selecciona “Registrar contrato”.
2	Sistema	El sistema muestra el formulario del contrato en blanco.
3	Administrador	El administrador ingresa código, tipo, detalle del tipo (solo si es “Otro”), fecha de inicio, fecha de finalización opcional y descripción.
4	Sistema	El sistema valida en el servidor: código obligatorio de hasta 30 caracteres alfanuméricos, tipo dentro del catálogo, fechas válidas y fecha de finalización no anterior a la fecha de inicio.
5	Administrador	El administrador confirma el registro.
6	Sistema	El sistema inserta el contrato y su vínculo con el profesional con estado profesional activo.
7	Sistema	El sistema muestra “Contrato registrado y vigencia profesional activada” y vuelve al listado de profesionales.
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
No aplica	—	—
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	Código de contrato duplicado. (paso 6)	“El código de contrato ya está registrado”.
FE-02	Datos del contrato no válidos. (paso 4)	Mensaje de validación del servidor: código, tipo, detalle o fechas incorrectos.
FE-03	Fecha de finalización anterior al inicio. (paso 4)	“Las fechas del contrato no son válidas”.
FE-04	Contrato a término indefinido con fecha de finalización. (paso 4)	“Un contrato a término indefinido no lleva fecha de finalización”.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
id_profesional	Entero (int)	—	SQL: NOT NULL (id_profesional); SQL: GENERATED BY DEFAULT AS IDENTITY (id_profesional)	Sí	PK autogenerado. [PROFESIONAL]
codigo_contrato	Cadena (string)	30	SQL: NOT NULL (codigo_contrato); SQL: UNIQUE (codigo_contrato)	Sí	Obligatorio en el modelo. [CONTRATO]
tipo_contrato	Cadena (string)	50	SQL: NOT NULL (tipo_contrato); App: Término indefinido, Término fijo, Prestación de servicios, Por obra o labor u Otro.	Sí	Modalidad del contrato. [CONTRATO]
fecha_inicio	Fecha (date)	—	SQL: NOT NULL (fecha_inicio)	Sí	Obligatorio en el modelo. [CONTRATO]
fecha_finalizacion	Fecha (date)	—	App: sin restricción adicional	No	Opcional en el modelo. [CONTRATO]
descripcion	Texto (text)	—	App: sin restricción adicional	No	Opcional en el modelo. [CONTRATO]
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
id_contrato	Entero (int)	—	SQL: NOT NULL (id_contrato); SQL: GENERATED BY DEFAULT AS IDENTITY (id_contrato)	Identificador único autogenerado por la base de datos. [CONTRATO]
estado_profesional	Cadena (string)	10	SQL: NOT NULL (estado_profesional); SQL: DEFAULT 'activo'; App: activo o inactivo.	Estado de la vinculación del profesional con el contrato. [PROFESIONAL_CONTRATO]
fecha_modificacion	Fecha y hora (datetime)	—	App: sin restricción adicional	Opcional en el modelo. [USUARIO]
mensaje	Cadena (string)	—	App: validación de formulario en el servidor	Texto fijo que confirma la operación realizada.
REGLAS DE NEGOCIO
ID	Descripción
RN-01	Un profesional inactivo deja de aparecer como opción en la asignación de citas.
RN-02	Para desactivar un profesional con citas futuras programadas, estas deben reasignarse antes.
RN-03	La vigencia del profesional depende de sus contratos: un contrato con fecha de finalización vencida marca el vínculo como inactivo y, si no queda otro contrato vigente, la cuenta asociada queda inactiva.
RN-04	El historial y las citas pasadas se conservan íntegros.

DIAGRAMA DE FLUJO

CU_13 — Consultar Mis Datos (Profesional)
INFORMACIÓN GENERAL
Código	CU_13
Nombre	Consultar Mis Datos (Profesional)
Módulo	Gestión de Profesionales
Actores	Profesional
Tipo	Secundario
CU relacionados	CU_11 (Actualizar datos del profesional, mediante solicitud al administrador).
DESCRIPCIÓN
Permite al profesional ver sus propios datos registrados en el sistema y su agenda de citas. Solo lectura: no puede modificar nada por su cuenta.

PRECONDICIONES
- El profesional tiene sesión activa y un id_profesional válido.

POSTCONDICIONES
- Visualización de sus datos.
- No hay modificaciones.

FLUJO NORMAL
Paso	Actor	Acción
1	Profesional	El profesional accede a “Mi perfil”.
2	Sistema	El sistema recupera su id_profesional desde la sesión activa.
3	Sistema	El sistema muestra sus datos personales y, debajo, sus citas pendientes para hoy y los próximos 7 días.
4	Profesional	Si necesita modificar algo, el profesional cierra la vista y contacta al administrador.
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
No aplica	—	—
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	Sesión expirada. (paso 2)	Redirige al inicio de sesión.
FE-02	El usuario logueado no es un profesional vinculado. (paso 2)	“Su cuenta no está asociada a un profesional activo”.
FE-03	Datos desactualizados. (paso 4)	Mensaje informativo: “Para modificar datos, solicítelo al administrador”.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
id_persona	Entero (int)	—	SQL: NOT NULL (id_persona); SQL: GENERATED BY DEFAULT AS IDENTITY (id_persona)	Sí	Identificador único autogenerado por la base de datos. [PERSONA]
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
id_persona	Entero (int)	—	SQL: NOT NULL (id_persona); SQL: GENERATED BY DEFAULT AS IDENTITY (id_persona)	Identificador único autogenerado por la base de datos. [PERSONA]
nombres	Cadena (string)	100	SQL: NOT NULL (nombres)	Obligatorio en el modelo. [PERSONA]
apellidos	Cadena (string)	100	SQL: NOT NULL (apellidos)	Obligatorio en el modelo. [PERSONA]
tipo_documento	Cadena (string)	20	SQL: UNIQUE (tipo_documento); SQL: CHECK CK_PERSONA_DOCUMENTO_COMPLETO; App: texto libre de hasta 20 caracteres.	Tipo de documento de identidad. [PERSONA]
numero_documento	Cadena (string)	20	SQL: UNIQUE (numero_documento); SQL: CHECK CK_PERSONA_DOCUMENTO_COMPLETO; App: texto libre de hasta 20 caracteres.	Número del documento de identidad. [PERSONA]
telefono_principal	Cadena (string)	20	App: sin restricción adicional	Opcional en el modelo. [PERSONA]
telefono_secundario	Cadena (string)	20	App: sin restricción adicional	Opcional en el modelo. [PERSONA]
correo	Cadena (string)	100	App: formato de correo válido.	Correo electrónico de contacto. [PERSONA]
numero_colegiatura	Cadena (string)	30	SQL: UNIQUE (numero_colegiatura)	Opcional en el modelo. [PROFESIONAL]
especialidades	Cadena (string)	—	App: validación de formulario en el servidor	Nombres de las especialidades asociadas al profesional.
REGLAS DE NEGOCIO
ID	Descripción
RN-01	El profesional solo ve sus propios datos de perfil.
RN-02	El profesional no puede modificar su perfil ni el estado de su contrato.
RN-03	La vinculación entre la cuenta y el perfil se resuelve por id_persona.
RN-04	El perfil se muestra junto con las especialidades asociadas y la vigencia de sus contratos.

DIAGRAMA DE FLUJO

## Proceso 3 — Gestión de Propietarios

CU_14 — Registrar Propietario
INFORMACIÓN GENERAL
Código	CU_14
Nombre	Registrar Propietario
Módulo	Gestión de Propietarios
Actores	Recepcionista
Tipo	Primario
CU relacionados	CU_15 (Consultar propietario), CU_19 (Registrar mascota).
DESCRIPCIÓN
Permite al recepcionista dar de alta en el sistema a la persona responsable de una o varias mascotas, capturando sus datos personales y de contacto. El sistema valida que el documento de identidad no esté registrado previamente.

PRECONDICIONES
- El recepcionista ha iniciado sesión en el sistema.
- El propietario no está registrado previamente (validado en el paso 6).

POSTCONDICIONES
- Existe un nuevo registro activo en la tabla PERSONA con todos sus datos válidos.
- El propietario queda disponible para asociarle mascotas y crearle citas.

FLUJO NORMAL
Paso	Actor	Acción
1	Recepcionista	El recepcionista accede al módulo “Gestión de Propietarios” y selecciona “Registrar nuevo propietario”.
2	Sistema	El sistema muestra el formulario de registro en blanco.
3	Recepcionista	El recepcionista ingresa los datos solicitados (nombre, apellido, tipo y número de documento, email, teléfonos, dirección, observaciones).
4	Sistema	El sistema valida en tiempo real los formatos: documento (alfanumérico, 8 a 20 caracteres), email (formato válido si se ingresó), teléfono (solo dígitos, +, espacios), obligatoriedad de campos mínimos.
5	Recepcionista	El recepcionista confirma el registro.
6	Sistema	El sistema verifica que no exista otro propietario con el mismo tipo y número de documento.
7	Sistema	El sistema almacena el registro con estado activo, fecha de registro = ahora y usuario_registro = recepcionista actual. Devuelve el id_persona generado.
8	Sistema	El sistema muestra un mensaje de confirmación: “Propietario registrado correctamente”.
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
FA-01	El recepcionista cancela la operación. (paso 5)	El sistema descarta los datos ingresados y vuelve al listado sin guardar nada.
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	Falta un campo obligatorio (nombre, apellido, tipo/número de documento o teléfono principal). (paso 4)	El sistema muestra el mensaje “Campo obligatorio: [nombre del campo]” junto al campo faltante y no permite continuar hasta que se complete.
FE-02	El email no cumple el formato válido. (paso 4)	El sistema muestra “Formato de correo inválido” y rechaza el avance.
FE-03	El teléfono contiene caracteres no permitidos. (paso 4)	El sistema muestra “Solo se permiten dígitos, espacios y signo +”.
FE-04	Ya existe un propietario con el mismo tipo y número de documento. (paso 6)	El sistema muestra “Ya existe un propietario registrado con ese documento” y ofrece la opción “Ir a consultar propietario existente”.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
nombres	Cadena (string)	100	SQL: NOT NULL (nombres)	Sí	Obligatorio en el modelo. [PERSONA]
apellidos	Cadena (string)	100	SQL: NOT NULL (apellidos)	Sí	Apellidos del propietario. Solo letras y espacios. [PERSONA]
tipo_documento	Cadena (string)	20	SQL: UNIQUE (tipo_documento); SQL: CHECK CK_PERSONA_DOCUMENTO_COMPLETO; App: texto libre de hasta 20 caracteres.	No	Tipo de documento de identidad. [PERSONA]
numero_documento	Cadena (string)	20	SQL: UNIQUE (numero_documento); SQL: CHECK CK_PERSONA_DOCUMENTO_COMPLETO; App: texto libre de hasta 20 caracteres.	No	Número del documento de identidad. [PERSONA]
telefono_principal	Cadena (string)	20	App: sin restricción adicional	No	Teléfono de contacto principal. Solo dígitos, espacios y signo +. [PERSONA]
telefono_secundario	Cadena (string)	20	App: sin restricción adicional	No	Teléfono alternativo. Mismo formato que el principal. [PERSONA]
correo	Cadena (string)	100	App: formato de correo válido.	No	Correo electrónico de contacto. [PERSONA]
username	Cadena (string)	30	SQL: NOT NULL (username); SQL: UNIQUE (username); App: hasta 30 caracteres; solo letras, números, punto, guion y guion bajo.	Sí	Nombre de acceso del usuario. [USUARIO]
password	Cadena (string)	—	App: validación de formulario en el servidor	Sí	Contraseña de acceso. Se transforma con hash antes de guardarse; nunca se almacena en texto plano.
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
id_persona	Entero (int)	—	SQL: NOT NULL (id_persona); SQL: GENERATED BY DEFAULT AS IDENTITY (id_persona)	Identificador único autogenerado por la base de datos. [PERSONA]
id_usuario	Entero (int)	—	SQL: NOT NULL (id_usuario); SQL: GENERATED BY DEFAULT AS IDENTITY (id_usuario)	Identificador único autogenerado por la base de datos. [USUARIO]
username	Cadena (string)	30	SQL: NOT NULL (username); SQL: UNIQUE (username); App: hasta 30 caracteres; solo letras, números, punto, guion y guion bajo.	Nombre de acceso del usuario. [USUARIO]
id_rol	Entero (int)	—	SQL: NOT NULL (id_rol); SQL: GENERATED BY DEFAULT AS IDENTITY (id_rol)	Identificador único autogenerado por la base de datos. [ROL]
estado	Cadena (string)	15	SQL: NOT NULL (estado); SQL: DEFAULT 'activo'; App: activo o inactivo.	Estado de la cuenta de acceso. [USUARIO]
fecha_creacion	Fecha y hora (datetime)	—	SQL: NOT NULL (fecha_creacion)	Obligatorio en el modelo. [USUARIO]
REGLAS DE NEGOCIO
ID	Descripción
RN-01	El tipo y número de documento no pueden repetirse cuando ambos se informan; pueden quedar ambos en NULL.
RN-02	Son obligatorios los nombres y los apellidos. Tipo y número de documento se informan juntos o ninguno, y el teléfono principal y el correo son opcionales.
RN-03	El correo, si se ingresa, debe tener formato válido.
RN-04	El teléfono solo admite dígitos, espacios y el signo +.
RN-05	La persona queda registrada en PERSONA y la cuenta se crea en USUARIO con estado activo y el recepcionista actual como usuario_creacion.

DIAGRAMA DE FLUJO

CU_15 — Consultar Propietario
INFORMACIÓN GENERAL
Código	CU_15
Nombre	Consultar Propietario
Módulo	Gestión de Propietarios
Actores	Recepcionista
Tipo	Secundario
CU relacionados	CU_14 (Registrar propietario), CU_16 (Actualizar datos), CU_17 (Desactivar propietario), CU_23 (Consultar mascotas), CU_25 (Solicitar cita).
DESCRIPCIÓN
Permite al recepcionista buscar uno o varios propietarios a partir de filtros (número de documento, nombre, apellido, teléfono o estado). Como resultado se muestra la información completa del propietario y un resumen de sus mascotas y citas activas.

PRECONDICIONES
- El recepcionista ha iniciado sesión en el sistema.

POSTCONDICIONES
- El recepcionista visualiza la información del propietario buscado.
- No se realizan cambios en los datos.

FLUJO NORMAL
Paso	Actor	Acción
1	Recepcionista	El recepcionista accede al módulo “Gestión de Propietarios” y selecciona “Consultar propietario”.
2	Sistema	El sistema muestra los filtros de búsqueda: documento, nombre, apellido, teléfono, estado (activo/inactivo/todos).
3	Recepcionista	El recepcionista ingresa al menos un criterio de búsqueda y selecciona “Buscar”.
4	Sistema	El sistema ejecuta la búsqueda y muestra un listado paginado de propietarios que coincidan con los criterios.
5	Recepcionista	El recepcionista selecciona un propietario de la lista.
6	Sistema	El sistema muestra la ficha completa del propietario (todos sus datos) y, debajo, una sección con el listado de sus mascotas y otra con sus citas activas y recientes.
7	Recepcionista	El recepcionista puede optar por: actualizar datos (ir a CU_16), desactivar (ir a CU_17), registrar una nueva mascota para este propietario (CU_19) o solicitar una cita (CU_25).
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
No aplica	—	—
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	No se ingresa ningún criterio de búsqueda. (paso 3)	El sistema muestra “Debe ingresar al menos un criterio de búsqueda”.
FE-02	No se encuentran coincidencias. (paso 4)	El sistema muestra “No se encontraron propietarios con esos criterios” y sugiere registrar uno nuevo.
FE-03	El criterio de búsqueda es demasiado corto (por ejemplo, una sola letra). (paso 4)	El sistema sugiere al menos 3 caracteres para nombre/apellido o 4 para documento/teléfono.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
termino_busqueda	Cadena (string)	—	App: validación de formulario en el servidor	Sí	Texto de búsqueda por nombre, apellido, documento o username.
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
propietarios	Cadena (string)	—	App: validación de formulario en el servidor	Listado paginado de personas propietarias con sus datos de identificación y contacto.
total_registros	Cadena (string)	—	App: validación de formulario en el servidor	Cantidad total de registros que cumplen el filtro.
pagina	Cadena (string)	—	App: validación de formulario en el servidor	Página actual del listado paginado.
REGLAS DE NEGOCIO
ID	Descripción
RN-01	Debe ingresarse al menos un criterio de búsqueda.
RN-02	Se sugiere un mínimo de 3 caracteres para nombre/apellido y 4 para documento/teléfono.
RN-03	La consulta no modifica datos.

DIAGRAMA DE FLUJO

CU_16 — Actualizar Datos del Propietario
INFORMACIÓN GENERAL
Código	CU_16
Nombre	Actualizar Datos del Propietario
Módulo	Gestión de Propietarios
Actores	Recepcionista
Tipo	Primario
CU relacionados	CU_15 (Consultar propietario), CU_17 (Desactivar propietario).
DESCRIPCIÓN
Permite al recepcionista modificar los datos personales o de contacto de un propietario ya registrado. La operación es solicitada por el propietario de forma verbal o escrita en la clínica, y nunca ejecutada por él directamente en el sistema.

PRECONDICIONES
- El propietario existe en el sistema (activo o inactivo).
- El recepcionista ha iniciado sesión.

POSTCONDICIONES
- Los datos del propietario quedan actualizados.
- El campo fecha_modificacion refleja el momento del cambio.
- El propietario mantiene el mismo id_persona y, por lo tanto, todas sus mascotas, citas e historial clínico siguen vinculados correctamente.

FLUJO NORMAL
Paso	Actor	Acción
1	Recepcionista	El recepcionista busca al propietario (CU_15) y, desde su ficha, selecciona “Actualizar datos”.
2	Sistema	El sistema muestra el formulario con los datos actuales del propietario en modo edición.
3	Recepcionista	El recepcionista modifica los campos necesarios.
4	Sistema	El sistema valida los formatos modificados (mismas reglas que en CU_14).
5	Recepcionista	El recepcionista confirma los cambios.
6	Sistema	El sistema valida nuevamente la unicidad del documento si este fue modificado.
7	Sistema	El sistema actualiza el registro, registra la fecha_modificacion y el usuario que realizó el cambio. Muestra “Datos actualizados correctamente”.
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
FA-01	El recepcionista cancela la edición. (paso 5)	El sistema descarta los cambios y vuelve a mostrar la ficha en modo lectura.
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	Algún campo modificado no cumple el formato esperado. (paso 4)	Se muestra el mensaje de error específico en el campo afectado.
FE-02	El nuevo documento ya pertenece a otro propietario. (paso 6)	El sistema muestra “Ya existe otro propietario con ese documento” y no guarda los cambios.
FE-03	El propietario está en estado inactivo. (paso 1)	El sistema permite consultar la ficha, pero advierte que el propietario está inactivo. Para continuar con nuevas operaciones, debe reactivarse el registro desde la gestión de propietarios.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
id_persona	Entero (int)	—	SQL: NOT NULL (id_persona); SQL: GENERATED BY DEFAULT AS IDENTITY (id_persona)	Sí	Identificador único interno, autogenerado (PK). [PERSONA]
nombres	Cadena (string)	100	SQL: NOT NULL (nombres)	Sí	Obligatorio en el modelo. [PERSONA]
apellidos	Cadena (string)	100	SQL: NOT NULL (apellidos)	Sí	Apellidos del propietario. Solo letras y espacios. [PERSONA]
tipo_documento	Cadena (string)	20	SQL: UNIQUE (tipo_documento); SQL: CHECK CK_PERSONA_DOCUMENTO_COMPLETO; App: texto libre de hasta 20 caracteres.	No	Tipo de documento de identidad. [PERSONA]
numero_documento	Cadena (string)	20	SQL: UNIQUE (numero_documento); SQL: CHECK CK_PERSONA_DOCUMENTO_COMPLETO; App: texto libre de hasta 20 caracteres.	No	Número del documento de identidad. [PERSONA]
telefono_principal	Cadena (string)	20	App: sin restricción adicional	No	Teléfono de contacto principal. Solo dígitos, espacios y signo +. [PERSONA]
telefono_secundario	Cadena (string)	20	App: sin restricción adicional	No	Teléfono alternativo. Mismo formato que el principal. [PERSONA]
correo	Cadena (string)	100	App: formato de correo válido.	No	Correo electrónico de contacto. [PERSONA]
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
id_persona	Entero (int)	—	SQL: NOT NULL (id_persona); SQL: GENERATED BY DEFAULT AS IDENTITY (id_persona)	Identificador único autogenerado por la base de datos. [PERSONA]
fecha_modificacion	Fecha y hora (datetime)	—	App: sin restricción adicional	Opcional en el modelo. [USUARIO]
mensaje	Cadena (string)	—	App: validación de formulario en el servidor	Texto fijo que confirma la operación realizada.
REGLAS DE NEGOCIO
ID	Descripción
RN-01	Se aplican las mismas reglas de formato que en el registro (CU_14).
RN-02	Si se modifica el documento, el par informado no puede repetir el de otra persona.
RN-03	La persona conserva su id_persona; sus mascotas, citas e historial siguen vinculados.
RN-04	Solo el Administrador o el Recepcionista modifica los datos; el propietario los solicita.
RN-05	El esquema no registra fecha ni usuario de auditoría en PERSONA, de modo que la trazabilidad del cambio no queda persistida en la tabla.

DIAGRAMA DE FLUJO

CU_17 — Desactivar Propietario
INFORMACIÓN GENERAL
Código	CU_17
Nombre	Desactivar Propietario
Módulo	Gestión de Propietarios
Actores	Recepcionista
Tipo	Primario
CU relacionados	CU_15 (Consultar propietario), CU_16 (Actualizar datos).
DESCRIPCIÓN
Permite al recepcionista marcar a un propietario como inactivo cuando ya no es cliente de la clínica. No se eliminan sus datos ni su historial: se realiza una baja lógica para preservar la integridad referencial con mascotas, citas y atenciones previas.

PRECONDICIONES
- El propietario existe y está activo.
- No tiene citas activas.

POSTCONDICIONES
- El propietario queda inactivo.
- Sus datos, mascotas, citas pasadas y atenciones previas se conservan íntegros para consultas históricas.

FLUJO NORMAL
Paso	Actor	Acción
1	Recepcionista	El recepcionista busca al propietario (CU_15) y, desde su ficha, selecciona “Desactivar propietario”.
2	Sistema	El sistema muestra un mensaje de confirmación: “¿Está seguro de desactivar a este propietario? Sus mascotas, citas e historial no se eliminarán.”
3	Recepcionista	El recepcionista confirma la desactivación.
4	Sistema	El sistema verifica que el propietario no tenga citas activas (en estado Programada o En espera).
5	Sistema	El sistema cambia el estado del propietario a inactivo, registra la fecha de modificación y muestra “Propietario desactivado correctamente”.
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
FA-01	El recepcionista cancela la confirmación. (paso 3)	El sistema cierra el diálogo y mantiene al propietario activo.
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	El propietario tiene citas activas (Programada o En espera). (paso 4)	El sistema muestra “No se puede desactivar: el propietario tiene N cita(s) activa(s). Cancele o complete las citas antes de desactivar.”
FE-02	El propietario ya estaba inactivo. (paso 5)	El sistema muestra “El propietario ya se encuentra inactivo” y no realiza cambios.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
id_persona	Entero (int)	—	SQL: NOT NULL (id_persona); SQL: GENERATED BY DEFAULT AS IDENTITY (id_persona)	Sí	Identificador único interno, autogenerado (PK). [PERSONA]
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
id_persona	Entero (int)	—	SQL: NOT NULL (id_persona); SQL: GENERATED BY DEFAULT AS IDENTITY (id_persona)	Identificador único autogenerado por la base de datos. [PERSONA]
mensaje	Cadena (string)	—	App: validación de formulario en el servidor	Texto fijo que confirma la operación realizada.
REGLAS DE NEGOCIO
ID	Descripción
RN-01	La baja de un propietario es lógica y se aplica sobre la persona; no existe una tabla de propietarios con estado propio.
RN-02	No se puede dar de baja a una persona con citas activas (Programada o En espera).
RN-03	Los datos, mascotas, citas pasadas y atenciones previas se conservan.
RN-04	La baja se aplica desde la gestión de personas; el propietario deja de poder iniciar sesión como tal.

DIAGRAMA DE FLUJO

CU_18 — Consultar Mis Datos (Propietario)
INFORMACIÓN GENERAL
Código	CU_18
Nombre	Consultar Mis Datos (Propietario)
Módulo	Gestión de Propietarios
Actores	Propietario
Tipo	Secundario
CU relacionados	CU_16 (Actualizar datos, mediante solicitud al recepcionista).
DESCRIPCIÓN
Permite al propietario visualizar los datos personales y de contacto que la clínica tiene registrados a su nombre. Es un caso de uso de solo lectura: el propietario no puede modificar ningún campo desde aquí. Si detecta que un dato es incorrecto, debe solicitar al recepcionista su corrección.

PRECONDICIONES
- El propietario tiene una cuenta activa y existe una persona registrada en PERSONA vinculada a esa cuenta.

POSTCONDICIONES
- El propietario visualiza su información.
- No se realizan cambios en los datos.

FLUJO NORMAL
Paso	Actor	Acción
1	Propietario	El propietario accede a su perfil desde el portal o la app de la clínica.
2	Sistema	El sistema valida la sesión del propietario y recupera su id_persona a partir del usuario autenticado.
3	Sistema	El sistema muestra los datos personales y de contacto del propietario en modo lectura: nombre, apellido, documento, email, teléfonos y dirección.
4	Propietario	El propietario revisa la información y, si todo está correcto, cierra la vista.
5	Sistema	El sistema registra la consulta (auditoría) y muestra opcionalmente sus mascotas y próximas citas.
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
No aplica	—	—
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	La sesión del propietario expiró o no es válida. (paso 2)	El sistema redirige al inicio de sesión y muestra “Por favor, ingrese nuevamente”.
FE-02	El propietario autenticado no tiene un id_persona vinculado. (paso 2)	El sistema muestra “Su cuenta aún no está vinculada a un registro de propietario. Acérquese a la clínica para finalizar su registro”.
FE-03	El propietario detecta un dato incorrecto. (paso 4)	El sistema muestra el mensaje informativo “Si necesita corregir algún dato, por favor solicítelo al recepcionista en la clínica. Por su seguridad, no se permite la modificación directa desde este portal.”
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
id_persona	Entero (int)	—	SQL: NOT NULL (id_persona); SQL: GENERATED BY DEFAULT AS IDENTITY (id_persona)	Sí	Identificador único interno, autogenerado (PK). [PERSONA]
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
id_persona	Entero (int)	—	SQL: NOT NULL (id_persona); SQL: GENERATED BY DEFAULT AS IDENTITY (id_persona)	Identificador único autogenerado por la base de datos. [PERSONA]
nombres	Cadena (string)	100	SQL: NOT NULL (nombres)	Obligatorio en el modelo. [PERSONA]
apellidos	Cadena (string)	100	SQL: NOT NULL (apellidos)	Obligatorio en el modelo. [PERSONA]
tipo_documento	Cadena (string)	20	SQL: UNIQUE (tipo_documento); SQL: CHECK CK_PERSONA_DOCUMENTO_COMPLETO; App: texto libre de hasta 20 caracteres.	Tipo de documento de identidad. [PERSONA]
numero_documento	Cadena (string)	20	SQL: UNIQUE (numero_documento); SQL: CHECK CK_PERSONA_DOCUMENTO_COMPLETO; App: texto libre de hasta 20 caracteres.	Número del documento de identidad. [PERSONA]
telefono_principal	Cadena (string)	20	App: sin restricción adicional	Opcional en el modelo. [PERSONA]
telefono_secundario	Cadena (string)	20	App: sin restricción adicional	Opcional en el modelo. [PERSONA]
correo	Cadena (string)	100	App: formato de correo válido.	Correo electrónico de contacto. [PERSONA]
mascotas	Cadena (string)	—	App: validación de formulario en el servidor	Listado de mascotas con los datos de la ficha y su situación.
citas	Cadena (string)	—	App: validación de formulario en el servidor	Listado de citas con fecha, hora, mascota, profesional y estado.
REGLAS DE NEGOCIO
ID	Descripción
RN-01	El propietario solo puede ver sus propios datos (modo lectura).
RN-02	El id_persona se obtiene de la sesión autenticada.
RN-03	Cualquier corrección debe solicitarse al recepcionista.

DIAGRAMA DE FLUJO

## Proceso 4 — Gestión de Mascotas

CU_19 — Registrar Mascota
INFORMACIÓN GENERAL
Código	CU_19
Nombre	Registrar Mascota
Módulo	Gestión de Mascotas
Actores	Recepcionista
Tipo	Primario
CU relacionados	CU_14 (Registrar propietario), CU_20 (Consultar mascota), CU_25 (Solicitar cita).
DESCRIPCIÓN
Permite al recepcionista dar de alta una mascota en el sistema, asociándola a una persona propietaria (la asociación puede quedar vacía para animales rescatados). Captura los datos clínicos básicos (especie, raza, sexo) y opcionales (microchip, observaciones).

PRECONDICIONES
- La persona propietaria, si se informa, ya está registrada en PERSONA.
- El recepcionista inició sesión.

POSTCONDICIONES
- Existe un nuevo registro activo en MASCOTA, vinculado a la persona propietaria informada.
- La mascota queda disponible para crearle citas (Proceso 5).

FLUJO NORMAL
Paso	Actor	Acción
1	Recepcionista	El recepcionista accede a “Gestión de Mascotas” → “Registrar mascota”.
2	Sistema	El sistema muestra el formulario en blanco con un campo para buscar al propietario.
3	Recepcionista	El recepcionista busca al propietario por documento o nombre y lo selecciona.
4	Sistema	El sistema carga los datos del propietario y muestra el resto del formulario de mascota.
5	Recepcionista	El recepcionista ingresa: nombre, especie, raza, sexo, color, microchip (si tiene), observaciones.
6	Sistema	El sistema valida en tiempo real: obligatoriedad de nombre, especie y sexo; obligatoriedad de situacion; formato del microchip (alfanumérico 15 dígitos si se ingresa).
7	Recepcionista	El recepcionista confirma el registro.
8	Sistema	El sistema valida que el microchip no esté duplicado (si se ingresó).
9	Sistema	El sistema almacena la mascota con estado activo, la asocia al propietario y devuelve el id_mascota.
10	Sistema	El sistema muestra “Mascota registrada correctamente” y pregunta si desea crear una cita para ella.
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
No aplica	—	—
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	No se encuentra el propietario. (paso 3)	El sistema sugiere registrar al propietario primero (ir a CU_14).
FE-02	El propietario está inactivo. (paso 3)	El sistema advierte “El propietario está inactivo. Para registrar una mascota debe reactivarlo primero” y devuelve al módulo de Gestión de Propietarios.
FE-03	Falta un campo obligatorio (nombre, especie o sexo). (paso 6)	El sistema marca el campo faltante con el mensaje “Campo obligatorio”.
FE-04	La situación no fue informada. (paso 6)	El sistema muestra “El campo situacion es obligatorio”.
FE-05	Ya existe una mascota con ese microchip. (paso 8)	El sistema muestra “Microchip ya registrado en otra mascota” y bloquea el guardado.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
id_persona_propietario	Entero (int)	—	SQL: FK REFERENCES PERSONA(id_persona)	No	Persona propietaria de la mascota. Puede quedar vacía para animales rescatados. [MASCOTA]
nombre	Cadena (string)	50	SQL: NOT NULL (nombre)	Sí	Nombre de la mascota. [MASCOTA]
especie	Cadena (string)	30	SQL: NOT NULL (especie); App: texto libre (perro, gato, ave, conejo, hámster, reptil, otro).	Sí	Especie de la mascota. [MASCOTA]
raza	Cadena (string)	50	App: sin restricción adicional	No	Raza de la mascota (relevante principalmente para perros y gatos). [MASCOTA]
sexo	Cadena (string)	15	SQL: NOT NULL (sexo); App: Macho, Hembra o No especificado.	Sí	Sexo de la mascota. [MASCOTA]
fecha_nacimiento	Fecha (date)	—	App: sin restricción adicional	No	Opcional en el modelo. [MASCOTA]
color	Cadena (string)	50	App: sin restricción adicional	No	Color o patrón principal del pelaje/plumaje. [MASCOTA]
microchip	Cadena (string)	30	SQL: UNIQUE (microchip)	No	Número de microchip. Único en el sistema si se ingresa. [MASCOTA]
situacion	Cadena (string)	40	SQL: NOT NULL (situacion); App: situación de la mascota (adopción, rescate, tránsito, hospitalización). Texto libre.	Sí	Situación de la mascota en el centro (adopción, rescate, tránsito, hospitalización). [MASCOTA]
observaciones	Cadena (string)	500	App: sin restricción adicional	No	Notas generales: alergias conocidas, comportamiento, dieta, etc. [MASCOTA]
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
id_mascota	Entero (int)	—	SQL: NOT NULL (id_mascota); SQL: GENERATED BY DEFAULT AS IDENTITY (id_mascota)	Identificador único autogenerado por la base de datos. [MASCOTA]
id_persona_propietario	Entero (int)	—	SQL: FK REFERENCES PERSONA(id_persona)	Persona propietaria de la mascota. Puede quedar vacía para animales rescatados. [MASCOTA]
estado	Cadena (string)	15	SQL: NOT NULL (estado); SQL: DEFAULT 'activo'; App: activo, inactivo o fallecido.	Estado de la ficha de la mascota. [MASCOTA]
fecha_registro	Fecha y hora (datetime)	—	SQL: NOT NULL (fecha_registro)	Obligatorio en el modelo. [MASCOTA]
mensaje	Cadena (string)	—	App: validación de formulario en el servidor	Texto fijo que confirma la operación realizada.
REGLAS DE NEGOCIO
ID	Descripción
RN-01	La persona propietaria, si se informa, debe existir en PERSONA; el vínculo puede quedar vacío para animales rescatados.
RN-02	Son obligatorios: nombre, especie, sexo y situacion.
RN-03	La situacion describe el estado de la mascota en el centro y se registra como texto libre.
RN-04	El microchip, si se ingresa, no puede estar registrado en otra mascota.
RN-05	La mascota se registra en estado activo y con fecha de registro autogenerada.
RN-06	El peso no se registra en la ficha: se mide y se guarda en cada atención.

DIAGRAMA DE FLUJO

CU_20 — Consultar Mascota
INFORMACIÓN GENERAL
Código	CU_20
Nombre	Consultar Mascota
Módulo	Gestión de Mascotas
Actores	Recepcionista
Tipo	Secundario
CU relacionados	CU_19 (Registrar mascota), CU_21 (Actualizar datos), CU_22 (Desactivar mascota), CU_24 (Consultar historial), CU_25 (Solicitar cita).
DESCRIPCIÓN
Permite al recepcionista buscar una o varias mascotas a partir de filtros (nombre, especie, raza, propietario o microchip) y ver su ficha completa, incluyendo los datos del propietario asociado y el resumen de atenciones previas.

PRECONDICIONES
- El recepcionista inició sesión.

POSTCONDICIONES
- Se visualiza la información de la mascota y su propietario.
- No se modifican datos.

FLUJO NORMAL
Paso	Actor	Acción
1	Recepcionista	El recepcionista accede a “Consultar mascota”.
2	Sistema	El sistema muestra filtros: nombre, especie, raza, documento del propietario, microchip.
3	Recepcionista	El recepcionista ingresa al menos un criterio y selecciona “Buscar”.
4	Sistema	El sistema lista las mascotas que coincidan (paginado, máximo 20 por página).
5	Recepcionista	El recepcionista selecciona una mascota del listado.
6	Sistema	El sistema muestra la ficha: datos de la mascota, datos de su propietario y el historial de atenciones (últimas 5, con opción “ver todas”).
7	Recepcionista	Desde la ficha, el recepcionista puede: actualizar datos (CU_21), desactivar (CU_22), solicitar una cita (CU_25).
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
No aplica	—	—
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	No se ingresa ningún filtro. (paso 3)	El sistema muestra “Ingrese al menos un criterio de búsqueda”.
FE-02	No hay coincidencias. (paso 4)	El sistema muestra “No se encontraron mascotas con esos criterios”.
FE-03	La mascota está en estado fallecido. (paso 6)	El sistema muestra la ficha pero con un banner “Esta mascota figura como fallecida (fecha)” y deshabilita la creación de citas.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
termino_busqueda	Cadena (string)	—	App: validación de formulario en el servidor	Sí	Texto de búsqueda por nombre, apellido, documento o username.
especie	Cadena (string)	30	SQL: NOT NULL (especie); App: texto libre (perro, gato, ave, conejo, hámster, reptil, otro).	Sí	Especie de la mascota. [MASCOTA]
estado	Cadena (string)	15	SQL: NOT NULL (estado); SQL: DEFAULT 'activo'; App: activo, inactivo o fallecido.	Sí	Estado de la ficha de la mascota. [MASCOTA]
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
mascotas	Cadena (string)	—	App: validación de formulario en el servidor	Listado de mascotas con los datos de la ficha y su situación.
total_registros	Cadena (string)	—	App: validación de formulario en el servidor	Cantidad total de registros que cumplen el filtro.
pagina	Cadena (string)	—	App: validación de formulario en el servidor	Página actual del listado paginado.
REGLAS DE NEGOCIO
ID	Descripción
RN-01	Debe ingresarse al menos un criterio de búsqueda.
RN-02	El listado es paginado (máximo 20 por página).
RN-03	La ficha muestra las últimas 5 atenciones, con opción de ver todas.
RN-04	Una mascota fallecida se muestra con aviso y no permite crear citas.

DIAGRAMA DE FLUJO

CU_21 — Actualizar Datos de Mascota
INFORMACIÓN GENERAL
Código	CU_21
Nombre	Actualizar Datos de Mascota
Módulo	Gestión de Mascotas
Actores	Recepcionista
Tipo	Primario
CU relacionados	CU_20 (Consultar mascota), CU_22 (Desactivar mascota).
DESCRIPCIÓN
Permite al recepcionista modificar los datos de una mascota existente. Generalmente se usa para actualizar peso, agregar microchip o registrar el fallecimiento. Los cambios quedan registrados con fecha y usuario.

PRECONDICIONES
- La mascota existe.
- El recepcionista inició sesión.

POSTCONDICIONES
- Los datos quedan actualizados.
- El id_mascota y la asociación con la persona propietaria se mantienen.

FLUJO NORMAL
Paso	Actor	Acción
1	Recepcionista	El recepcionista localiza a la mascota (CU_20) y selecciona “Actualizar”.
2	Sistema	El sistema carga la ficha en modo edición.
3	Recepcionista	El recepcionista modifica uno o varios campos.
4	Sistema	El sistema valida los formatos modificados según CU_19.
5	Recepcionista	El recepcionista confirma los cambios.
6	Sistema	El sistema valida unicidad del microchip si fue modificado.
7	Sistema	El sistema actualiza el registro, registra fecha_modificacion y muestra “Datos actualizados”.
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
No aplica	—	—
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	El campo especie o sexo cambia en una mascota con atenciones registradas. (paso 3)	El sistema advierte “Este cambio puede afectar el historial clínico. ¿Desea continuar?” y pide confirmación explícita.
FE-02	El recepcionista cambia el estado a fallecido. (paso 5)	El sistema pide fecha de fallecimiento y motivo, los almacena y cancela citas futuras pendientes.
FE-03	Microchip duplicado. (paso 6)	El sistema muestra “Microchip ya registrado en otra mascota”.
FE-04	La mascota está inactiva. (paso 1)	El sistema advierte: “La mascota está inactiva. Las actualizaciones crearán un registro histórico, no reactivarán”.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
id_mascota	Entero (int)	—	SQL: NOT NULL (id_mascota); SQL: GENERATED BY DEFAULT AS IDENTITY (id_mascota)	Sí	Identificador único interno, autogenerado (PK). [MASCOTA]
id_persona_propietario	Entero (int)	—	SQL: FK REFERENCES PERSONA(id_persona)	No	Persona propietaria de la mascota. Puede quedar vacía para animales rescatados. [MASCOTA]
nombre	Cadena (string)	50	SQL: NOT NULL (nombre)	Sí	Nombre de la mascota. [MASCOTA]
especie	Cadena (string)	30	SQL: NOT NULL (especie); App: texto libre (perro, gato, ave, conejo, hámster, reptil, otro).	Sí	Especie de la mascota. [MASCOTA]
raza	Cadena (string)	50	App: sin restricción adicional	No	Raza de la mascota (relevante principalmente para perros y gatos). [MASCOTA]
sexo	Cadena (string)	15	SQL: NOT NULL (sexo); App: Macho, Hembra o No especificado.	Sí	Sexo de la mascota. [MASCOTA]
fecha_nacimiento	Fecha (date)	—	App: sin restricción adicional	No	Fecha de nacimiento. Si se proporciona, la edad se calcula automáticamente. [MASCOTA]
color	Cadena (string)	50	App: sin restricción adicional	No	Color o patrón principal del pelaje/plumaje. [MASCOTA]
microchip	Cadena (string)	30	SQL: UNIQUE (microchip)	No	Número de microchip. Único en el sistema si se ingresa. [MASCOTA]
situacion	Cadena (string)	40	SQL: NOT NULL (situacion); App: situación de la mascota (adopción, rescate, tránsito, hospitalización). Texto libre.	Sí	Situación de la mascota en el centro (adopción, rescate, tránsito, hospitalización). [MASCOTA]
observaciones	Cadena (string)	500	App: sin restricción adicional	No	Notas generales: alergias conocidas, comportamiento, dieta, etc. [MASCOTA]
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
id_mascota	Entero (int)	—	SQL: NOT NULL (id_mascota); SQL: GENERATED BY DEFAULT AS IDENTITY (id_mascota)	Identificador único autogenerado por la base de datos. [MASCOTA]
fecha_modificacion	Fecha y hora (datetime)	—	App: sin restricción adicional	Opcional en el modelo. [MASCOTA]
mensaje	Cadena (string)	—	App: validación de formulario en el servidor	Texto fijo que confirma la operación realizada.
REGLAS DE NEGOCIO
ID	Descripción
RN-01	Cambiar especie o sexo en una mascota con atenciones registradas requiere confirmación explícita.
RN-02	El microchip, si se modifica, debe seguir siendo único.
RN-03	Al marcar una mascota como fallecida se registran fecha y motivo, y se cancelan sus citas futuras pendientes.
RN-04	El id_mascota y la asociación con la persona propietaria se mantienen.

DIAGRAMA DE FLUJO

CU_22 — Desactivar Mascota
INFORMACIÓN GENERAL
Código	CU_22
Nombre	Desactivar Mascota
Módulo	Gestión de Mascotas
Actores	Recepcionista
Tipo	Primario
CU relacionados	CU_20 (Consultar mascota), CU_21 (Actualizar datos).
DESCRIPCIÓN
Permite dar de baja lógica a una mascota (estado = inactivo o fallecido) para preservar el historial clínico. Una mascota fallecida se distingue de una simplemente inactiva (mudanza, cambio de clínica, etc.).

PRECONDICIONES
- La mascota existe y está activa.
- No tiene citas activas pendientes.

POSTCONDICIONES
- La mascota queda inactiva o fallecida.
- Se conservan todas sus atenciones previas, accesibles desde CU_24.

FLUJO NORMAL
Paso	Actor	Acción
1	Recepcionista	El recepcionista localiza a la mascota (CU_20) y selecciona “Desactivar”.
2	Sistema	El sistema pregunta: tipo de baja (Inactivo / Fallecido) y motivo.
3	Recepcionista	El recepcionista completa los datos y confirma.
4	Sistema	El sistema verifica que no tenga citas activas en estado Programada o En espera.
5	Sistema	El sistema cambia el estado, registra el motivo y bloquea futuras citas para esta mascota.
6	Sistema	El sistema muestra “Mascota desactivada correctamente”.
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
No aplica	—	—
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	La mascota tiene citas activas. (paso 4)	El sistema muestra “La mascota tiene N cita(s) activa(s). Cancele o complete las citas antes de desactivar”.
FE-02	Falta el motivo cuando se marca como fallecido. (paso 3)	El sistema exige el motivo antes de continuar.
FE-03	La mascota ya está inactiva/fallecida. (paso 3)	El sistema muestra “La mascota ya se encuentra en estado [inactivo/fallecida]”.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
id_mascota	Entero (int)	—	SQL: NOT NULL (id_mascota); SQL: GENERATED BY DEFAULT AS IDENTITY (id_mascota)	Sí	Identificador único interno, autogenerado (PK). [MASCOTA]
estado	Cadena (string)	15	SQL: NOT NULL (estado); SQL: DEFAULT 'activo'; App: activo, inactivo o fallecido.	Sí	Estado de la ficha de la mascota. [MASCOTA]
fecha_fallecimiento	Fecha (date)	—	App: sin restricción adicional	No	Opcional en el modelo. [MASCOTA]
motivo_fallecimiento	Cadena (string)	500	App: sin restricción adicional	No	Opcional en el modelo. [MASCOTA]
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
id_mascota	Entero (int)	—	SQL: NOT NULL (id_mascota); SQL: GENERATED BY DEFAULT AS IDENTITY (id_mascota)	Identificador único autogenerado por la base de datos. [MASCOTA]
estado	Cadena (string)	15	SQL: NOT NULL (estado); SQL: DEFAULT 'activo'; App: activo, inactivo o fallecido.	Estado de la ficha de la mascota. [MASCOTA]
fecha_fallecimiento	Fecha (date)	—	App: sin restricción adicional	Opcional en el modelo. [MASCOTA]
mensaje	Cadena (string)	—	App: validación de formulario en el servidor	Texto fijo que confirma la operación realizada.
REGLAS DE NEGOCIO
ID	Descripción
RN-01	La baja es lógica: la mascota queda inactiva o fallecida y nunca se elimina el registro.
RN-02	No se puede dar de baja una mascota con citas en estado Programada o En espera.
RN-03	La fecha y el motivo de fallecimiento son obligatorios cuando se marca como fallecida.
RN-04	Se bloquean nuevas citas; las atenciones previas se conservan.

DIAGRAMA DE FLUJO

CU_23 — Consultar Mis Mascotas (Propietario)
INFORMACIÓN GENERAL
Código	CU_23
Nombre	Consultar Mis Mascotas (Propietario)
Módulo	Gestión de Mascotas
Actores	Propietario
Tipo	Secundario
CU relacionados	CU_19 (Registrar mascota, mediante recepcionista), CU_20 (Consultar mascota), CU_24 (Consultar historial).
DESCRIPCIÓN
Permite al propietario ver el listado de las mascotas que tiene registradas en la clínica, con sus datos básicos y un enlace al historial de cada una. Es un caso de solo lectura.

PRECONDICIONES
- El propietario tiene sesión activa y una persona registrada en PERSONA.

POSTCONDICIONES
- El propietario visualiza sus mascotas.
- No se realizan cambios.

FLUJO NORMAL
Paso	Actor	Acción
1	Propietario	El propietario accede a “Mis mascotas”.
2	Sistema	El sistema recupera el id_persona_propietario desde la sesión activa.
3	Sistema	El sistema muestra el listado de mascotas activas del propietario: nombre, especie, raza, edad, última atención.
4	Propietario	El propietario selecciona una mascota.
5	Sistema	El sistema muestra la ficha de la mascota y las opciones: ver historial (CU_24), solicitar nueva cita (CU_25).
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
No aplica	—	—
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	Sesión expirada. (paso 2)	El sistema redirige al inicio de sesión.
FE-02	El propietario no tiene mascotas registradas. (paso 3)	El sistema muestra “Aún no tienes mascotas registradas. Solicita a la clínica que registre a tu primera mascota”.
FE-03	El propietario detecta un dato incorrecto (por ejemplo, peso desactualizado). (paso 5)	El sistema muestra el mensaje “Si necesitas corregir algún dato de tu mascota, solicítalo al recepcionista. Por seguridad no es editable desde aquí”.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
id_persona	Entero (int)	—	SQL: NOT NULL (id_persona); SQL: GENERATED BY DEFAULT AS IDENTITY (id_persona)	Sí	Identificador único autogenerado por la base de datos. [PERSONA]
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
mascotas	Cadena (string)	—	App: validación de formulario en el servidor	Listado de mascotas con los datos de la ficha y su situación.
id_mascota	Entero (int)	—	SQL: NOT NULL (id_mascota); SQL: GENERATED BY DEFAULT AS IDENTITY (id_mascota)	Identificador único autogenerado por la base de datos. [MASCOTA]
nombre	Cadena (string)	50	SQL: NOT NULL (nombre)	Obligatorio en el modelo. [MASCOTA]
especie	Cadena (string)	30	SQL: NOT NULL (especie); App: texto libre (perro, gato, ave, conejo, hámster, reptil, otro).	Especie de la mascota. [MASCOTA]
situacion	Cadena (string)	40	SQL: NOT NULL (situacion); App: situación de la mascota (adopción, rescate, tránsito, hospitalización). Texto libre.	Situación de la mascota en el centro (adopción, rescate, tránsito, hospitalización). [MASCOTA]
estado	Cadena (string)	15	SQL: NOT NULL (estado); SQL: DEFAULT 'activo'; App: activo, inactivo o fallecido.	Estado de la ficha de la mascota. [MASCOTA]
REGLAS DE NEGOCIO
ID	Descripción
RN-01	El propietario solo ve las mascotas activas que le pertenecen (modo lectura).
RN-02	Cualquier corrección de datos debe solicitarse al recepcionista.

DIAGRAMA DE FLUJO

CU_24 — Consultar Historial de Atenciones de una Mascota
INFORMACIÓN GENERAL
Código	CU_24
Nombre	Consultar Historial de Atenciones de una Mascota
Módulo	Gestión de Mascotas
Actores	Recepcionista, Profesional, Propietario
Tipo	Secundario
CU relacionados	CU_20 (Consultar mascota), CU_23 (Consultar mis mascotas), CU_39 (Consultar detalle de atención) y casos del Proceso 6.
DESCRIPCIÓN
Permite consultar todas las atenciones (del Proceso 6) registradas para una mascota específica, ordenadas por fecha descendente. Es el historial clínico de la mascota.

PRECONDICIONES
- La mascota existe.
- El actor tiene permiso de lectura sobre ella.

POSTCONDICIONES
- Se visualiza el historial clínico.
- No se modifican datos.

FLUJO NORMAL
Paso	Actor	Acción
1	Actor	El actor abre la ficha de una mascota y selecciona “Ver historial”.
2	Sistema	El sistema valida que el actor tenga permiso: recepcionista y profesional siempre; propietario solo si la mascota le pertenece.
3	Sistema	El sistema lista todas las atenciones de la mascota, ordenadas por fecha descendente, mostrando: fecha, hora, profesional, motivo resumido, diagnóstico.
4	Actor	El actor selecciona una atención específica.
5	Sistema	El sistema muestra el detalle completo de esa atención (síntomas, observaciones, diagnóstico, tratamiento, recomendaciones, profesional responsable).
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
No aplica	—	—
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	El propietario intenta ver una mascota que no le pertenece. (paso 2)	El sistema deniega el acceso: “No tiene permisos para ver el historial de esta mascota”.
FE-02	La mascota no tiene atenciones registradas. (paso 3)	El sistema muestra “Esta mascota aún no tiene atenciones registradas”.
FE-03	Sesión del propietario expirada. (paso 2)	Se redirige al inicio de sesión.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
id_mascota	Entero (int)	—	SQL: NOT NULL (id_mascota); SQL: GENERATED BY DEFAULT AS IDENTITY (id_mascota)	Sí	Identificador único interno, autogenerado (PK). [MASCOTA]
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
atenciones	Cadena (string)	—	App: validación de formulario en el servidor	Listado de atenciones con fecha, profesional, peso y estado.
id_atencion	Entero (int)	—	SQL: NOT NULL (id_atencion); SQL: GENERATED BY DEFAULT AS IDENTITY (id_atencion)	Identificador único autogenerado por la base de datos. [ATENCION]
fecha	Fecha (date)	—	SQL: NOT NULL (fecha)	Obligatorio en el modelo. [ATENCION]
hora_inicio	Hora (time)	—	SQL: NOT NULL (hora_inicio)	Obligatorio en el modelo. [ATENCION]
hora_fin	Hora (time)	—	App: sin restricción adicional	Opcional en el modelo. [ATENCION]
peso_kg	Decimal	—	SQL: NOT NULL (peso_kg); App: entre 0.01 y 999.99 kg, con máximo dos decimales.	Peso medido en la atención, en kilogramos. [ATENCION]
estado	Cadena (string)	20	SQL: NOT NULL (estado); App: en_curso o finalizada.	Estado de la atención. [ATENCION]
observaciones	Texto (text)	—	App: sin restricción adicional	Opcional en el modelo. [ATENCION]
mascota	Cadena (string)	—	App: validación de formulario en el servidor	Valor de formulario. No es una columna del modelo relacional.
REGLAS DE NEGOCIO
ID	Descripción
RN-01	Las atenciones se listan por fecha descendente.
RN-02	El recepcionista y el profesional siempre tienen acceso; el propietario solo a sus propias mascotas.
RN-03	La consulta no modifica datos.

DIAGRAMA DE FLUJO

## Proceso 5 — Gestión de Citas

CU_25 — Solicitar Cita
INFORMACIÓN GENERAL
Código	CU_25
Nombre	Solicitar Cita
Módulo	Gestión de Citas
Actores	Propietario; Recepcionista (cuando registra la solicitud en nombre del propietario)
Tipo	Primario
CU relacionados	CU_26 (Consultar mis solicitudes), CU_27 (Gestionar solicitud), CU_28 (Modificar cita), CU_29 (Cancelar cita).
DESCRIPCIÓN
Permite registrar una solicitud de cita para una mascota, indicando profesional de preferencia, fecha, hora, motivo y tipo. La solicitud queda Pendiente de aprobación hasta que el recepcionista la acepte o la rechace.

PRECONDICIONES
- El propietario y la mascota existen y están activos. La mascota pertenece al propietario.
- La fecha y hora solicitadas son válidas; el profesional seleccionado debe estar activo. La disponibilidad se vuelve a validar al aprobar la solicitud.

POSTCONDICIONES
- Existe una solicitud registrada con estado Pendiente de aprobación.
- El propietario puede consultar el estado de su solicitud; aún no aparece como cita confirmada en la agenda.

FLUJO NORMAL
Paso	Actor	Acción
1	Actor	El propietario ingresa a “Solicitar cita” o el recepcionista inicia el registro en su nombre.
2	Sistema	El sistema valida al propietario y muestra sus mascotas activas.
3	Actor	El actor selecciona la mascota.
4	Sistema	El sistema verifica que la mascota esté activa y pertenezca al propietario.
5	Actor	El actor indica profesional de preferencia, fecha, hora, motivo y tipo de cita.
6	Sistema	El sistema valida los campos obligatorios, la fecha y la disponibilidad inicial del horario solicitado.
7	Actor	El actor confirma el envío de la solicitud.
8	Sistema	El sistema registra la solicitud con estado Pendiente de aprobación y guarda el usuario que la registró.
9	Sistema	El sistema confirma que la solicitud quedó pendiente de aprobación y permite consultar su estado mediante CU_26.
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
No aplica	—	—
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	El propietario o la mascota están inactivos.	El sistema bloquea la solicitud e informa qué registro debe revisarse.
FE-02	La fecha solicitada es pasada o no es válida.	El sistema solicita elegir una fecha y hora válidas.
FE-03	El profesional seleccionado está inactivo.	El sistema no permite enviar la solicitud con ese profesional.
FE-04	El horario ya está ocupado.	El sistema informa el conflicto y solicita elegir otra hora.
FE-05	Falta el motivo de consulta o el tipo de cita.	El sistema marca los campos obligatorios y no guarda la solicitud.
FE-06	El propietario intenta enviar una solicitud para una mascota que no le pertenece.	El sistema deniega la operación.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
id_mascota	Entero (int)	—	SQL: NOT NULL (id_mascota); SQL: GENERATED BY DEFAULT AS IDENTITY (id_mascota)	Sí	Debe estar activa y pertenecer al propietario. [MASCOTA]
id_persona_solicitante	Entero (int)	—	SQL: NOT NULL (id_persona_solicitante); SQL: FK REFERENCES PERSONA(id_persona)	Sí	Debe estar activo. [CITA]
id_persona_acompanante	Entero (int)	—	SQL: FK REFERENCES PERSONA(id_persona)	No	Opcional en el modelo. [CITA]
id_profesional	Entero (int)	—	SQL: NOT NULL (id_profesional); SQL: GENERATED BY DEFAULT AS IDENTITY (id_profesional)	Sí	Debe estar activo. [PROFESIONAL]
fecha_programada	Fecha (date)	—	SQL: NOT NULL (fecha_programada)	Sí	Día de la cita. Para citas nuevas, no puede ser pasada. [CITA]
hora_programada	Hora (time)	—	SQL: NOT NULL (hora_programada)	Sí	Hora de inicio. Bloques de 30 minutos por defecto. [CITA]
duracion_min	Entero (int)	—	SQL: NOT NULL (duracion_min); SQL: DEFAULT '30'; App: entre 5 y 240 minutos.	Sí	Duración reservada en minutos. [CITA]
tipo_cita	Cadena (string)	50	SQL: NOT NULL (tipo_cita); App: Consulta general, Vacunación, Cirugía, Control, Emergencia u Otro.	Sí	Tipo de atención programada. [CITA]
motivo_consulta	Cadena (string)	1000	SQL: NOT NULL (motivo_consulta)	Sí	Razón principal de la visita. [CITA]
observaciones_cita	Cadena (string)	1000	App: sin restricción adicional	No	Opcional en el modelo. [CITA]
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
id_cita	Entero (int)	—	SQL: NOT NULL (id_cita); SQL: UNIQUE (id_cita); SQL: GENERATED BY DEFAULT AS IDENTITY (id_cita)	Identificador único autogenerado por la base de datos. [CITA]
estado	Cadena (string)	30	SQL: NOT NULL (estado); App: Pendiente de aprobación, Programada, En espera, En atención, Atendida, Cancelada, No asistió o Rechazada.	Estado de la cita. [CITA]
fecha_programada	Fecha (date)	—	SQL: NOT NULL (fecha_programada)	Obligatorio en el modelo. [CITA]
hora_programada	Hora (time)	—	SQL: NOT NULL (hora_programada)	Obligatorio en el modelo. [CITA]
fecha_creacion	Fecha y hora (datetime)	—	SQL: NOT NULL (fecha_creacion)	Obligatorio en el modelo. [CITA]
mensaje	Cadena (string)	—	App: validación de formulario en el servidor	Texto fijo que confirma la operación realizada.
REGLAS DE NEGOCIO
ID	Descripción
RN-01	El propietario, la mascota y el profesional deben estar activos; la mascota debe pertenecer al propietario.
RN-02	La fecha solicitada no puede ser pasada.
RN-03	Un profesional no puede tener dos citas confirmadas que se solapen en el mismo horario.
RN-04	El motivo de consulta y el tipo de cita son obligatorios.
RN-05	Toda solicitud nueva se guarda en estado Pendiente de aprobación; solo pasa a Programada cuando el recepcionista la aprueba.

DIAGRAMA DE FLUJO

CU_26 — Consultar Mis Solicitudes de Cita
INFORMACIÓN GENERAL
Código	CU_26
Nombre	Consultar Mis Solicitudes de Cita
Módulo	Gestión de Citas
Actores	Propietario
Tipo	Secundario
CU relacionados	CU_25 (Solicitar cita), CU_27 (Gestionar solicitud).
DESCRIPCIÓN
Permite al propietario consultar las solicitudes de cita que ha registrado para sus mascotas y revisar su estado actual, incluyendo solicitudes pendientes, aprobadas o rechazadas.

PRECONDICIONES
- El propietario inició sesión.

POSTCONDICIONES
- Se muestra el listado de solicitudes asociadas al propietario autenticado.
- La consulta no modifica datos.

FLUJO NORMAL
Paso	Actor	Acción
1	Propietario	El propietario ingresa a “Mis solicitudes de cita”.
2	Sistema	El sistema obtiene el propietario asociado a la sesión y lista sus solicitudes, ordenadas por fecha de creación descendente.
3	Propietario	El propietario selecciona una solicitud para consultar su detalle.
4	Sistema	El sistema muestra la mascota, fecha, hora, profesional solicitado, motivo y estado de la solicitud.
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
No aplica	—	—
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	El propietario no tiene solicitudes registradas.	El sistema muestra un mensaje indicando que aún no tiene solicitudes.
FE-02	La solicitud no pertenece al propietario autenticado.	El sistema deniega el acceso a la información.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
id_persona_solicitante	Entero (int)	—	SQL: NOT NULL (id_persona_solicitante); SQL: FK REFERENCES PERSONA(id_persona)	Sí	Obligatorio en el modelo. [CITA]
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
citas	Cadena (string)	—	App: validación de formulario en el servidor	Listado de citas con fecha, hora, mascota, profesional y estado.
id_cita	Entero (int)	—	SQL: NOT NULL (id_cita); SQL: UNIQUE (id_cita); SQL: GENERATED BY DEFAULT AS IDENTITY (id_cita)	Identificador único autogenerado por la base de datos. [CITA]
fecha_programada	Fecha (date)	—	SQL: NOT NULL (fecha_programada)	Obligatorio en el modelo. [CITA]
hora_programada	Hora (time)	—	SQL: NOT NULL (hora_programada)	Obligatorio en el modelo. [CITA]
estado	Cadena (string)	30	SQL: NOT NULL (estado); App: Pendiente de aprobación, Programada, En espera, En atención, Atendida, Cancelada, No asistió o Rechazada.	Estado de la cita. [CITA]
motivo_consulta	Cadena (string)	1000	SQL: NOT NULL (motivo_consulta)	Obligatorio en el modelo. [CITA]
mascota	Cadena (string)	—	App: validación de formulario en el servidor	Valor de formulario. No es una columna del modelo relacional.
REGLAS DE NEGOCIO
ID	Descripción
RN-01	El propietario solo puede consultar las solicitudes asociadas a su propia cuenta.
RN-02	La lista se ordena de la más reciente a la más antigua.
RN-03	La consulta no modifica datos.

DIAGRAMA DE FLUJO

CU_27 — Gestionar Solicitud de Cita
INFORMACIÓN GENERAL
Código	CU_27
Nombre	Gestionar Solicitud de Cita
Módulo	Gestión de Citas
Actores	Recepcionista
Tipo	Primario
CU relacionados	CU_25 (Solicitar cita), CU_26 (Consultar mis solicitudes), CU_28 (Modificar cita), CU_29 (Cancelar cita).
DESCRIPCIÓN
Permite al recepcionista revisar una solicitud pendiente y decidir si la aprueba o la rechaza. Si la aprueba, el sistema valida nuevamente la disponibilidad y cambia la solicitud a Programada; si la rechaza, registra el motivo y cambia su estado a Rechazada.

PRECONDICIONES
- Existe una solicitud en estado Pendiente de aprobación. El recepcionista inició sesión.

POSTCONDICIONES
- Si se aprueba, la solicitud queda en estado Programada y aparece en la agenda. Si se rechaza, queda en estado Rechazada y se conserva el motivo.
- El propietario puede consultar el resultado de la solicitud.

FLUJO NORMAL
Paso	Actor	Acción
1	Recepcionista	El recepcionista abre el listado de solicitudes pendientes.
2	Sistema	El sistema muestra las solicitudes con datos del propietario, mascota, fecha, hora, profesional y motivo.
3	Recepcionista	El recepcionista selecciona una solicitud y revisa la información.
4	Recepcionista	El recepcionista selecciona “Aprobar” o “Rechazar”; si rechaza, registra el motivo.
5	Sistema	Si aprueba, el sistema valida nuevamente que el profesional esté activo y que el horario continúe disponible.
6	Sistema	El sistema actualiza el estado a Programada o Rechazada, registra la fecha de modificación e informa el resultado.
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
FA-01	El recepcionista decide revisar la solicitud más tarde.	La solicitud permanece Pendiente de aprobación y no se modifica.
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	La solicitud ya no está Pendiente de aprobación.	El sistema impide procesarla nuevamente y muestra su estado actual.
FE-02	El horario dejó de estar disponible o el profesional está inactivo.	El sistema no permite aprobarla; el recepcionista puede rechazarla o contactar al propietario para acordar otra fecha.
FE-03	Se rechaza la solicitud sin indicar motivo.	El sistema solicita registrar el motivo antes de confirmar el rechazo.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
id_cita	Entero (int)	—	SQL: NOT NULL (id_cita); SQL: UNIQUE (id_cita); SQL: GENERATED BY DEFAULT AS IDENTITY (id_cita)	Sí	Identificador de la solicitud. [CITA]
id_profesional	Entero (int)	—	SQL: NOT NULL (id_profesional); SQL: GENERATED BY DEFAULT AS IDENTITY (id_profesional)	Sí	Identificador único autogenerado por la base de datos. [PROFESIONAL]
fecha_programada	Fecha (date)	—	SQL: NOT NULL (fecha_programada)	Sí	Fecha solicitada. [CITA]
hora_programada	Hora (time)	—	SQL: NOT NULL (hora_programada)	Sí	Hora solicitada. [CITA]
duracion_min	Entero (int)	—	SQL: NOT NULL (duracion_min); SQL: DEFAULT '30'; App: entre 5 y 240 minutos.	Sí	Duración reservada en minutos. [CITA]
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
id_cita	Entero (int)	—	SQL: NOT NULL (id_cita); SQL: UNIQUE (id_cita); SQL: GENERATED BY DEFAULT AS IDENTITY (id_cita)	Identificador único autogenerado por la base de datos. [CITA]
estado	Cadena (string)	30	SQL: NOT NULL (estado); App: Pendiente de aprobación, Programada, En espera, En atención, Atendida, Cancelada, No asistió o Rechazada.	Estado de la cita. [CITA]
id_profesional	Entero (int)	—	SQL: NOT NULL (id_profesional); SQL: GENERATED BY DEFAULT AS IDENTITY (id_profesional)	Identificador único autogenerado por la base de datos. [PROFESIONAL]
fecha_programada	Fecha (date)	—	SQL: NOT NULL (fecha_programada)	Obligatorio en el modelo. [CITA]
hora_programada	Hora (time)	—	SQL: NOT NULL (hora_programada)	Obligatorio en el modelo. [CITA]
mensaje	Cadena (string)	—	App: validación de formulario en el servidor	Texto fijo que confirma la operación realizada.
REGLAS DE NEGOCIO
ID	Descripción
RN-01	Solo se pueden gestionar solicitudes en estado Pendiente de aprobación.
RN-02	La aprobación requiere profesional activo y horario disponible.
RN-03	Al aprobar, el estado cambia a Programada; al rechazar, cambia a Rechazada.
RN-04	El motivo de rechazo es obligatorio y se conserva en el registro de la solicitud.

DIAGRAMA DE FLUJO

CU_28 — Modificar Cita
INFORMACIÓN GENERAL
Código	CU_28
Nombre	Modificar Cita
Módulo	Gestión de Citas
Actores	Recepcionista
Tipo	Primario
CU relacionados	CU_25 (Solicitar cita), CU_27 (Gestionar solicitud), CU_29 (Cancelar cita).
DESCRIPCIÓN
Permite al recepcionista cambiar la fecha, hora, profesional o motivo de una cita programada. Solo citas en estado Programada son modificables.

PRECONDICIONES
- La cita existe y está en estado Programada.

POSTCONDICIONES
- La cita queda actualizada.
- El id_cita y la mascota se mantienen; el historial queda intacto.

FLUJO NORMAL
Paso	Actor	Acción
1	Recepcionista	El recepcionista localiza la cita (por mascota, fecha o profesional) y selecciona “Modificar”.
2	Sistema	El sistema valida que la cita esté en estado Programada y muestra sus datos en modo edición.
3	Recepcionista	El recepcionista modifica los campos deseados.
4	Sistema	El sistema valida: profesional activo, fecha válida, sin choque de horario, motivo no vacío.
5	Recepcionista	El recepcionista confirma.
6	Sistema	El sistema aplica los cambios, registra fecha_modificacion y muestra “Cita modificada correctamente”.
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
FA-01	El recepcionista cancela la edición. (paso 5)	Se descartan los cambios.
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	La cita está en En espera, En atención o Atendida. (paso 2)	El sistema deniega: “La cita ya no puede modificarse en su estado actual”.
FE-02	El nuevo horario choca con otra cita del profesional. (paso 4)	El sistema bloquea esa hora.
FE-03	El nuevo profesional está inactivo. (paso 4)	El sistema muestra “El profesional seleccionado no está activo”.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
id_cita	Entero (int)	—	SQL: NOT NULL (id_cita); SQL: UNIQUE (id_cita); SQL: GENERATED BY DEFAULT AS IDENTITY (id_cita)	Sí	PK autogenerado. [CITA]
id_profesional	Entero (int)	—	SQL: NOT NULL (id_profesional); SQL: GENERATED BY DEFAULT AS IDENTITY (id_profesional)	Sí	Debe estar activo. [PROFESIONAL]
fecha_programada	Fecha (date)	—	SQL: NOT NULL (fecha_programada)	Sí	Día de la cita. Para citas nuevas, no puede ser pasada. [CITA]
hora_programada	Hora (time)	—	SQL: NOT NULL (hora_programada)	Sí	Hora de inicio. Bloques de 30 minutos por defecto. [CITA]
duracion_min	Entero (int)	—	SQL: NOT NULL (duracion_min); SQL: DEFAULT '30'; App: entre 5 y 240 minutos.	Sí	Duración reservada en minutos. [CITA]
motivo_consulta	Cadena (string)	1000	SQL: NOT NULL (motivo_consulta)	Sí	Razón principal de la visita. [CITA]
observaciones_cita	Cadena (string)	1000	App: sin restricción adicional	No	Opcional en el modelo. [CITA]
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
id_cita	Entero (int)	—	SQL: NOT NULL (id_cita); SQL: UNIQUE (id_cita); SQL: GENERATED BY DEFAULT AS IDENTITY (id_cita)	Identificador único autogenerado por la base de datos. [CITA]
estado	Cadena (string)	30	SQL: NOT NULL (estado); App: Pendiente de aprobación, Programada, En espera, En atención, Atendida, Cancelada, No asistió o Rechazada.	Estado de la cita. [CITA]
fecha_modificacion	Fecha y hora (datetime)	—	App: sin restricción adicional	Opcional en el modelo. [CITA]
mensaje	Cadena (string)	—	App: validación de formulario en el servidor	Texto fijo que confirma la operación realizada.
REGLAS DE NEGOCIO
ID	Descripción
RN-01	Solo las citas en estado Programada pueden modificarse.
RN-02	El nuevo horario no puede chocar con otra cita del profesional, que debe estar activo.
RN-03	El motivo de consulta no puede quedar vacío.
RN-04	Cada cambio registra la fecha_modificacion.

DIAGRAMA DE FLUJO

CU_29 — Cancelar Cita
INFORMACIÓN GENERAL
Código	CU_29
Nombre	Cancelar Cita
Módulo	Gestión de Citas
Actores	Recepcionista, Propietario (solo sus citas)
Tipo	Primario
CU relacionados	CU_25 (Solicitar cita), CU_27 (Gestionar solicitud), CU_28 (Modificar cita).
DESCRIPCIÓN
Cambia el estado de una cita a Cancelada, registrando un motivo obligatorio. Aplica a citas en estado Programada o En espera.

PRECONDICIONES
- La cita existe y está en estado Programada o En espera.

POSTCONDICIONES
- La cita queda Cancelada y no aparece en la agenda activa.
- Su información se conserva para reportes.

FLUJO NORMAL
Paso	Actor	Acción
1	Actor	El actor localiza la cita y selecciona “Cancelar”.
2	Sistema	El sistema valida permisos: propietario solo puede cancelar citas propias.
3	Actor	El actor selecciona el motivo de cancelación de una lista + campo libre y confirma.
4	Sistema	El sistema registra estado = Cancelada, motivo_cancelacion, fecha_modificacion.
5	Sistema	El sistema libera el horario del profesional y muestra “Cita cancelada”.
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
No aplica	—	—
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	El propietario intenta cancelar una cita que no le pertenece. (paso 2)	El sistema lo bloquea.
FE-02	La cita está En atención, Atendida, Cancelada o No asistió. (paso 2)	El sistema rechaza la cancelación.
FE-03	Falta el motivo. (paso 3)	El sistema exige completar el motivo.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
id_cita	Entero (int)	—	SQL: NOT NULL (id_cita); SQL: UNIQUE (id_cita); SQL: GENERATED BY DEFAULT AS IDENTITY (id_cita)	Sí	PK autogenerado. [CITA]
motivo_cancelacion	Cadena (string)	500	App: sin restricción adicional	No	Obligatorio solo si estado = Cancelada. [CITA]
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
id_cita	Entero (int)	—	SQL: NOT NULL (id_cita); SQL: UNIQUE (id_cita); SQL: GENERATED BY DEFAULT AS IDENTITY (id_cita)	Identificador único autogenerado por la base de datos. [CITA]
estado	Cadena (string)	30	SQL: NOT NULL (estado); App: Pendiente de aprobación, Programada, En espera, En atención, Atendida, Cancelada, No asistió o Rechazada.	Estado de la cita. [CITA]
motivo_cancelacion	Cadena (string)	500	App: sin restricción adicional	Opcional en el modelo. [CITA]
fecha_modificacion	Fecha y hora (datetime)	—	App: sin restricción adicional	Opcional en el modelo. [CITA]
mensaje	Cadena (string)	—	App: validación de formulario en el servidor	Texto fijo que confirma la operación realizada.
REGLAS DE NEGOCIO
ID	Descripción
RN-01	Solo pueden cancelarse citas en estado Programada o En espera.
RN-02	El motivo de cancelación es obligatorio.
RN-03	El propietario solo puede cancelar sus propias citas.
RN-04	La cita cancelada libera el horario y se conserva para reportes.

DIAGRAMA DE FLUJO

CU_30 — Registrar Hora de Llegada del Paciente
INFORMACIÓN GENERAL
Código	CU_30
Nombre	Registrar Hora de Llegada del Paciente
Módulo	Gestión de Citas
Actores	Recepcionista
Tipo	Primario
CU relacionados	CU_25 (Solicitar cita), CU_31 (Registrar inasistencia), CU_32 (Registrar cita sin programación previa), CU_33 (Consultar agenda), CU_34 (Iniciar atención).
DESCRIPCIÓN
Cuando el paciente arriba a la clínica, el recepcionista registra la hora de llegada y cambia el estado de la cita a En espera.

PRECONDICIONES
- La cita existe, es del día actual y está Programada.

POSTCONDICIONES
- La cita pasa a estado En espera y aparece en la lista de pacientes pendientes para el profesional.

FLUJO NORMAL
Paso	Actor	Acción
1	Recepcionista	El recepcionista busca la cita del día (por propietario o mascota).
2	Sistema	El sistema muestra las citas programadas/en espera para esa fecha.
3	Recepcionista	El recepcionista selecciona la cita y pulsa “Registrar llegada”.
4	Sistema	El sistema toma la hora actual del sistema como hora_llegada y cambia estado a En espera.
5	Sistema	El sistema muestra “Llegada registrada. El paciente está en espera del profesional”.
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
No aplica	—	—
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	La cita no está en estado Programada. (paso 2)	El sistema no permite registrar llegada (ya está atendida, cancelada, etc.).
FE-02	La cita es de un día futuro. (paso 3)	El sistema rechaza y muestra “La cita está programada para una fecha futura”.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
id_cita	Entero (int)	—	SQL: NOT NULL (id_cita); SQL: UNIQUE (id_cita); SQL: GENERATED BY DEFAULT AS IDENTITY (id_cita)	Sí	PK autogenerado. [CITA]
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
id_cita	Entero (int)	—	SQL: NOT NULL (id_cita); SQL: UNIQUE (id_cita); SQL: GENERATED BY DEFAULT AS IDENTITY (id_cita)	Identificador único autogenerado por la base de datos. [CITA]
estado	Cadena (string)	30	SQL: NOT NULL (estado); App: Pendiente de aprobación, Programada, En espera, En atención, Atendida, Cancelada, No asistió o Rechazada.	Estado de la cita. [CITA]
hora_llegada	Fecha y hora (datetime)	—	App: sin restricción adicional	Opcional en el modelo. [CITA]
fecha_modificacion	Fecha y hora (datetime)	—	App: sin restricción adicional	Opcional en el modelo. [CITA]
mensaje	Cadena (string)	—	App: validación de formulario en el servidor	Texto fijo que confirma la operación realizada.
REGLAS DE NEGOCIO
ID	Descripción
RN-01	Solo puede registrarse la llegada de citas Programadas del día actual.
RN-02	La hora de llegada se toma de la hora del sistema.
RN-03	La cita pasa a estado En espera.

DIAGRAMA DE FLUJO

CU_31 — Registrar Inasistencia
INFORMACIÓN GENERAL
Código	CU_31
Nombre	Registrar Inasistencia
Módulo	Gestión de Citas
Actores	Recepcionista
Tipo	Primario
CU relacionados	CU_25 (Solicitar cita), CU_30 (Registrar llegada), CU_33 (Consultar agenda).
DESCRIPCIÓN
Permite registrar que una mascota no asistió a una cita programada. No permite cambiar libremente cualquier estado: los estados En espera y En atención se asignan mediante los flujos de llegada e inicio de atención, y Atendida se establece automáticamente al finalizar la atención.

PRECONDICIONES
- La cita existe y se encuentra en estado Programada; la fecha y hora de la cita ya pasaron.

POSTCONDICIONES
- La cita queda en estado No asistió y se conserva en el historial de citas.

FLUJO NORMAL
Paso	Actor	Acción
1	Recepcionista	El recepcionista localiza la cita cuya fecha y hora ya pasaron.
2	Sistema	El sistema valida que la cita esté en estado Programada y que corresponda a una fecha/hora anterior.
3	Recepcionista	El recepcionista selecciona “Registrar inasistencia”.
4	Sistema	El sistema cambia el estado a No asistió y registra la fecha de modificación.
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
No aplica	—	—
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	La cita está en otro estado o aún no ha pasado su horario.	El sistema impide registrar la inasistencia.
FE-02	La cita ya tiene una atención iniciada o finalizada.	El sistema no permite marcarla como No asistió.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
id_cita	Entero (int)	—	SQL: NOT NULL (id_cita); SQL: UNIQUE (id_cita); SQL: GENERATED BY DEFAULT AS IDENTITY (id_cita)	Sí	Identificador de la cita. [CITA]
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
id_cita	Entero (int)	—	SQL: NOT NULL (id_cita); SQL: UNIQUE (id_cita); SQL: GENERATED BY DEFAULT AS IDENTITY (id_cita)	Identificador único autogenerado por la base de datos. [CITA]
estado	Cadena (string)	30	SQL: NOT NULL (estado); App: Pendiente de aprobación, Programada, En espera, En atención, Atendida, Cancelada, No asistió o Rechazada.	Estado de la cita. [CITA]
fecha_modificacion	Fecha y hora (datetime)	—	App: sin restricción adicional	Opcional en el modelo. [CITA]
mensaje	Cadena (string)	—	App: validación de formulario en el servidor	Texto fijo que confirma la operación realizada.
REGLAS DE NEGOCIO
ID	Descripción
RN-01	Este caso de uso solo permite cambiar Programada a No asistió cuando el horario ya pasó.
RN-02	En espera se establece al registrar la llegada; En atención al iniciar la atención.
RN-03	Atendida se establece automáticamente al finalizar la atención veterinaria.

DIAGRAMA DE FLUJO

CU_32 — Registrar Cita sin Programación Previa (Walk-in)
INFORMACIÓN GENERAL
Código	CU_32
Nombre	Registrar Cita sin Programación Previa (Walk-in)
Módulo	Gestión de Citas
Actores	Recepcionista
Tipo	Primario
CU relacionados	CU_25 (Solicitar cita programada), CU_30 (Registrar llegada), CU_34 (Iniciar atención).
DESCRIPCIÓN
Registra la cita de un paciente que arriba a la clínica sin haber sido programado. La cita se crea directamente en estado En espera con hora_llegada = ahora, marcando es_sin_programacion_previa = true.

PRECONDICIONES
- El propietario y la mascota están activos.

POSTCONDICIONES
- La cita queda registrada, en estado En espera, lista para que el profesional la tome.

FLUJO NORMAL
Paso	Actor	Acción
1	Recepcionista	El recepcionista accede a “Cita sin programación previa”.
2	Sistema	El sistema muestra el formulario, marcando la fecha como hoy y hora como ahora (no editable).
3	Recepcionista	El recepcionista busca/selecciona al propietario y la mascota.
4	Sistema	El sistema valida que ambos estén activos.
5	Recepcionista	El recepcionista asigna un profesional disponible en el momento (o “Por asignar”).
6	Sistema	El sistema muestra solo profesionales activos que actualmente no tengan cita en atención.
7	Recepcionista	El recepcionista completa motivo, tipo y observaciones.
8	Sistema	El sistema crea la cita en estado En espera con es_sin_programacion_previa = true y hora_llegada = actual.
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
No aplica	—	—
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	El propietario no está registrado. (paso 3)	El sistema ofrece ir a CU_14 para registrar primero al propietario.
FE-02	La mascota está inactiva o fallecida. (paso 4)	Bloquea la creación.
FE-03	No hay profesionales activos o todos están ocupados. (paso 6)	El sistema permite dejar al profesional “Por asignar” para reasignar luego.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
id_mascota	Entero (int)	—	SQL: NOT NULL (id_mascota); SQL: GENERATED BY DEFAULT AS IDENTITY (id_mascota)	Sí	Debe estar activa y pertenecer al propietario. [MASCOTA]
id_persona_solicitante	Entero (int)	—	SQL: NOT NULL (id_persona_solicitante); SQL: FK REFERENCES PERSONA(id_persona)	Sí	Debe estar activo. [CITA]
id_profesional	Entero (int)	—	SQL: NOT NULL (id_profesional); SQL: GENERATED BY DEFAULT AS IDENTITY (id_profesional)	Sí	Debe estar activo. [PROFESIONAL]
fecha_programada	Fecha (date)	—	SQL: NOT NULL (fecha_programada)	Sí	Obligatorio en el modelo. [CITA]
hora_programada	Hora (time)	—	SQL: NOT NULL (hora_programada)	Sí	Obligatorio en el modelo. [CITA]
duracion_min	Entero (int)	—	SQL: NOT NULL (duracion_min); SQL: DEFAULT '30'; App: entre 5 y 240 minutos.	Sí	Duración reservada en minutos. [CITA]
tipo_cita	Cadena (string)	50	SQL: NOT NULL (tipo_cita); App: Consulta general, Vacunación, Cirugía, Control, Emergencia u Otro.	Sí	Tipo de atención programada. [CITA]
motivo_consulta	Cadena (string)	1000	SQL: NOT NULL (motivo_consulta)	Sí	Razón principal de la visita. [CITA]
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
id_cita	Entero (int)	—	SQL: NOT NULL (id_cita); SQL: UNIQUE (id_cita); SQL: GENERATED BY DEFAULT AS IDENTITY (id_cita)	Identificador único autogenerado por la base de datos. [CITA]
estado	Cadena (string)	30	SQL: NOT NULL (estado); App: Pendiente de aprobación, Programada, En espera, En atención, Atendida, Cancelada, No asistió o Rechazada.	Estado de la cita. [CITA]
hora_llegada	Fecha y hora (datetime)	—	App: sin restricción adicional	Opcional en el modelo. [CITA]
es_sin_programacion_previa	Booleano (bool)	—	SQL: NOT NULL (es_sin_programacion_previa); SQL: DEFAULT 'FALSE'	Obligatorio en el modelo. [CITA]
fecha_creacion	Fecha y hora (datetime)	—	SQL: NOT NULL (fecha_creacion)	Obligatorio en el modelo. [CITA]
mensaje	Cadena (string)	—	App: validación de formulario en el servidor	Texto fijo que confirma la operación realizada.
REGLAS DE NEGOCIO
ID	Descripción
RN-01	El propietario y la mascota deben estar activos.
RN-02	La cita se crea en estado En espera, con hora_llegada actual y es_sin_programacion_previa = true.
RN-03	La fecha y la hora no son editables.
RN-04	El profesional debe estar activo y sin cita en atención, o quedar “Por asignar”.

DIAGRAMA DE FLUJO

CU_33 — Consultar Agenda
INFORMACIÓN GENERAL
Código	CU_33
Nombre	Consultar Agenda
Módulo	Gestión de Citas
Actores	Recepcionista, Profesional, Propietario
Tipo	Secundario
CU relacionados	CU_25–CU_32 (Gestión de Citas), CU_34 (Iniciar atención).
DESCRIPCIÓN
Permite ver el listado de citas filtrado por fecha y/o profesional. Cada actor lo usa con un alcance diferente: el recepcionista ve todo, el profesional ve solo sus citas, el propietario ve solo las suyas.

PRECONDICIONES
- El actor tiene sesión activa.

POSTCONDICIONES
- Se visualiza la agenda.
- No se modifican datos.

FLUJO NORMAL
Paso	Actor	Acción
1	Actor	El actor accede a “Agenda” e ingresa una fecha (por defecto: hoy).
2	Sistema	El sistema aplica el filtro según el rol: recepcionista (todas), profesional (las suyas), propietario (las suyas).
3	Actor	Opcionalmente, el actor refina por estado, profesional o mascota.
4	Sistema	El sistema muestra el listado paginado: hora, mascota, propietario, motivo resumido, estado.
5	Actor	El actor selecciona una cita para ver el detalle.
6	Sistema	El sistema muestra los datos completos de la cita y las acciones disponibles según el rol.
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
No aplica	—	—
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	No hay citas para esa fecha y filtros. (paso 4)	El sistema muestra “No hay citas registradas para esos criterios”.
FE-02	El profesional intenta ver citas de otro profesional. (paso 2)	El sistema lo restringe a su propio id_profesional.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
fecha_programada	Fecha (date)	—	SQL: NOT NULL (fecha_programada)	Sí	Día de la cita. Para citas nuevas, no puede ser pasada. [CITA]
id_profesional	Entero (int)	—	SQL: NOT NULL (id_profesional); SQL: GENERATED BY DEFAULT AS IDENTITY (id_profesional)	Sí	Debe estar activo. [PROFESIONAL]
estado	Cadena (string)	30	SQL: NOT NULL (estado); App: Pendiente de aprobación, Programada, En espera, En atención, Atendida, Cancelada, No asistió o Rechazada.	Sí	Estado de la cita. [CITA]
termino_busqueda	Cadena (string)	—	App: validación de formulario en el servidor	Sí	Texto de búsqueda por nombre, apellido, documento o username.
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
citas	Cadena (string)	—	App: validación de formulario en el servidor	Listado de citas con fecha, hora, mascota, profesional y estado.
id_cita	Entero (int)	—	SQL: NOT NULL (id_cita); SQL: UNIQUE (id_cita); SQL: GENERATED BY DEFAULT AS IDENTITY (id_cita)	Identificador único autogenerado por la base de datos. [CITA]
fecha_programada	Fecha (date)	—	SQL: NOT NULL (fecha_programada)	Obligatorio en el modelo. [CITA]
hora_programada	Hora (time)	—	SQL: NOT NULL (hora_programada)	Obligatorio en el modelo. [CITA]
estado	Cadena (string)	30	SQL: NOT NULL (estado); App: Pendiente de aprobación, Programada, En espera, En atención, Atendida, Cancelada, No asistió o Rechazada.	Estado de la cita. [CITA]
mascota	Cadena (string)	—	App: validación de formulario en el servidor	Valor de formulario. No es una columna del modelo relacional.
profesional	Cadena (string)	—	App: validación de formulario en el servidor	Valor de formulario. No es una columna del modelo relacional.
REGLAS DE NEGOCIO
ID	Descripción
RN-01	El alcance depende del rol: el recepcionista ve todo; el profesional y el propietario solo sus citas.
RN-02	La fecha por defecto es la de hoy.
RN-03	El listado es paginado y no modifica datos.

DIAGRAMA DE FLUJO

## Proceso 6 — Atención Veterinaria

CU_34 — Iniciar Atención Veterinaria
INFORMACIÓN GENERAL
Código	CU_34
Nombre	Iniciar Atención Veterinaria
Módulo	Atención Veterinaria
Actores	Profesional
Tipo	Primario
CU relacionados	CU_33 (Consultar agenda), CU_35 (Registrar síntomas), CU_38 (Finalizar atención).
DESCRIPCIÓN
El profesional toma una cita que está en estado En espera e inicia la atención registrando la hora de inicio. Esto cambia el estado de la cita a En atención.

PRECONDICIONES
- La cita está En espera y asignada al profesional.

POSTCONDICIONES
- Existe una atención en estado en_curso con hora_inicio registrada.
- La cita queda en En atención.

FLUJO NORMAL
Paso	Actor	Acción
1	Profesional	El profesional abre su agenda o la lista de pacientes en espera y selecciona la cita.
2	Sistema	El sistema valida que la cita esté En espera y pertenezca al profesional.
3	Profesional	El profesional selecciona “Iniciar atención”.
4	Sistema	El sistema crea el registro de atención en estado en_curso, guarda hora_inicio = actual y la cita pasa a En atención.
5	Sistema	El sistema muestra el formulario clínico para registrar síntomas y observaciones.
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
No aplica	—	—
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	La cita no está En espera. (paso 2)	“La cita no está lista para ser atendida”.
FE-02	Ya existe una atención abierta para esta cita. (paso 4)	“Ya hay una atención en curso para esta cita. Reanude la atención existente”.
FE-03	La cita pertenece a otro profesional. (paso 2)	“Esta cita no le fue asignada a usted”.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
id_cita	Entero (int)	—	SQL: NOT NULL (id_cita); SQL: UNIQUE (id_cita); SQL: GENERATED BY DEFAULT AS IDENTITY (id_cita)	Sí	Cita que originó la atención. Único: una atención por cita. [CITA]
id_mascota	Entero (int)	—	SQL: NOT NULL (id_mascota); SQL: GENERATED BY DEFAULT AS IDENTITY (id_mascota)	Sí	Identificador único autogenerado por la base de datos. [MASCOTA]
id_profesional	Entero (int)	—	SQL: NOT NULL (id_profesional); SQL: GENERATED BY DEFAULT AS IDENTITY (id_profesional)	Sí	Identificador único autogenerado por la base de datos. [PROFESIONAL]
nombre_mascota_no_registrada	Cadena (string)	100	SQL: CHECK CK_ATENCION_IDENTIFICACION_MASCOTA	No	Opcional en el modelo. [ATENCION]
especie_no_registrada	Cadena (string)	50	SQL: CHECK CK_ATENCION_IDENTIFICACION_MASCOTA	No	Opcional en el modelo. [ATENCION]
sexo_no_registrado	Cadena (string)	20	SQL: CHECK CK_ATENCION_IDENTIFICACION_MASCOTA	No	Opcional en el modelo. [ATENCION]
edad_aproximada_no_registrada	Cadena (string)	50	SQL: CHECK CK_ATENCION_IDENTIFICACION_MASCOTA	No	Opcional en el modelo. [ATENCION]
fecha	Fecha (date)	—	SQL: NOT NULL (fecha)	Sí	Obligatorio en el modelo. [ATENCION]
hora_inicio	Hora (time)	—	SQL: NOT NULL (hora_inicio)	Sí	Obligatorio en el modelo. [ATENCION]
peso_kg	Decimal	—	SQL: NOT NULL (peso_kg); App: entre 0.01 y 999.99 kg, con máximo dos decimales.	Sí	Peso medido en la atención, en kilogramos. [ATENCION]
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
id_atencion	Entero (int)	—	SQL: NOT NULL (id_atencion); SQL: GENERATED BY DEFAULT AS IDENTITY (id_atencion)	Identificador único autogenerado por la base de datos. [ATENCION]
estado	Cadena (string)	20	SQL: NOT NULL (estado); App: en_curso o finalizada.	Estado de la atención. [ATENCION]
peso_kg	Decimal	—	SQL: NOT NULL (peso_kg); App: entre 0.01 y 999.99 kg, con máximo dos decimales.	Peso medido en la atención, en kilogramos. [ATENCION]
fecha	Fecha (date)	—	SQL: NOT NULL (fecha)	Obligatorio en el modelo. [ATENCION]
hora_inicio	Hora (time)	—	SQL: NOT NULL (hora_inicio)	Obligatorio en el modelo. [ATENCION]
mascota	Cadena (string)	—	App: validación de formulario en el servidor	Valor de formulario. No es una columna del modelo relacional.
mensaje	Cadena (string)	—	App: validación de formulario en el servidor	Texto fijo que confirma la operación realizada.
REGLAS DE NEGOCIO
ID	Descripción
RN-01	La cita debe estar En espera y asignada al profesional.
RN-02	Solo puede existir una atención por cita.
RN-03	Al iniciar, la atención queda en_curso con hora_inicio actual y la cita pasa a En atención.

DIAGRAMA DE FLUJO

CU_35 — Registrar Síntomas y Observaciones
INFORMACIÓN GENERAL
Código	CU_35
Nombre	Registrar Síntomas y Observaciones
Módulo	Atención Veterinaria
Actores	Profesional
Tipo	Primario
CU relacionados	CU_34 (Iniciar atención), CU_36 (Registrar diagnóstico), CU_38 (Finalizar atención).
DESCRIPCIÓN
El profesional documenta lo que el propietario reporta (síntomas) y lo que observa durante el examen físico. Este paso se hace durante la atención activa.

PRECONDICIONES
- La atención está en estado en_curso (CU_34 ejecutado).

POSTCONDICIONES
- Quedan registrados los síntomas (obligatorio) y, si se ingresó, observaciones.

FLUJO NORMAL
Paso	Actor	Acción
1	Profesional	Durante la atención activa, el profesional completa los campos “Síntomas” (obligatorio) y “Observaciones” (opcional).
2	Sistema	El sistema guarda los datos con guardado automático cada 30 segundos.
3	Profesional	El profesional continúa con diagnóstico (CU_36).
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
No aplica	—	—
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	La atención ya fue finalizada. (paso 1)	El sistema bloquea los campos y muestra “La atención ya fue finalizada y no admite cambios”.
FE-02	Intenta continuar a CU_36 sin síntomas. (paso 1)	“Debe completar los síntomas antes de continuar”.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
id_atencion	Entero (int)	—	SQL: NOT NULL (id_atencion); SQL: GENERATED BY DEFAULT AS IDENTITY (id_atencion)	Sí	PK autogenerado. [ATENCION]
peso_kg	Decimal	—	SQL: NOT NULL (peso_kg); App: entre 0.01 y 999.99 kg, con máximo dos decimales.	Sí	Peso medido en la atención, en kilogramos. [ATENCION]
observaciones	Texto (text)	—	App: sin restricción adicional	No	Observaciones clínicas generales. [ATENCION]
dieta	Cadena (string)	500	App: sin restricción adicional	No	Opcional en el modelo. [ANAMNESIS]
enfermedades_previas	Texto (text)	—	App: sin restricción adicional	No	Opcional en el modelo. [ANAMNESIS]
esterilizado	Booleano (bool)	—	App: sin restricción adicional	No	Opcional en el modelo. [ANAMNESIS]
numero_partos	Entero (int)	—	App: sin restricción adicional	No	Opcional en el modelo. [ANAMNESIS]
cirugias_previas	Texto (text)	—	App: sin restricción adicional	No	Opcional en el modelo. [ANAMNESIS]
esquema_vacunal	Cadena (string)	500	App: sin restricción adicional	No	Opcional en el modelo. [ANAMNESIS]
ultima_desparasitacion_producto	Cadena (string)	500	App: sin restricción adicional	No	Opcional en el modelo. [ANAMNESIS]
tratamientos_recientes	Texto (text)	—	App: sin restricción adicional	No	Opcional en el modelo. [ANAMNESIS]
viajes_recientes	Texto (text)	—	App: sin restricción adicional	No	Opcional en el modelo. [ANAMNESIS]
vive_con_otros_animales	Booleano (bool)	—	App: sin restricción adicional	No	Opcional en el modelo. [ANAMNESIS]
otros_animales_cuales	Cadena (string)	500	App: sin restricción adicional	No	Opcional en el modelo. [ANAMNESIS]
comportamiento_animal	Texto (text)	—	App: sin restricción adicional	No	Opcional en el modelo. [ANAMNESIS]
motivo_consulta	Texto (text)	—	App: sin restricción adicional	No	Opcional en el modelo. [ANAMNESIS]
condicion_corporal	Entero corto (smallint)	—	SQL: CHECK CK_EXAMEN_CONDICION_CORPORAL; App: entero entre 1 y 5.	No	Condición corporal evaluada en la escala de 1 a 5. [EXAMEN_FISICO_GENERAL]
temperatura_c	Decimal	—	App: sin restricción adicional	No	Opcional en el modelo. [EXAMEN_FISICO_GENERAL]
frecuencia_cardiaca_l_min	Entero (int)	—	App: sin restricción adicional	No	Opcional en el modelo. [EXAMEN_FISICO_GENERAL]
frecuencia_respiratoria_r_min	Entero (int)	—	App: sin restricción adicional	No	Opcional en el modelo. [EXAMEN_FISICO_GENERAL]
tlcc_seg	Decimal	—	App: sin restricción adicional	No	Opcional en el modelo. [EXAMEN_FISICO_GENERAL]
trpc_seg	Decimal	—	App: sin restricción adicional	No	Opcional en el modelo. [EXAMEN_FISICO_GENERAL]
pulso	Cadena (string)	100	App: sin restricción adicional	No	Opcional en el modelo. [EXAMEN_FISICO_GENERAL]
mucosas	Cadena (string)	500	App: sin restricción adicional	No	Opcional en el modelo. [EXAMEN_FISICO_GENERAL]
porcentaje_deshidratacion	Decimal	—	App: sin restricción adicional	No	Opcional en el modelo. [EXAMEN_FISICO_GENERAL]
organos_sentidos	Texto (text)	—	App: sin restricción adicional	No	Opcional en el modelo. [EXAMEN_FISICO_GENERAL]
piel_pelaje	Texto (text)	—	App: sin restricción adicional	No	Opcional en el modelo. [EXAMEN_FISICO_GENERAL]
ganglios_linfaticos	Texto (text)	—	App: sin restricción adicional	No	Opcional en el modelo. [EXAMEN_FISICO_GENERAL]
sistema_digestivo	Texto (text)	—	App: sin restricción adicional	No	Opcional en el modelo. [EXAMEN_FISICO_GENERAL]
sistema_respiratorio	Texto (text)	—	App: sin restricción adicional	No	Opcional en el modelo. [EXAMEN_FISICO_GENERAL]
sistema_endocrino	Texto (text)	—	App: sin restricción adicional	No	Opcional en el modelo. [EXAMEN_FISICO_GENERAL]
sistema_musculo_esqueletico	Texto (text)	—	App: sin restricción adicional	No	Opcional en el modelo. [EXAMEN_FISICO_GENERAL]
sistema_nervioso	Texto (text)	—	App: sin restricción adicional	No	Opcional en el modelo. [EXAMEN_FISICO_GENERAL]
sistema_urinario	Texto (text)	—	App: sin restricción adicional	No	Opcional en el modelo. [EXAMEN_FISICO_GENERAL]
sistema_reproductivo	Texto (text)	—	App: sin restricción adicional	No	Opcional en el modelo. [EXAMEN_FISICO_GENERAL]
palpacion_rectal	Texto (text)	—	App: sin restricción adicional	No	Opcional en el modelo. [EXAMEN_FISICO_GENERAL]
otros	Texto (text)	—	App: sin restricción adicional	No	Opcional en el modelo. [EXAMEN_FISICO_GENERAL]
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
id_atencion	Entero (int)	—	SQL: NOT NULL (id_atencion); SQL: GENERATED BY DEFAULT AS IDENTITY (id_atencion)	Identificador único autogenerado por la base de datos. [ATENCION]
observaciones	Texto (text)	—	App: sin restricción adicional	Opcional en el modelo. [ATENCION]
anamnesis	Cadena (string)	—	App: validación de formulario en el servidor	Valor de formulario. No es una columna del modelo relacional.
examen_fisico	Cadena (string)	—	App: validación de formulario en el servidor	Valor de formulario. No es una columna del modelo relacional.
mensaje	Cadena (string)	—	App: validación de formulario en el servidor	Texto fijo que confirma la operación realizada.
REGLAS DE NEGOCIO
ID	Descripción
RN-01	Los síntomas son obligatorios.
RN-02	Los datos se guardan automáticamente cada 30 segundos.
RN-03	Una atención finalizada no admite cambios.

DIAGRAMA DE FLUJO

CU_36 — Registrar Diagnóstico
INFORMACIÓN GENERAL
Código	CU_36
Nombre	Registrar Diagnóstico
Módulo	Atención Veterinaria
Actores	Profesional
Tipo	Primario
CU relacionados	CU_35 (Registrar síntomas), CU_37 (Registrar tratamiento), CU_38 (Finalizar atención).
DESCRIPCIÓN
El profesional registra el diagnóstico realizado en función de los síntomas y observaciones. Campo obligatorio antes de finalizar la atención.

PRECONDICIONES
- Síntomas registrados (CU_35).

POSTCONDICIONES
- Diagnóstico persistido en la atención en curso.

FLUJO NORMAL
Paso	Actor	Acción
1	Profesional	El profesional completa el campo “Diagnóstico”.
2	Sistema	El sistema guarda automáticamente.
3	Profesional	El profesional continúa con tratamiento y recomendaciones (CU_37).
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
No aplica	—	—
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	La atención está finalizada. (paso 1)	Bloquea edición.
FE-02	Intenta finalizar la atención sin diagnóstico. (paso 3)	“Debe registrar el diagnóstico antes de finalizar la atención”.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
id_atencion	Entero (int)	—	SQL: NOT NULL (id_atencion); SQL: GENERATED BY DEFAULT AS IDENTITY (id_atencion)	Sí	PK autogenerado. [ATENCION]
observaciones	Texto (text)	—	App: sin restricción adicional	No	Diagnóstico del profesional. [ATENCION]
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
id_atencion	Entero (int)	—	SQL: NOT NULL (id_atencion); SQL: GENERATED BY DEFAULT AS IDENTITY (id_atencion)	Identificador único autogenerado por la base de datos. [ATENCION]
observaciones	Texto (text)	—	App: sin restricción adicional	Opcional en el modelo. [ATENCION]
mensaje	Cadena (string)	—	App: validación de formulario en el servidor	Texto fijo que confirma la operación realizada.
REGLAS DE NEGOCIO
ID	Descripción
RN-01	El diagnóstico es obligatorio para finalizar la atención.
RN-02	Los datos se guardan automáticamente.
RN-03	Una atención finalizada no admite cambios.

DIAGRAMA DE FLUJO

CU_37 — Registrar Tratamiento y Recomendaciones
INFORMACIÓN GENERAL
Código	CU_37
Nombre	Registrar Tratamiento y Recomendaciones
Módulo	Atención Veterinaria
Actores	Profesional
Tipo	Primario
CU relacionados	CU_36 (Registrar diagnóstico), CU_38 (Finalizar atención).
DESCRIPCIÓN
El profesional registra el tratamiento aplicado o prescrito (obligatorio) y las recomendaciones para el propietario (opcional). Las recomendaciones son indicaciones que el propietario debe seguir en casa.

PRECONDICIONES
- Diagnóstico registrado (CU_36).

POSTCONDICIONES
- Tratamiento y recomendaciones (si las hay) persistidos.

FLUJO NORMAL
Paso	Actor	Acción
1	Profesional	El profesional completa el campo “Tratamiento”.
2	Sistema	El sistema guarda automáticamente.
3	Profesional	Opcionalmente, completa “Recomendaciones”.
4	Sistema	El sistema guarda automáticamente.
5	Profesional	El profesional continúa a finalizar la atención (CU_38).
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
No aplica	—	—
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	La atención está finalizada. (paso 1)	Bloquea edición.
FE-02	Intenta finalizar sin tratamiento. (paso 5)	“Debe registrar el tratamiento antes de finalizar”.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
id_atencion	Entero (int)	—	SQL: NOT NULL (id_atencion); SQL: GENERATED BY DEFAULT AS IDENTITY (id_atencion)	Sí	PK autogenerado. [ATENCION]
observaciones	Texto (text)	—	App: sin restricción adicional	No	Indicaciones para el propietario (dieta, cuidados, control). [ATENCION]
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
id_atencion	Entero (int)	—	SQL: NOT NULL (id_atencion); SQL: GENERATED BY DEFAULT AS IDENTITY (id_atencion)	Identificador único autogenerado por la base de datos. [ATENCION]
observaciones	Texto (text)	—	App: sin restricción adicional	Opcional en el modelo. [ATENCION]
mensaje	Cadena (string)	—	App: validación de formulario en el servidor	Texto fijo que confirma la operación realizada.
REGLAS DE NEGOCIO
ID	Descripción
RN-01	El tratamiento es obligatorio; las recomendaciones son opcionales.
RN-02	Los datos se guardan automáticamente.
RN-03	Una atención finalizada no admite cambios.

DIAGRAMA DE FLUJO

CU_38 — Finalizar Atención Veterinaria
INFORMACIÓN GENERAL
Código	CU_38
Nombre	Finalizar Atención Veterinaria
Módulo	Atención Veterinaria
Actores	Profesional
Tipo	Primario
CU relacionados	CU_34 (Iniciar atención), CU_35 (Registrar síntomas), CU_36 (Registrar diagnóstico), CU_37 (Registrar tratamiento), CU_24 (Consultar historial).
DESCRIPCIÓN
Cierra la atención registrando hora_fin y verificando que síntomas, diagnóstico y tratamiento estén completos. Cambia el estado de la atención a finalizada y el de la cita a Atendida.

PRECONDICIONES
- La atención está en_curso y tiene síntomas, diagnóstico y tratamiento completos.

POSTCONDICIONES
- Atención finalizada.
- Cita en Atendida.
- Historial clínico de la mascota actualizado.

FLUJO NORMAL
Paso	Actor	Acción
1	Profesional	El profesional selecciona “Finalizar atención”.
2	Sistema	El sistema valida: síntomas no vacío, diagnóstico no vacío, tratamiento no vacío.
3	Profesional	El profesional confirma la finalización.
4	Sistema	El sistema guarda hora_fin = actual, estado = finalizada. Cambia la cita a Atendida y deja la atención disponible para consulta histórica.
5	Sistema	El sistema muestra “Atención finalizada correctamente” y permite imprimir la constancia.
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
No aplica	—	—
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	Faltan síntomas, diagnóstico o tratamiento. (paso 2)	El sistema lista los campos pendientes y bloquea la finalización.
FE-02	La atención ya está finalizada. (paso 1)	“La atención ya fue finalizada anteriormente”.
FE-03	hora_fin quedó anterior a hora_inicio. (paso 1)	“La hora de finalización debe ser posterior a la de inicio”.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
id_atencion	Entero (int)	—	SQL: NOT NULL (id_atencion); SQL: GENERATED BY DEFAULT AS IDENTITY (id_atencion)	Sí	PK autogenerado. [ATENCION]
peso_kg	Decimal	—	SQL: NOT NULL (peso_kg); App: entre 0.01 y 999.99 kg, con máximo dos decimales.	Sí	Peso medido en la atención, en kilogramos. [ATENCION]
observaciones	Texto (text)	—	App: sin restricción adicional	No	Opcional en el modelo. [ATENCION]
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
id_atencion	Entero (int)	—	SQL: NOT NULL (id_atencion); SQL: GENERATED BY DEFAULT AS IDENTITY (id_atencion)	Identificador único autogenerado por la base de datos. [ATENCION]
estado	Cadena (string)	20	SQL: NOT NULL (estado); App: en_curso o finalizada.	Estado de la atención. [ATENCION]
hora_fin	Hora (time)	—	App: sin restricción adicional	Opcional en el modelo. [ATENCION]
fecha_modificacion	Fecha y hora (datetime)	—	App: sin restricción adicional	Opcional en el modelo. [ATENCION]
estado_cita	Cadena (string)	—	App: validación de formulario en el servidor	Valor de formulario. No es una columna del modelo relacional.
mensaje	Cadena (string)	—	App: validación de formulario en el servidor	Texto fijo que confirma la operación realizada.
REGLAS DE NEGOCIO
ID	Descripción
RN-01	Para finalizar deben estar completos los síntomas, el diagnóstico y el tratamiento.
RN-02	La hora_fin debe ser posterior a la hora_inicio.
RN-03	Al finalizar, la atención queda finalizada y la cita pasa a Atendida.
RN-04	Una atención no puede finalizarse dos veces.

DIAGRAMA DE FLUJO

CU_39 — Consultar Detalle de Atención
INFORMACIÓN GENERAL
Código	CU_39
Nombre	Consultar Detalle de Atención
Módulo	Atención Veterinaria
Actores	Profesional, Recepcionista, Propietario
Tipo	Secundario
CU relacionados	CU_24 (Consultar historial de la mascota), CU_38 (Finalizar atención).
DESCRIPCIÓN
Permite ver toda la información clínica de una atención ya finalizada. Los permisos de lectura difieren según el actor: el profesional ve solo las atenciones que él realizó; el recepcionista y el propietario pueden ver solo atenciones finalizadas.

PRECONDICIONES
- La atención existe.
- El actor tiene permiso de lectura.

POSTCONDICIONES
- Se visualiza el detalle.
- No se modifican datos.

FLUJO NORMAL
Paso	Actor	Acción
1	Actor	El actor abre una atención desde la ficha de la mascota, de la cita o de su agenda.
2	Sistema	El sistema aplica permisos: Profesional solo si es el responsable; Propietario solo si la mascota le pertenece y la atención está finalizada; Recepcionista solo si finalizada.
3	Sistema	El sistema muestra todos los campos clínicos: síntomas, observaciones, diagnóstico, tratamiento, recomendaciones, profesional, fechas y horas.
FLUJOS ALTERNATIVOS
ID	Nombre	Acción
No aplica	—	—
FLUJOS DE EXCEPCIÓN
ID	Nombre	Acción
FE-01	El profesional intenta ver una atención que no es suya. (paso 2)	“No tiene permisos para esta atención”.
FE-02	El propietario o el recepcionista intentan ver una atención aún en curso. (paso 2)	“La atención aún está en curso. Estará disponible al finalizar”.
FE-03	La atención no existe. (paso 1)	“No se encontró la atención solicitada”.
DESCRIPCIÓN CAMPOS DE ENTRADA
Campo	Tipo	Longitud	Validaciones	Requerido	Descripción
id_atencion	Entero (int)	—	SQL: NOT NULL (id_atencion); SQL: GENERATED BY DEFAULT AS IDENTITY (id_atencion)	Sí	PK autogenerado. [ATENCION]
DESCRIPCIÓN CAMPOS DE SALIDA
Campo	Tipo	Longitud	Validaciones	Descripción
id_atencion	Entero (int)	—	SQL: NOT NULL (id_atencion); SQL: GENERATED BY DEFAULT AS IDENTITY (id_atencion)	Identificador único autogenerado por la base de datos. [ATENCION]
fecha	Fecha (date)	—	SQL: NOT NULL (fecha)	Obligatorio en el modelo. [ATENCION]
hora_inicio	Hora (time)	—	SQL: NOT NULL (hora_inicio)	Obligatorio en el modelo. [ATENCION]
hora_fin	Hora (time)	—	App: sin restricción adicional	Opcional en el modelo. [ATENCION]
peso_kg	Decimal	—	SQL: NOT NULL (peso_kg); App: entre 0.01 y 999.99 kg, con máximo dos decimales.	Peso medido en la atención, en kilogramos. [ATENCION]
estado	Cadena (string)	20	SQL: NOT NULL (estado); App: en_curso o finalizada.	Estado de la atención. [ATENCION]
observaciones	Texto (text)	—	App: sin restricción adicional	Opcional en el modelo. [ATENCION]
mascota	Cadena (string)	—	App: validación de formulario en el servidor	Valor de formulario. No es una columna del modelo relacional.
profesional	Cadena (string)	—	App: validación de formulario en el servidor	Valor de formulario. No es una columna del modelo relacional.
REGLAS DE NEGOCIO
ID	Descripción
RN-01	El profesional solo ve las atenciones que él realizó.
RN-02	El recepcionista y el propietario solo ven atenciones finalizadas; el propietario solo las de sus mascotas.
RN-03	La consulta no modifica datos.

DIAGRAMA DE FLUJO

