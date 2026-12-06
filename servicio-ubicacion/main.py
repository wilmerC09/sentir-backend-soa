# Microservicio SOA: Servicio de Ubicación y Zonas Geográficas - SENTIR
# Ejecución local: uvicorn main:app --reload --host 0.0.0.0 --port 8001
# Swagger UI: http://localhost:8001/docs

from datetime import datetime
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from database import Base, SessionLocal, engine, get_db
from datos_iniciales import cargar_datos_ubicacion
from esquemas import (
    UbicacionActualizarEntrada,
    UbicacionBase,
    UbicacionConZonasRespuesta,
    UbicacionRegistrarEntrada,
    ZonaActualizarEntrada,
    ZonaCompletaInterna,
    ZonaCortaRespuesta,
    ZonaCrearEntrada,
)
from gravedad import NIVELES, gravedad_zona, motivo_corto
from modelos_db import UbicacionEmergenciaDB, ZonaDB

app = FastAPI(
    title="SENTIR SOA - Servicio de Ubicación y Zonas",
    description=(
        "Microservicio encargado de georreferenciación de emergencias, gestión CRUD de zonas afectadas "
        "y cálculo de gravedad por zona."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def inicializar_bd():
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        cargar_datos_ubicacion(db)


inicializar_bd()


def hace_cuanto(fecha: datetime) -> str:
    minutos = max(0, int((datetime.now() - fecha).total_seconds() // 60))
    if minutos < 1:
        return "Hace un momento"
    if minutos < 60:
        return f"Hace {minutos} minutos" if minutos > 1 else "Hace 1 minuto"
    horas = minutos // 60
    if horas < 24:
        return f"Hace {horas} horas" if horas > 1 else "Hace 1 hora"
    dias = horas // 24
    return f"Hace {dias} días" if dias > 1 else "Hace 1 día"


def serializar_zona_corta(z: ZonaDB) -> ZonaCortaRespuesta:
    nivel, motivos = gravedad_zona(z)
    return ZonaCortaRespuesta(
        id=z.id,
        emergenciaId=z.emergencia_id,
        emergencia="",
        nombre=z.nombre,
        latitud=z.latitud,
        longitud=z.longitud,
        gravedad=nivel,
        motivo=motivo_corto(nivel, motivos),
        personasAfectadas=z.personas_afectadas,
    )


def serializar_zona_completa(z: ZonaDB) -> ZonaCompletaInterna:
    nivel, motivos = gravedad_zona(z)
    return ZonaCompletaInterna(
        id=z.id,
        emergenciaId=z.emergencia_id,
        emergencia="",
        nombre=z.nombre,
        latitud=z.latitud,
        longitud=z.longitud,
        gravedad=nivel,
        motivo=motivo_corto(nivel, motivos),
        motivos=motivos,
        personasAfectadas=z.personas_afectadas,
        heridos=z.heridos,
        desaparecidos=z.desaparecidos,
        fallecidos=z.fallecidos,
        viviendasAfectadas=z.viviendas_afectadas,
        recursosDisponibles=z.recursos_disponibles,
        recursosRequeridos=z.recursos_requeridos,
        necesidades=[n.strip() for n in (z.necesidades or "").split(",") if n.strip()],
        actualizado=hace_cuanto(z.actualizado),
        actualizadoHora=z.actualizado.strftime("%H:%M"),
    )


@app.get("/", tags=["Estado"])
@app.get("/health", tags=["Estado"])
def health(db: Session = Depends(get_db)):
    return {
        "servicio": "servicio-ubicacion",
        "estado": "activo",
        "ubicacionesRegistradas": db.query(UbicacionEmergenciaDB).count(),
        "zonasRegistradas": db.query(ZonaDB).count(),
    }


# ---------------- Ubicaciones por Emergencia ----------------


@app.post("/ubicaciones", status_code=201, response_model=UbicacionConZonasRespuesta, tags=["Ubicaciones"])
def registrar_ubicacion(datos: UbicacionRegistrarEntrada, db: Session = Depends(get_db)):
    """Registra la ubicación base de una emergencia y crea su zona inicial de reporte."""
    existente = (
        db.query(UbicacionEmergenciaDB)
        .filter(UbicacionEmergenciaDB.emergencia_id == datos.emergenciaId)
        .first()
    )
    if existente:
        raise HTTPException(status_code=409, detail="La emergencia ya tiene una ubicación registrada")

    ahora = datetime.now()
    ubicacion = UbicacionEmergenciaDB(
        emergencia_id=datos.emergenciaId,
        latitud=datos.latitud,
        longitud=datos.longitud,
        direccion=datos.direccion.strip(),
        municipio=datos.municipio.strip() or "Ocaña",
        actualizado=ahora,
    )
    zona_inicial = ZonaDB(
        emergencia_id=datos.emergenciaId,
        nombre=datos.direccion.strip() or "Punto del reporte",
        latitud=datos.latitud,
        longitud=datos.longitud,
        personas_afectadas=datos.personasAfectadas,
        heridos=datos.heridos,
        desaparecidos=datos.desaparecidos,
        fallecidos=datos.fallecidos,
        necesidades="",
        actualizado=ahora,
    )
    db.add(ubicacion)
    db.add(zona_inicial)
    db.commit()
    db.refresh(ubicacion)
    db.refresh(zona_inicial)

    return UbicacionConZonasRespuesta(
        emergenciaId=datos.emergenciaId,
        ubicacion=UbicacionBase(
            latitud=ubicacion.latitud,
            longitud=ubicacion.longitud,
            direccion=ubicacion.direccion or "",
            municipio=ubicacion.municipio,
        ),
        zonas=[serializar_zona_completa(zona_inicial)],
    )


@app.get("/ubicaciones/emergencia/{emergencia_id}", response_model=UbicacionConZonasRespuesta, tags=["Ubicaciones"])
def obtener_ubicacion_emergencia(emergencia_id: int, db: Session = Depends(get_db)):
    """Devuelve la ubicación principal y todas las zonas afectadas de una emergencia."""
    ubicacion = (
        db.query(UbicacionEmergenciaDB)
        .filter(UbicacionEmergenciaDB.emergencia_id == emergencia_id)
        .first()
    )
    if not ubicacion:
        raise HTTPException(status_code=404, detail="No existe ubicación registrada para esta emergencia")

    zonas = db.query(ZonaDB).filter(ZonaDB.emergencia_id == emergencia_id).all()
    zonas_serializadas = [serializar_zona_completa(z) for z in zonas]
    zonas_serializadas.sort(key=lambda z: (NIVELES[z.gravedad], z.personasAfectadas), reverse=True)

    return UbicacionConZonasRespuesta(
        emergenciaId=emergencia_id,
        ubicacion=UbicacionBase(
            latitud=ubicacion.latitud,
            longitud=ubicacion.longitud,
            direccion=ubicacion.direccion or "",
            municipio=ubicacion.municipio,
        ),
        zonas=zonas_serializadas,
    )


@app.put("/ubicaciones/emergencia/{emergencia_id}", response_model=UbicacionBase, tags=["Ubicaciones"])
def actualizar_ubicacion_emergencia(
    emergencia_id: int, datos: UbicacionActualizarEntrada, db: Session = Depends(get_db)
):
    ubicacion = (
        db.query(UbicacionEmergenciaDB)
        .filter(UbicacionEmergenciaDB.emergencia_id == emergencia_id)
        .first()
    )
    if not ubicacion:
        raise HTTPException(status_code=404, detail="No existe ubicación registrada para esta emergencia")

    ubicacion.latitud = datos.latitud
    ubicacion.longitud = datos.longitud
    ubicacion.direccion = datos.direccion.strip()
    ubicacion.municipio = datos.municipio.strip() or "Ocaña"
    ubicacion.actualizado = datetime.now()
    db.commit()
    db.refresh(ubicacion)

    return UbicacionBase(
        latitud=ubicacion.latitud,
        longitud=ubicacion.longitud,
        direccion=ubicacion.direccion or "",
        municipio=ubicacion.municipio,
    )


@app.delete("/ubicaciones/emergencia/{emergencia_id}", tags=["Ubicaciones"])
def eliminar_ubicacion_emergencia(emergencia_id: int, db: Session = Depends(get_db)):
    ubicacion = (
        db.query(UbicacionEmergenciaDB)
        .filter(UbicacionEmergenciaDB.emergencia_id == emergencia_id)
        .first()
    )
    if not ubicacion:
        raise HTTPException(status_code=404, detail="No existe ubicación registrada para esta emergencia")

    zonas_eliminadas = db.query(ZonaDB).filter(ZonaDB.emergencia_id == emergencia_id).delete()
    db.delete(ubicacion)
    db.commit()
    return {
        "mensaje": "Ubicación y zonas asociadas eliminadas",
        "emergenciaId": emergencia_id,
        "zonasEliminadas": zonas_eliminadas,
    }


# ---------------- CRUD de Zonas Afectadas ----------------


@app.get("/zonas", response_model=list[ZonaCompletaInterna], tags=["Zonas"])
def listar_zonas(
    emergenciaId: Optional[int] = None,
    gravedad: Optional[str] = None,
    emergenciaIds: Optional[str] = None,
    db: Session = Depends(get_db),
):
    consulta = db.query(ZonaDB)
    if emergenciaId is not None:
        consulta = consulta.filter(ZonaDB.emergencia_id == emergenciaId)
    elif emergenciaIds:
        try:
            ids = [int(x.strip()) for x in emergenciaIds.split(",") if x.strip()]
        except ValueError:
            raise HTTPException(status_code=400, detail="emergenciaIds debe contener enteros separados por coma")
        if ids:
            consulta = consulta.filter(ZonaDB.emergencia_id.in_(ids))
        else:
            return []

    resultado = [serializar_zona_completa(z) for z in consulta.all()]
    if gravedad:
        resultado = [z for z in resultado if z.gravedad == gravedad.lower()]
    resultado.sort(key=lambda z: (NIVELES[z.gravedad], z.personasAfectadas), reverse=True)
    return resultado


@app.get("/zonas/{zona_id}", response_model=ZonaCompletaInterna, tags=["Zonas"])
def obtener_zona(zona_id: int, db: Session = Depends(get_db)):
    z = db.query(ZonaDB).filter(ZonaDB.id == zona_id).first()
    if not z:
        raise HTTPException(status_code=404, detail="La zona no existe")
    return serializar_zona_completa(z)


@app.post("/zonas", status_code=201, response_model=ZonaCompletaInterna, tags=["Zonas"])
def crear_zona(datos: ZonaCrearEntrada, db: Session = Depends(get_db)):
    z = ZonaDB(
        emergencia_id=datos.emergenciaId,
        nombre=datos.nombre.strip(),
        latitud=datos.latitud,
        longitud=datos.longitud,
        personas_afectadas=datos.personasAfectadas,
        heridos=datos.heridos,
        desaparecidos=datos.desaparecidos,
        fallecidos=datos.fallecidos,
        viviendas_afectadas=datos.viviendasAfectadas,
        recursos_disponibles=datos.recursosDisponibles,
        recursos_requeridos=datos.recursosRequeridos,
        necesidades=datos.necesidades.strip(),
        actualizado=datetime.now(),
    )
    db.add(z)
    db.commit()
    db.refresh(z)
    return serializar_zona_completa(z)


@app.patch("/zonas/{zona_id}", response_model=ZonaCompletaInterna, tags=["Zonas"])
def actualizar_zona(zona_id: int, datos: ZonaActualizarEntrada, db: Session = Depends(get_db)):
    z = db.query(ZonaDB).filter(ZonaDB.id == zona_id).first()
    if not z:
        raise HTTPException(status_code=404, detail="La zona no existe")

    mapeo = {
        "nombre": "nombre",
        "latitud": "latitud",
        "longitud": "longitud",
        "personasAfectadas": "personas_afectadas",
        "heridos": "heridos",
        "desaparecidos": "desaparecidos",
        "fallecidos": "fallecidos",
        "viviendasAfectadas": "viviendas_afectadas",
        "recursosDisponibles": "recursos_disponibles",
        "recursosRequeridos": "recursos_requeridos",
        "necesidades": "necesidades",
    }
    cambios = datos.model_dump(exclude_unset=True)
    for campo_api, valor in cambios.items():
        if campo_api in ("nombre", "necesidades") and isinstance(valor, str):
            valor = valor.strip()
        setattr(z, mapeo[campo_api], valor)

    z.actualizado = datetime.now()
    db.commit()
    db.refresh(z)
    return serializar_zona_completa(z)


@app.delete("/zonas/{zona_id}", tags=["Zonas"])
def eliminar_zona(zona_id: int, db: Session = Depends(get_db)):
    z = db.query(ZonaDB).filter(ZonaDB.id == zona_id).first()
    if not z:
        raise HTTPException(status_code=404, detail="La zona no existe")
    db.delete(z)
    db.commit()
    return {"mensaje": "Zona eliminada correctamente", "id": zona_id}
