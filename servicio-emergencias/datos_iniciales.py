import hashlib
from datetime import datetime
from modelos_db import EmergenciaDB, UsuarioDB


def cifrar_clave(clave: str) -> str:
    return hashlib.sha256(clave.encode("utf-8")).hexdigest()


def cargar_datos_emergencias(db):
    """Carga usuario institucional y emergencias base si la BD está vacía."""
    if not db.query(UsuarioDB).first():
        db.add(
            UsuarioDB(
                nombre="Coordinación CMGRD",
                entidad="Alcaldía de Ocaña",
                correo="gestion.riesgo@ocana.gov.co",
                clave=cifrar_clave("sentir2026"),
            )
        )
        db.commit()

    if not db.query(EmergenciaDB).first():
        emergencias = [
            EmergenciaDB(
                nombre="Huracán Melissa",
                tipo="huracan",
                municipio="Ocaña",
                descripcion="Vientos fuertes y lluvias que afectan varios barrios del casco urbano",
                fecha_inicio=datetime(2026, 9, 20),
                activa=True,
                zonas_monitoreadas=15,
                personas_registradas=3500,
            ),
            EmergenciaDB(
                nombre="Inundación Río Tejo",
                tipo="inundacion",
                municipio="Ocaña",
                descripcion="Desbordamiento del río Tejo por lluvias continuas",
                fecha_inicio=datetime(2026, 9, 18),
                activa=True,
                zonas_monitoreadas=6,
                personas_registradas=400,
            ),
            EmergenciaDB(
                nombre="Deslizamiento La Esperanza",
                tipo="deslizamiento",
                municipio="Ocaña",
                descripcion="Deslizamiento de tierra que bloquea la vía y afecta viviendas",
                fecha_inicio=datetime(2026, 9, 15),
                activa=True,
                zonas_monitoreadas=3,
                personas_registradas=60,
            ),
            EmergenciaDB(
                nombre="Incendio forestal Cerro Tamaco",
                tipo="incendio",
                municipio="Ocaña",
                descripcion="Incendio de cobertura vegetal en el cerro",
                fecha_inicio=datetime(2026, 9, 12),
                activa=True,
                zonas_monitoreadas=2,
                personas_registradas=30,
            ),
            EmergenciaDB(
                nombre="Sismo Zona Norte",
                tipo="sismo",
                municipio="Ocaña",
                descripcion="Sismo de baja magnitud con daños menores",
                fecha_inicio=datetime(2026, 8, 30),
                activa=False,
                zonas_monitoreadas=4,
                personas_registradas=120,
            ),
        ]
        db.add_all(emergencias)
        db.commit()
