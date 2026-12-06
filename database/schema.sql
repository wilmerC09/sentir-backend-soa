-- ============================================================================
-- Script SQL para Supabase (PostgreSQL) - Proyecto SENTIR (Arquitectura SOA)
-- ============================================================================
-- Ejecutar este script en el SQL Editor de Supabase para crear todas las
-- tablas de ambos servicios y poblar los datos iniciales de prueba.
-- ============================================================================

-- 1. Tablas del Servicio de Emergencias (servicio-emergencias)
CREATE TABLE IF NOT EXISTS usuarios (
    id SERIAL PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    entidad VARCHAR(100) NOT NULL,
    correo VARCHAR(100) UNIQUE NOT NULL,
    clave VARCHAR(64) NOT NULL,
    token VARCHAR(64)
);

CREATE TABLE IF NOT EXISTS emergencias (
    id SERIAL PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    tipo VARCHAR(30) NOT NULL,
    descripcion VARCHAR(300) DEFAULT '',
    municipio VARCHAR(60) NOT NULL DEFAULT 'Ocaña',
    fecha_inicio TIMESTAMP NOT NULL DEFAULT NOW(),
    activa BOOLEAN NOT NULL DEFAULT TRUE,
    zonas_monitoreadas INTEGER NOT NULL DEFAULT 1,
    personas_registradas INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS reportes (
    id SERIAL PRIMARY KEY,
    emergencia_id INTEGER NOT NULL REFERENCES emergencias(id) ON DELETE CASCADE,
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    tipo VARCHAR(60) NOT NULL,
    formato VARCHAR(10) NOT NULL,
    incluir_zonas BOOLEAN NOT NULL DEFAULT TRUE,
    fecha TIMESTAMP NOT NULL DEFAULT NOW()
);

-- 2. Tablas del Servicio de Ubicación y Zonas (servicio-ubicacion)
CREATE TABLE IF NOT EXISTS ubicaciones_emergencia (
    id SERIAL PRIMARY KEY,
    emergencia_id INTEGER UNIQUE NOT NULL,
    latitud DOUBLE PRECISION NOT NULL,
    longitud DOUBLE PRECISION NOT NULL,
    direccion VARCHAR(150) DEFAULT '',
    municipio VARCHAR(60) NOT NULL DEFAULT 'Ocaña',
    actualizado TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS zonas (
    id SERIAL PRIMARY KEY,
    emergencia_id INTEGER NOT NULL,
    nombre VARCHAR(100) NOT NULL,
    latitud DOUBLE PRECISION NOT NULL,
    longitud DOUBLE PRECISION NOT NULL,
    personas_afectadas INTEGER NOT NULL DEFAULT 0,
    heridos INTEGER NOT NULL DEFAULT 0,
    desaparecidos INTEGER NOT NULL DEFAULT 0,
    fallecidos INTEGER NOT NULL DEFAULT 0,
    viviendas_afectadas INTEGER NOT NULL DEFAULT 0,
    recursos_disponibles INTEGER NOT NULL DEFAULT 0,
    recursos_requeridos INTEGER NOT NULL DEFAULT 0,
    necesidades VARCHAR(200) DEFAULT '',
    actualizado TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Índices para consultas frecuentes
CREATE INDEX IF NOT EXISTS idx_emergencias_activa ON emergencias(activa);
CREATE INDEX IF NOT EXISTS idx_ubicaciones_emergencia_id ON ubicaciones_emergencia(emergencia_id);
CREATE INDEX IF NOT EXISTS idx_zonas_emergencia_id ON zonas(emergencia_id);
CREATE INDEX IF NOT EXISTS idx_reportes_emergencia_id ON reportes(emergencia_id);

-- ============================================================================
-- Datos iniciales de prueba (idempotente)
-- ============================================================================

-- Usuario institucional de prueba: gestion.riesgo@ocana.gov.co / sentir2026
-- Hash SHA-256 de 'sentir2026':
INSERT INTO usuarios (id, nombre, entidad, correo, clave)
VALUES (
    1,
    'Coordinación CMGRD',
    'Alcaldía de Ocaña',
    'gestion.riesgo@ocana.gov.co',
    '2d352bc6c27237177512d4a8bca714583aef57889f07255cc70c4464c8cc1af1'
)
ON CONFLICT (correo) DO NOTHING;

-- Emergencias iniciales
INSERT INTO emergencias (id, nombre, tipo, descripcion, municipio, fecha_inicio, activa, zonas_monitoreadas, personas_registradas)
VALUES
    (1, 'Huracán Melissa', 'huracan', 'Vientos fuertes y lluvias que afectan varios barrios del casco urbano', 'Ocaña', '2026-09-20 00:00:00', TRUE, 15, 3500),
    (2, 'Inundación Río Tejo', 'inundacion', 'Desbordamiento del río Tejo por lluvias continuas', 'Ocaña', '2026-09-18 00:00:00', TRUE, 6, 400),
    (3, 'Deslizamiento La Esperanza', 'deslizamiento', 'Deslizamiento de tierra que bloquea la vía y afecta viviendas', 'Ocaña', '2026-09-15 00:00:00', TRUE, 3, 60),
    (4, 'Incendio forestal Cerro Tamaco', 'incendio', 'Incendio de cobertura vegetal en el cerro', 'Ocaña', '2026-09-12 00:00:00', TRUE, 2, 30),
    (5, 'Sismo Zona Norte', 'sismo', 'Sismo de baja magnitud con daños menores', 'Ocaña', '2026-08-30 00:00:00', FALSE, 4, 120)
ON CONFLICT (id) DO NOTHING;

-- Ubicaciones base por emergencia
INSERT INTO ubicaciones_emergencia (id, emergencia_id, latitud, longitud, direccion, municipio, actualizado)
VALUES
    (1, 1, 8.2400, -73.3560, 'Casco urbano', 'Ocaña', NOW()),
    (2, 2, 8.2370, -73.3465, 'Ribera del río Tejo', 'Ocaña', NOW()),
    (3, 3, 8.2602, -73.3391, 'Vereda La Esperanza', 'Ocaña', NOW()),
    (4, 4, 8.2189, -73.3702, 'Cerro Tamaco', 'Ocaña', NOW()),
    (5, 5, 8.2550, -73.3550, 'Zona norte', 'Ocaña', NOW())
ON CONFLICT (emergencia_id) DO NOTHING;

-- Zonas afectadas
INSERT INTO zonas (id, emergencia_id, nombre, latitud, longitud, personas_afectadas, heridos, desaparecidos, fallecidos, viviendas_afectadas, recursos_disponibles, recursos_requeridos, necesidades, actualizado)
VALUES
    (1,  1, 'La Vega',             8.2441, -73.3529, 482, 11, 3, 0, 126, 4, 10, 'Vehículos,Agua,Alimentos', NOW() - INTERVAL '15 minutes'),
    (2,  1, 'El Carmen',           8.2365, -73.3610, 230,  4, 0, 0,  58, 6,  8, 'Agua,Medicamentos',        NOW() - INTERVAL '25 minutes'),
    (3,  1, 'San Francisco',       8.2310, -73.3505,  75,  0, 0, 0,  20, 7, 10, 'Alimentos,Cobijas',        NOW() - INTERVAL '40 minutes'),
    (4,  1, 'Cristo Rey',          8.2482, -73.3620,  40,  2, 0, 0,   9, 9, 10, 'Medicamentos',             NOW() - INTERVAL '60 minutes'),
    (5,  1, 'Útica',               8.2255, -73.3570,  14,  0, 0, 0,   3, 5,  5, 'Agua',                     NOW() - INTERVAL '90 minutes'),
    (6,  2, 'La Primavera',        8.2398, -73.3478,  64,  0, 0, 0,  17, 5,  8, 'Bombas de agua,Alimentos', NOW() - INTERVAL '30 minutes'),
    (7,  2, 'La Ondina',           8.2337, -73.3452,  30,  0, 0, 0,   8, 4,  4, 'Cobijas',                  NOW() - INTERVAL '120 minutes'),
    (8,  3, 'Vereda La Esperanza', 8.2602, -73.3391,  18,  2, 0, 0,   5, 3,  3, 'Maquinaria,Carpas',        NOW() - INTERVAL '45 minutes'),
    (9,  4, 'Cerro Tamaco',        8.2189, -73.3702,  12,  0, 0, 0,   0, 4,  4, 'Agua',                     NOW() - INTERVAL '180 minutes'),
    (10, 5, 'Barrio Norte',        8.2550, -73.3550,  25,  1, 0, 0,   6, 5,  5, 'Carpas',                   NOW() - INTERVAL '3000 minutes')
ON CONFLICT (id) DO NOTHING;

-- Sincronizar secuencias SERIAL para evitar conflictos en nuevos INSERT
SELECT setval(pg_get_serial_sequence('usuarios', 'id'), COALESCE((SELECT MAX(id) FROM usuarios), 1));
SELECT setval(pg_get_serial_sequence('emergencias', 'id'), COALESCE((SELECT MAX(id) FROM emergencias), 1));
SELECT setval(pg_get_serial_sequence('reportes', 'id'), COALESCE((SELECT MAX(id) FROM reportes), 1));
SELECT setval(pg_get_serial_sequence('ubicaciones_emergencia', 'id'), COALESCE((SELECT MAX(id) FROM ubicaciones_emergencia), 1));
SELECT setval(pg_get_serial_sequence('zonas', 'id'), COALESCE((SELECT MAX(id) FROM zonas), 1));
