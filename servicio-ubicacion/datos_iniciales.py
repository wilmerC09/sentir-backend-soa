from datetime import datetime, timedelta
from modelos_db import UbicacionEmergenciaDB, ZonaDB


def cargar_datos_ubicacion(db):
    """Carga datos semilla solo si no existen registros aún."""
    if db.query(UbicacionEmergenciaDB).first():
        return

    ahora = datetime.now()

    ubicaciones = [
        UbicacionEmergenciaDB(emergencia_id=1, latitud=8.2400, longitud=-73.3560, direccion="Casco urbano", municipio="Ocaña", actualizado=ahora),
        UbicacionEmergenciaDB(emergencia_id=2, latitud=8.2370, longitud=-73.3465, direccion="Ribera del río Tejo", municipio="Ocaña", actualizado=ahora),
        UbicacionEmergenciaDB(emergencia_id=3, latitud=8.2602, longitud=-73.3391, direccion="Vereda La Esperanza", municipio="Ocaña", actualizado=ahora),
        UbicacionEmergenciaDB(emergencia_id=4, latitud=8.2189, longitud=-73.3702, direccion="Cerro Tamaco", municipio="Ocaña", actualizado=ahora),
        UbicacionEmergenciaDB(emergencia_id=5, latitud=8.2550, longitud=-73.3550, direccion="Zona norte", municipio="Ocaña", actualizado=ahora),
    ]
    db.add_all(ubicaciones)

    zonas = [
        (1, "La Vega", 8.2441, -73.3529, 482, 11, 3, 0, 126, 4, 10, "Vehículos,Agua,Alimentos", 15),
        (1, "El Carmen", 8.2365, -73.3610, 230, 4, 0, 0, 58, 6, 8, "Agua,Medicamentos", 25),
        (1, "San Francisco", 8.2310, -73.3505, 75, 0, 0, 0, 20, 7, 10, "Alimentos,Cobijas", 40),
        (1, "Cristo Rey", 8.2482, -73.3620, 40, 2, 0, 0, 9, 9, 10, "Medicamentos", 60),
        (1, "Útica", 8.2255, -73.3570, 14, 0, 0, 0, 3, 5, 5, "Agua", 90),
        (2, "La Primavera", 8.2398, -73.3478, 64, 0, 0, 0, 17, 5, 8, "Bombas de agua,Alimentos", 30),
        (2, "La Ondina", 8.2337, -73.3452, 30, 0, 0, 0, 8, 4, 4, "Cobijas", 120),
        (3, "Vereda La Esperanza", 8.2602, -73.3391, 18, 2, 0, 0, 5, 3, 3, "Maquinaria,Carpas", 45),
        (4, "Cerro Tamaco", 8.2189, -73.3702, 12, 0, 0, 0, 0, 4, 4, "Agua", 180),
        (5, "Barrio Norte", 8.2550, -73.3550, 25, 1, 0, 0, 6, 5, 5, "Carpas", 3000),
    ]
    for e_id, nombre, lat, lon, per, her, des, fal, viv, rd, rr, nec, mins in zonas:
        db.add(
            ZonaDB(
                emergencia_id=e_id,
                nombre=nombre,
                latitud=lat,
                longitud=lon,
                personas_afectadas=per,
                heridos=her,
                desaparecidos=des,
                fallecidos=fal,
                viviendas_afectadas=viv,
                recursos_disponibles=rd,
                recursos_requeridos=rr,
                necesidades=nec,
                actualizado=ahora - timedelta(minutes=mins),
            )
        )
    db.commit()
