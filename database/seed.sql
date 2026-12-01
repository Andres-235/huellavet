-- Datos iniciales para ejecutar después de database/schema.sql.
-- Las inserciones son idempotentes por nombre de rol, especialidad y username.
BEGIN;

INSERT INTO ROL (nombre_rol, descripcion) VALUES
  ('Administrador', 'Administración del sistema y gestión de usuarios'),
  ('Recepcionista', 'Gestión de propietarios, mascotas y citas'),
  ('Profesional Veterinario', 'Atención clínica veterinaria'),
  ('Propietario', 'Consulta de mascotas y solicitudes de cita')
ON CONFLICT (nombre_rol) DO NOTHING;

INSERT INTO ESPECIALIDAD (nombre_especialidad, descripcion) VALUES
  ('Medicina interna', 'Diagnóstico y manejo de enfermedades de órganos y sistemas internos'),
  ('Cirugía veterinaria', 'Procedimientos quirúrgicos y cuidado perioperatorio'),
  ('Dermatología veterinaria', 'Diagnóstico y tratamiento de enfermedades de piel y pelaje'),
  ('Odontología veterinaria', 'Salud oral y procedimientos odontológicos en animales'),
  ('Medicina de animales exóticos', 'Atención de aves, reptiles y pequeños mamíferos exóticos')
ON CONFLICT (nombre_especialidad) DO NOTHING;

WITH nueva_persona AS (
  INSERT INTO PERSONA (tipo_documento, numero_documento, nombres, apellidos, correo)
  SELECT NULL, NULL, 'Administrador', 'Inicial', NULL
  WHERE NOT EXISTS (SELECT 1 FROM USUARIO WHERE username = 'admin')
  RETURNING id_persona
)
INSERT INTO USUARIO (id_persona, username, password_hash, id_rol, estado, fecha_creacion, fecha_modificacion, usuario_creacion)
SELECT np.id_persona, 'admin',
       'pbkdf2:sha256:1000000$HuellaVetAdminSeed$7d6d4287e938598bbb3f8d863f2f5ea224d718568eac00cb75af8acfcfeb73c5',
       r.id_rol, 'activo', CURRENT_TIMESTAMP, NULL, NULL
FROM nueva_persona np
CROSS JOIN ROL r
WHERE r.nombre_rol = 'Administrador'
  AND NOT EXISTS (SELECT 1 FROM USUARIO WHERE username = 'admin');

COMMIT;
