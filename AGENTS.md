# AGENTS.md — Reglas de Arquitectura y Desarrollo para HuellaVet

## 1. Identidad del Proyecto
- **Nombre del sistema:** HuellaVet — Sistema de Gestión de Citas y Atención Veterinaria.
- **Marco normativo:** Cumplimiento de Ley 1581 de 2012 (protección de datos personales en Colombia). Toda operación de lectura/escritura debe validar autenticación, rol y permisos en el servidor, y registrar auditoría (`usuario_creacion`, `usuario_registro`, `fecha_creacion`, `fecha_modificacion`).

## 2. Stack Tecnológico Obligatorio
- **Lenguaje:** Python 3.11+.
- **Framework Web:** Flask + Jinja2.
- **Frontend:** Bootstrap 5 (via CDN o local) + hoja de estilos personalizada `static/css/huellavet.css`. **PROHIBIDO mezclar Tailwind CSS.**
- **Base de datos:** PostgreSQL 15+.
- **Driver de BD:** `psycopg` (psycopg3) con SQL parametrizado (`%s`). **PROHIBIDO usar ORMs como SQLAlchemy.**

## 2.1 Patrón Arquitectónico Oficial
- **Paradigma:** Cliente-Servidor Web (Navegador ↔ Servidor Flask ↔ PostgreSQL).
- **Estilo Arquitectónico:** Monolito Modular dividido en 6 procesos de negocio (`p1_usuarios` a `p6_atencion_veterinaria`).
- **Patrón de Diseño:** MVC (Modelo-Vista-Controlador) en capas:
  - **Vista (`vistas/`):** Solo HTML/Jinja2/Bootstrap. Prohibido incluir lógica de negocio o SQL.
  - **Controlador (`controlador.py`):** Solo recibe formularios/peticiones HTTP, llama al `servicio.py` y devuelve la vista o redirección.
  - **Modelo de Negocio y Datos (`servicio.py` + `repositorio.py`):** Contiene las reglas de los casos de uso y las consultas SQL en PostgreSQL.

## 3. Arquitectura Modular por Procesos y Capas (Estricta)
El sistema se divide en `app/compartido/` (infraestructura común) y `app/modulos/` con los **6 procesos del negocio** (`p1_usuarios` a `p6_atencion_veterinaria`).
Dentro de cada proceso debe existir separación estricta de responsabilidades:
- `controlador.py`: Blueprint de Flask, recibe peticiones HTTP y renderiza plantillas de `vistas/pX_.../`.
- `servicio.py`: Lógica de negocio y reglas de los Casos de Uso (`CU_01` a `CU_39`).
- `repositorio.py`: Consultas SQL puras con `psycopg3` (`%s`). **Ningún otro archivo puede ejecutar SQL.**
- `validaciones.py`: Validación de formatos, rangos y campos obligatorios.
- **Regla de comunicación entre procesos:** Un proceso nunca consulta directamente las tablas SQL de otro proceso; si necesita datos de otro módulo (por ejemplo, Citas necesita verificar si una Mascota está activa), debe llamar al `servicio.py` del otro proceso.


```huellavet/
├── AGENTS.md
├── database/
│   ├── schema.sql
│   └── seed.sql
├── app/
│   ├── __init__.py
│   ├── config.py
│   ├── compartido/                    # Elementos transversales a toda la app
│   │   ├── conexion.py                # Conexión única a PostgreSQL
│   │   ├── sesion_permisos.py         # Decoradores de login y roles
│   │   └── navegacion.py              # Menú lateral dinámico
│   ├── modulos/                       # <-- AQUÍ ESTÁN TUS 6 PROCESOS
│   │   ├── p1_usuarios/               # CU_01 a CU_08
│   │   │   ├── controlador.py
│   │   │   ├── servicio.py
│   │   │   ├── repositorio.py
│   │   │   └── validaciones.py
│   │   ├── p2_profesionales/          # CU_09 a CU_13 (incluye Contratos y Especialidades)
│   │   │   ├── controlador.py
│   │   │   ├── servicio.py
│   │   │   ├── repositorio.py
│   │   │   └── validaciones.py
│   │   ├── p3_propietarios/           # CU_14 a CU_18
│   │   ├── p4_mascotas/               # CU_19 a CU_24
│   │   ├── p5_citas/                  # CU_25 a CU_33
│   │   └── p6_atencion_veterinaria/   # CU_34 a CU_39
│   ├── vistas/                        # Plantillas HTML también separadas por proceso
│   │   ├── layouts/
│   │   ├── p1_usuarios/
│   │   ├── p2_profesionales/
│   │   ├── p3_propietarios/
│   │   ├── p4_mascotas/
│   │   ├── p5_citas/
│   │   └── p6_atencion_veterinaria/
│   └── static/
└── main.py

```

## 4. Sistema Visual e Interfaz (UI-01 a UI-04)
- **Tipografía:** `Arial, Helvetica, sans-serif`.
- **Paleta de colores (CSS Variables en `huellavet.css`):**
  - `--hv-primary: #235B69;` (Teal institucional: botones primarios, enlaces activos, encabezados).
  - `--hv-primary-hover: #1A4651;`
  - `--hv-accent-mint: #DDEFEA;` (Menta suave: ítem activo en menú lateral, tarjetas destacadas).
  - `--hv-bg: #F5F7F8;` (Fondo general de aplicación).
  - `--hv-surface: #FFFFFF;` (Tarjetas, tablas, modales y formularios).
  - `--hv-border: #D9E2E5;`
  - `--hv-text: #1F2933;`
  - `--hv-text-muted: #52606D;`
- **Bordes y componentes:** `border-radius: 8px` en tarjetas, botones e inputs.
- **Responsive obligatorio:**
  - **Escritorio (`≥ 1024 px`):** Barra lateral fija a la izquierda (`250 px`), contenido principal a la derecha.
  - **Tableta / Móvil (`< 1024 px`):** Menú colapsable (offcanvas Bootstrap). Listados densos deben verse como tablas en PC y adaptarse limpiamente (tarjetas o scroll horizontal controlado) en móvil.
- **Patrones maestros:**
  - `vistas/auth/login.html` sigue **UI-01** (tarjeta centrada, icono veterinario, toggle ver contraseña, mensaje de error genérico sin revelar si el usuario existe).
  - `vistas/layouts/base.html` sigue **UI-02** (barra superior con usuario/rol + menú lateral filtrado por rol).
  - Todos los formularios replican el patrón visual de **UI-03**.
  - Todos los listados/consultas replican el patrón visual de **UI-04** (filtros superiores, tabla paginada, badges de estado y acciones por fila).

## 5. Reglas de Base de Datos (Fuente de Verdad)
- Los nombres de tablas y columnas de `database/schema.sql` son **inmutables**. No inventar columnas que no existan en el SQL.
- **El esquema tiene 13 tablas:** `ROL`, `PERSONA`, `USUARIO`, `PROFESIONAL`, `CONTRATO`, `PROFESIONAL_CONTRATO`, `ESPECIALIDAD`, `PROFESIONAL_ESPECIALIDAD`, `MASCOTA`, `CITA`, `ATENCION`, `ANAMNESIS`, `EXAMEN_FISICO_GENERAL`.
- **Sin tabla `PROPIETARIO`:** Un propietario es un registro en `PERSONA` asociado a una o más filas en `MASCOTA` (`id_persona_propietario`). `id_persona_propietario` puede ser `NULL` (animales rescatados).
- **Sin tabla `HISTORIAL_ESTADO_CONTRATO`:** la vigencia del profesional se deriva de `CONTRATO` + `PROFESIONAL_CONTRATO.estado_profesional`.
- **Sin tablas de síntomas, diagnósticos, tratamientos ni medicamentos:** el diagnóstico, el tratamiento y las recomendaciones se registran como texto en `ATENCION.observaciones`; la anamnesis y el examen físico tienen tabla propia (`ANAMNESIS`, `EXAMEN_FISICO_GENERAL`).
- **Documentos opcionales:** `PERSONA.tipo_documento` y `PERSONA.numero_documento` pueden ser ambos `NULL` (ej. acompañantes menores de edad), pero si uno se informa, ambos son obligatorios (`CK_PERSONA_DOCUMENTO_COMPLETO`).
- **Índices únicos parciales (PostgreSQL):** `UQ_PERSONA_documento` y `UQ_ATENCION_CITA_NO_NULA` filtran por `IS NOT NULL`, de modo que varios `NULL` conviven sin duplicarse. No sustituirlos por `UNIQUE` en línea.
- **Restricciones `CHECK` vigentes:** `CK_PERSONA_DOCUMENTO_COMPLETO`, `CK_ATENCION_IDENTIFICACION_MASCOTA`, `CK_ATENCION_CITA_REQUIERE_MASCOTA`, `CK_EXAMEN_CONDICION_CORPORAL`.
- **Sin auditoría universal:** `PERSONA` y `CONTRATO` no tienen columnas de fecha ni de usuario de auditoría. No documentar ni prometer auditoría donde el esquema no la tiene.

## 6. Reglas de Negocio por Proceso (P1 a P6)
- **Roles base (`ROL`):** `Administrador`, `Recepcionista`, `Profesional Veterinario`, `Propietario`.
- **Estados de `USUARIO.estado`:** solo `activo` e `inactivo`. **No existe estado `bloqueado`**; el bloqueo de acceso se resuelve con `inactivo`.
- **P1 — Usuarios (`CU_01` a `CU_08`):**
  - Contraseñas cifradas con `werkzeug.security` (`generate_password_hash` / `check_password_hash`). Mínimo 8 caracteres, con mayúscula, minúscula, número y símbolo.
  - `username`: hasta 30 caracteres, solo letras, números, punto, guion y guion bajo.
  - Solo usuarios con `estado = 'activo'` pueden iniciar sesión. El mensaje de error es genérico y no revela si el username existe.
  - Al autenticar o consultar profesionales, verificar vigencia de contratos: si un profesional no tiene contratos con `fecha_finalizacion IS NULL OR fecha_finalizacion >= CURRENT_DATE`, actualizar automáticamente `PROFESIONAL_CONTRATO.estado_profesional = 'inactivo'` (y su cuenta `USUARIO.estado = 'inactivo'` si aplica).
  - El **Administrador** crea cuentas de `Administrador`, `Recepcionista` y `Profesional Veterinario`.
  - El **Recepcionista** puede crear personas (`PERSONA`) y generar su cuenta `USUARIO` con rol `Propietario` y contraseña temporal para que el propietario ingrese y la cambie (`CU_06`).
  - El servicio impide que el administrador que opera se quite a sí mismo el rol de Administrador o desactive su propia cuenta.
- **P2 — Profesionales (`CU_09` a `CU_13`):**
  - **Todas las rutas del módulo exigen rol `Administrador`**: `/profesionales`, `/profesionales/nuevo` y `/profesionales/<id>/contrato` están protegidas con `@rol_requerido("Administrador")`. El menú lateral solo ofrece «Profesionales» al Administrador; el Recepcionista no accede a este módulo.
  - `PROFESIONAL` aplica solo a médicos veterinarios (`numero_colegiatura`), nunca a recepcionistas.
  - Se registra una sola vez por `PERSONA`. Si regresa tras finalizar contrato, se reutiliza su `id_profesional` y se le asocia un nuevo `CONTRATO`.
  - Al registrar el perfil se exige **al menos una especialidad** y no se permiten duplicadas.
  - **No existe una desactivación manual del profesional.** El estado vive en `PROFESIONAL_CONTRATO.estado_profesional` y se deriva del contrato: al vencer `CONTRATO.fecha_finalizacion` el vínculo pasa a `inactivo` y, si no queda otro contrato vigente, la cuenta `USUARIO` asociada también. El CU_12 documenta el registro del contrato, no un botón de desactivación.
- **P3 — Propietarios (`CU_14` a `CU_18`):**
  - El propietario consulta sus datos en modo **solo lectura**; solo Administrador y Recepcionista editan `PERSONA`.
  - P3 obtiene el conjunto de personas propietarias mediante el servicio de P4, sin crear una tabla `PROPIETARIO`.
- **P4 — Mascotas (`CU_19` a `CU_24`):**
  - Baja lógica mediante `estado` (`activo`, `inactivo`, `fallecido`). Si es `fallecido`, exigir `fecha_fallecimiento` y `motivo_fallecimiento`.
  - `situacion` es obligatoria y describe el estado de la mascota en el centro (adopción, rescate, tránsito, hospitalización); no es un catálogo cerrado.
  - `sexo` admite `Macho`, `Hembra` o `No especificado`. `especie` es texto libre.
  - **El peso no se guarda en la ficha:** se mide y se conserva en `ATENCION.peso_kg`.
  - No se puede desactivar si tiene citas en estado `Programada` o `En espera`.
- **P5 — Citas (`CU_25` a `CU_33`):**
  - Estados válidos de `CITA.estado`: `Pendiente de aprobación`, `Programada`, `En espera`, `En atención`, `Atendida`, `Cancelada`, `No asistió`, `Rechazada`. El esquema no impone `CHECK` sobre esta columna: el servidor es la fuente.
  - Solicitudes nuevas inician en `Pendiente de aprobación`. Solo el Recepcionista aprueba (`Programada`) o rechaza (`Rechazada` con `motivo_rechazo` obligatorio).
  - La duración (`duracion_min`) se valida entre **5 y 240 minutos**.
  - Validar que no haya solapamiento de horarios (`fecha_programada`, `hora_programada`, `duracion_min`) para un mismo `id_profesional` activo.
  - Citas sin programación previa (Walk-in) se crean directo en `En espera` con `es_sin_programacion_previa = TRUE` y `hora_llegada = NOW()`.
- **P6 — Atención Veterinaria (`CU_34` a `CU_39`):**
  - Alcance actual de tablas: `ATENCION`, `ANAMNESIS` y `EXAMEN_FISICO_GENERAL` (no crear tablas adicionales de diagnóstico/tratamiento aún; usar `ATENCION.observaciones` para notas clínicas generales y cierre).
  - Soporta mascotas registradas (`id_mascota`) o no registradas (`id_mascota IS NULL` + `nombre_mascota_no_registrada` + `especie_no_registrada`), cumpliendo `CK_ATENCION_IDENTIFICACION_MASCOTA`.
  - `peso_kg` es obligatorio en la atención y se valida entre 0,01 y 999,99 kg. `condicion_corporal` admite 1 a 5 (`CK_EXAMEN_CONDICION_CORPORAL`).
  - Al finalizar atención (`estado = 'finalizada'`, `hora_fin` registrada), si tiene `id_cita`, cambiar `CITA.estado` a `'Atendida'`. Una atención finalizada es inmutable (solo lectura).

## 7. Ajustes implementados de interfaz y reglas
- **Citas programadas:** la solicitud del propietario, la aprobación en recepción y la modificación de una cita ofrecen horas en bloques de 15 minutos desde `07:00` hasta `19:00`, incluyendo `19:00`.
- **Tipos de cita:** `tipo_cita` se limita en los formularios y en el servidor a `Consulta general`, `Vacunación`, `Cirugía`, `Control`, `Emergencia` y `Otro`.
- **Walk-in:** recepción registra fecha y hora de atención editables, inicializadas con la fecha y hora actuales. La fecha permitida va desde hoy menos siete días hasta hoy; si se elige hoy, la hora no puede ser posterior a la actual. Se guarda `fecha_programada` y `hora_programada` con los valores elegidos, `hora_llegada = NOW()`, `estado = 'En espera'` y `es_sin_programacion_previa = TRUE`.
- **Tipos de contrato:** `tipo_contrato` se limita a `Término indefinido`, `Término fijo`, `Prestación de servicios`, `Por obra o labor` y `Otro`. El detalle opcional de `Otro` se almacena en `CONTRATO.descripcion`, porque el esquema no tiene una columna independiente. Los contratos a término indefinido no reciben `fecha_finalizacion`; los demás tipos requieren una fecha final posterior o igual al inicio.
- **Foco de formularios:** los campos enfocados usan borde de 2 px en `#235B69`, halo `0 0 0 0.22rem rgba(35, 91, 105, 0.22)` y fondo `#FAFCFC`.
- **Fondos de aplicación:** el fondo general utiliza `--hv-bg: #F5F7F8` y las tarjetas y superficies usan `--hv-surface: #FFFFFF`.

## 8. Trazabilidad de casos de uso y rutas
La correspondencia entre los 39 casos de uso y las rutas Flask que los implementan está en
`HuellaVet_Documento_Tecnico_Actualizado.docx` (sección 13). Resumen:

- **CU_17 «Desactivar Propietario»** no tiene ruta propia en el controlador actual: se resuelve dentro de la gestión de personas.
- **CU_13, CU_23 y CU_26** se resuelven dentro del listado correspondiente, filtrado por rol.
- **CU_36 y CU_37** comparten la ruta `POST /atenciones/<id_atencion>/editar` con CU_35, que guarda `ANAMNESIS` y `EXAMEN_FISICO_GENERAL`.
- **CU_38** usa la misma ruta con la acción `finalizar`.
- Al agregar o cambiar una ruta, actualizar esta tabla y el documento técnico.

## 9. Documento técnico
- La fuente documental es `HuellaVet_Documento_Tecnico_Actualizado.docx`, generado desde
  `documento_tecnico_actualizado.md`. El `.md` es la fuente editable: se modifica el texto ahí y
  se regenera el `.docx`.
- Cuando cambie `database/schema.sql` o una regla de negocio, actualizar el documento técnico
  para que las tablas de campos, las validaciones y las reglas de los 39 casos de uso sigan
  reflejando el código.

## 10. Cadena de generación (scripts)
El documento y sus diagramas se regeneran siempre en este orden:

| Paso | Script | Produce |
|---|---|---|
| 1 | `parse_cu_md.py` | Extrae los 39 CU del `documento_tecnico.md` original a estructuras manipulables. |
| 2 | `schema_pg.py` | Lee `database/schema.sql` (13 tablas) y expone helpers de columnas, PK, FK, CHECK y UNIQUE. |
| 3 | `cu_postgres.py` | Corrige los 39 CU contra el esquema real (tipos, longitudes, obligatoriedad, reglas, nombres de campo del formulario). |
| 4 | `build_doc_md.py` | Genera `documento_tecnico_actualizado.md` (prosa P1–P6 + anexo con los 39 CU). |
| 5 | `diagrama_svg.py` + `generar_diagramas.py` | Genera `diagramas/CU_XX.png` (3×) y `diagramas/svg/CU_XX.svg` desde las tablas de flujo, FA y FE de cada CU. |
| 6 | `build_doc_docx.py` | Genera `HuellaVet_Documento_Tecnico_Actualizado.docx` con tablas reales y los 39 diagramas bajo «DIAGRAMA DE FLUJO». |
| 7 | `verificar_documento.py` | Verifica que el DOCX tenga los 39 CU, que ningún campo apunte a una columna inexistente y que no queden marcas markdown ni caracteres corruptos. |
| 8 | `overlay.py` + `corregir_ui.py` | Corrige el PDF de planificación de UI (`Planificacion_HuellaVet_UI01_UI05_CORREGIDA.pdf`) por superposición: recorta el texto obsoleto y dibuja el texto nuevo en la misma caja, conservando el esquema de 110 marcadores. |

- **Correcciones aplicadas al PDF de UI** (verificadas contra `proyecto/` y `database/schema.sql`;
  16 páginas corregidas: 3, 6, 7, 8, 12, 13, 23, 27, 33, 34, 35, 36, 46, 54, 55 y 56):
  - Tablas del MER de UI-02 y UI-05 sustituidas por las reales: `PROFESIONAL_CONTRATO` / `CONTRATO`
    en lugar de `HISTORIAL_ESTADO_PROFESIONAL`; `PERSONA` (propietario) sin tabla `PROPIETARIO`;
    `CITA.id_mascota` en lugar de la tabla puente `CITA_MASCOTA`; `ATENCION` + `ANAMNESIS` +
    `EXAMEN_FISICO_GENERAL` en lugar de los catálogos clínicos de Síntoma, Diagnóstico y Tratamiento.
  - La sección 4 pasa a describir la arquitectura modular por procesos real
    (`app/modulos/p1_usuarios` a `p6_atencion_veterinaria`, `app/compartido/`, `app/vistas/`).
  - CU_09, CU_11 y CU_12 de UI-02 pasan de Recepcionista a **Administrador**, que es el rol que
    exigen las rutas `/profesionales`, `/profesionales/nuevo` y `/profesionales/<id>/contrato`.
  - La duración deja de estar declarada como campo ausente: `duracion_min` es editable con rango
    **5–240** y valor inicial 30, tal como lo validan `p5_citas/validaciones.py` y el formulario
    (corregido en las págs 23, 27, 36, 46, 54, 55 y 56).
  - CU_12 se renombra a «Gestionar Contrato del Profesional»: el código no permite activar o
    desactivar profesionales a mano, la vigencia se deriva de `CONTRATO.fecha_finalizacion`.
  - Se elimina la mención al estado `bloqueado` (págs 6, 7 y 8): `USUARIO.estado` solo admite
    `activo` e `inactivo`.
  - Se corrige la lista de estados de `CITA.estado` (pág 56) y se remite a §3.3 de UI-02.
- **Cómo se aplica sin fuente editable:** el PDF llega sin texto editable, así que `overlay.py`
  superpone rectángulos blancos y texto nuevo. Para que el contenido antiguo tampoco sobreviva en
  la capa de texto (búsqueda y copiado), las 16 páginas corregidas se rasterizan a 300 dpi y el
  texto nuevo se vuelve a dibujar encima como texto: el resultado es un PDF limpio, con 57 páginas
  y los 110 marcadores del outline intactos.
- **Correcciones derivadas en el documento técnico:** CU_09 a CU_12 cambian su actor a
  Administrador y CU_12 se reescribe como «Gestionar Contrato del Profesional», porque el código
  no implementa una desactivación manual con motivo: el estado profesional se deriva del contrato.

- **Estilo de los diagramas:** paleta `--hv-*` de §4, fondo blanco, Liberation Sans, radio de 8 px;
  el actor se distingue por relleno (menta = usuario, blanco = sistema), las decisiones son rombos
  y las excepciones usan el acento terracota `#C2410C`.
- **Derivación de las decisiones:** cada FE/FA genera una decisión anclada al paso que referencia
  (`(paso N)`) o, si no lo referencia, al paso con mayor solapamiento de palabras clave.
- El motor es un renderizador SVG propio, no Graphviz: el auto-layout de Graphviz descentra la
  columna principal de los flujos largos.
