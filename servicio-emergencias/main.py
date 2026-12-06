# Microservicio SOA: Servicio de Emergencias, Autoridad y Reportes - SENTIR
# Ejecución local: uvicorn main:app --reload --host 0.0.0.0 --port 8000
# Swagger UI: http://localhost:8000/docs

import os
import secrets
from datetime import datetime
from typing import Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

import cliente_ubicacion
from database import Base, SessionLocal, engine, get_db
from datos_iniciales import cargar_datos_emergencias, cifrar_clave
from esquemas import (
    EmergenciaActualizarCompleta,
    EmergenciaActualizarParcial,
    EmergenciaEntrada,
    EmergenciaItemRespuesta,
    InicioRespuesta,
    LoginEntrada,
    LoginRespuesta,
    ReporteEntrada,
    ReporteItemRespuesta,
    ResumenRespuesta,
    UbicacionDto,
    UbicacionEmergenciaRespuesta,
    ZonaDetalleRespuesta,
    ZonaItemRespuesta,
)
from generar_archivo import crear_csv_en_memoria, crear_pdf_en_memoria
from gravedad import CRITERIOS, NIVELES, REGLA, consolidar_gravedad_emergencia, motivo_corto, porcentaje_recursos
from modelos_db import EmergenciaDB, ReporteDB, UsuarioDB

app = FastAPI(
    title="SENTIR SOA - Servicio de Emergencias y Autoridad",
    description=(
        "API principal consumida por la aplicación móvil SENTIR (Autoridad / Organización). "
        "Orquesta el ciclo de vida de emergencias, autenticación, reportes y consulta al "
        "microservicio de Ubicación y Zonas mediante contratos REST/JSON."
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

TIPOS_VALIDOS = ["huracan", "inundacion", "deslizamiento", "incendio", "sismo", "otro"]
MESES = ["ene.", "feb.", "mar.", "abr.", "may.", "jun.", "jul.", "ago.", "sep.", "oct.", "nov.", "dic."]


def inicializar_bd():
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        cargar_datos_emergencias(db)


inicializar_bd()


# ---------------- Autenticación ----------------


def usuario_actual(authorization: Optional[str] = Header(None), db: Session = Depends(get_db)) -> UsuarioDB:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Debes iniciar sesión")
    token = authorization.replace("Bearer ", "", 1).strip()
    usuario = db.query(UsuarioDB).filter(UsuarioDB.token == token).first()
    if not usuario:
        raise HTTPException(status_code=401, detail="La sesión no es válida, vuelve a ingresar")
    return usuario


@app.post("/auth/login", response_model=LoginRespuesta, tags=["Autenticación"])
def login(datos: LoginEntrada, db: Session = Depends(get_db)):
    usuario = db.query(UsuarioDB).filter(UsuarioDB.correo == datos.correo.strip().lower()).first()
    if not usuario or usuario.clave != cifrar_clave(datos.clave):
        raise HTTPException(status_code=401, detail="Correo o contraseña incorrectos")
    usuario.token = secrets.token_hex(24)
    db.commit()
    return LoginRespuesta(token=usuario.token, nombre=usuario.nombre, entidad=usuario.entidad)


# ---------------- Funciones de apoyo ----------------


def fecha_texto(f: datetime, con_hora: bool = False) -> str:
    texto = f"{f.day} {MESES[f.month - 1]} {f.year}"
    if con_hora:
        texto += f", {f.strftime('%H:%M')}"
    return texto


def buscar_emergencia(db: Session, emergencia_id: int) -> EmergenciaDB:
    e = db.query(EmergenciaDB).filter(EmergenciaDB.id == emergencia_id).first()
    if not e:
        raise HTTPException(status_code=404, detail="La emergencia no existe")
    return e


def reporte_a_respuesta(r: ReporteDB) -> ReporteItemRespuesta:
    return ReporteItemRespuesta(
        id=r.id,
        emergenciaId=r.emergencia_id,
        nombre=f"Reporte - {r.emergencia.nombre}",
        tipo=r.tipo,
        formato=r.formato,
        fecha=fecha_texto(r.fecha, con_hora=True),
    )


def construir_emergencia_item(e: EmergenciaDB, zonas: list[dict]) -> EmergenciaItemRespuesta:
    nivel, motivos = consolidar_gravedad_emergencia(zonas)
    return EmergenciaItemRespuesta(
        id=e.id,
        nombre=e.nombre,
        tipo=e.tipo,
        descripcion=e.descripcion or "",
        municipio=e.municipio,
        fechaInicio=fecha_texto(e.fecha_inicio),
        gravedad=nivel,
        motivo=motivo_corto(nivel, motivos),
        zonasAfectadas=len(zonas),
        personasAfectadas=sum(z.get("personasAfectadas", 0) for z in zonas),
    )


# ---------------- Estado SOA e Inicio ----------------


@app.get("/", tags=["Estado"])
@app.get("/health", tags=["Estado"])
def health(db: Session = Depends(get_db)):
    estado_ubicacion = cliente_ubicacion.verificar_salud_ubicacion()
    return {
        "servicio": "servicio-emergencias",
        "estado": "activo",
        "emergenciasActivas": db.query(EmergenciaDB).filter(EmergenciaDB.activa == True).count(),
        "dependencias": {
            "servicioUbicacionUrl": cliente_ubicacion.UBICACION_SERVICE_URL,
            "servicioUbicacion": estado_ubicacion,
        },
    }


@app.get("/visor", response_class=HTMLResponse, tags=["Visor Web"])
def visor_web():
    ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "visor.html")
    with open(ruta, "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())


@app.get("/inicio", response_model=InicioRespuesta, tags=["Inicio"])
def inicio(usuario: UsuarioDB = Depends(usuario_actual), db: Session = Depends(get_db)):
    return InicioRespuesta(
        nombre=usuario.nombre,
        entidad=usuario.entidad,
        emergenciasActivas=db.query(EmergenciaDB).filter(EmergenciaDB.activa == True).count(),
        reportesGenerados=db.query(ReporteDB).count(),
    )


# ---------------- Emergencias (CRUD + Orquestación SOA) ----------------


@app.get("/emergencias", response_model=list[EmergenciaItemRespuesta], tags=["Emergencias"])
def listar_emergencias(
    gravedad: Optional[str] = None,
    buscar: Optional[str] = None,
    usuario: UsuarioDB = Depends(usuario_actual),
    db: Session = Depends(get_db),
):
    consulta = db.query(EmergenciaDB).filter(EmergenciaDB.activa == True)
    if buscar:
        consulta = consulta.filter(EmergenciaDB.nombre.ilike(f"%{buscar.strip()}%"))

    emergencias = consulta.all()
    if not emergencias:
        return []

    # Comunicación inter-servicio: solicita zonas de las emergencias activas al servicio-ubicacion
    zonas = cliente_ubicacion.listar_zonas(emergencia_ids=[e.id for e in emergencias])
    zonas_por_emergencia: dict[int, list[dict]] = {}
    for z in zonas:
        zonas_por_emergencia.setdefault(z["emergenciaId"], []).append(z)

    lista: list[EmergenciaItemRespuesta] = []
    for e in emergencias:
        item = construir_emergencia_item(e, zonas_por_emergencia.get(e.id, []))
        if gravedad and gravedad.lower() != item.gravedad:
            continue
        lista.append(item)

    lista.sort(key=lambda x: (NIVELES[x.gravedad], x.personasAfectadas), reverse=True)
    return lista


@app.post("/emergencias", status_code=201, response_model=EmergenciaItemRespuesta, tags=["Emergencias"])
def registrar_emergencia(
    datos: EmergenciaEntrada,
    usuario: UsuarioDB = Depends(usuario_actual),
    db: Session = Depends(get_db),
):
    if not datos.nombre.strip():
        raise HTTPException(status_code=400, detail="El nombre de la emergencia es obligatorio")
    if datos.tipo not in TIPOS_VALIDOS:
        raise HTTPException(status_code=400, detail=f"El tipo debe ser uno de: {', '.join(TIPOS_VALIDOS)}")
    if not (-90 <= datos.latitud <= 90) or not (-180 <= datos.longitud <= 180):
        raise HTTPException(status_code=400, detail="La ubicación no es válida")
    if min(datos.personasAfectadas, datos.heridos, datos.desaparecidos, datos.fallecidos) < 0:
        raise HTTPException(status_code=400, detail="Los números de personas no pueden ser negativos")

    municipio = datos.municipio.strip() or "Ocaña"
    e = EmergenciaDB(
        nombre=datos.nombre.strip(),
        tipo=datos.tipo,
        descripcion=datos.descripcion.strip(),
        municipio=municipio,
        fecha_inicio=datetime.now(),
        activa=True,
        zonas_monitoreadas=1,
        personas_registradas=max(datos.personasAfectadas, 1),
    )
    db.add(e)
    db.commit()
    db.refresh(e)

    # Comunicación inter-servicio: registra coordenadas y zona inicial en servicio-ubicacion.
    # Si falla el servicio remoto, compensa eliminando la emergencia recién creada.
    try:
        ubicacion_resp = cliente_ubicacion.registrar_ubicacion(
            emergencia_id=e.id,
            latitud=datos.latitud,
            longitud=datos.longitud,
            direccion=datos.direccion.strip(),
            municipio=municipio,
            personas_afectadas=datos.personasAfectadas,
            heridos=datos.heridos,
            desaparecidos=datos.desaparecidos,
            fallecidos=datos.fallecidos,
        )
    except HTTPException:
        db.delete(e)
        db.commit()
        raise

    return construir_emergencia_item(e, ubicacion_resp.get("zonas", []))


@app.get("/emergencias/{emergencia_id}/ubicacion", response_model=UbicacionEmergenciaRespuesta, tags=["Emergencias"])
def ubicacion_emergencia(
    emergencia_id: int,
    usuario: UsuarioDB = Depends(usuario_actual),
    db: Session = Depends(get_db),
):
    e = buscar_emergencia(db, emergencia_id)
    # Comunicación inter-servicio: obtiene ubicación y zonas desde servicio-ubicacion
    data = cliente_ubicacion.obtener_ubicacion_emergencia(emergencia_id)
    zonas_raw = data.get("zonas", [])
    nivel, _ = consolidar_gravedad_emergencia(zonas_raw)

    zonas_respuesta = [
        ZonaItemRespuesta(
            id=z["id"],
            emergenciaId=z["emergenciaId"],
            emergencia=e.nombre,
            nombre=z["nombre"],
            latitud=z["latitud"],
            longitud=z["longitud"],
            gravedad=z["gravedad"],
            motivo=z["motivo"],
            personasAfectadas=z["personasAfectadas"],
        )
        for z in zonas_raw
    ]

    ub = data["ubicacion"]
    return UbicacionEmergenciaRespuesta(
        idEmergencia=e.id,
        nombre=e.nombre,
        tipo=e.tipo,
        gravedad=nivel,
        fechaInicio=fecha_texto(e.fecha_inicio),
        ubicacion=UbicacionDto(
            latitud=ub["latitud"],
            longitud=ub["longitud"],
            direccion=ub.get("direccion", ""),
            municipio=ub.get("municipio", e.municipio),
        ),
        zonas=zonas_respuesta,
    )


@app.get("/emergencias/{emergencia_id}/resumen", response_model=ResumenRespuesta, tags=["Emergencias"])
def resumen_emergencia(
    emergencia_id: int,
    usuario: UsuarioDB = Depends(usuario_actual),
    db: Session = Depends(get_db),
):
    e = buscar_emergencia(db, emergencia_id)
    zonas = cliente_ubicacion.listar_zonas(emergencia_id=emergencia_id)
    nivel, motivos = consolidar_gravedad_emergencia(zonas)
    disponibles = sum(z.get("recursosDisponibles", 0) for z in zonas)
    requeridos = sum(z.get("recursosRequeridos", 0) for z in zonas)
    ultima_hora = zonas[0].get("actualizadoHora") if zonas else datetime.now().strftime("%H:%M")

    return ResumenRespuesta(
        id=e.id,
        nombre=e.nombre,
        tipo=e.tipo,
        fechaInicio=fecha_texto(e.fecha_inicio),
        gravedad=nivel,
        motivos=motivos,
        zonasAfectadas=len(zonas),
        zonasMonitoreadas=e.zonas_monitoreadas,
        personasAfectadas=sum(z.get("personasAfectadas", 0) for z in zonas),
        personasRegistradas=e.personas_registradas,
        recursosDisponibles=disponibles,
        recursosRequeridos=requeridos,
        porcentajeRecursos=porcentaje_recursos(disponibles, requeridos),
        actualizado=ultima_hora or datetime.now().strftime("%H:%M"),
    )


@app.put("/emergencias/{emergencia_id}", response_model=EmergenciaItemRespuesta, tags=["Emergencias"])
def actualizar_emergencia_completa(
    emergencia_id: int,
    datos: EmergenciaActualizarCompleta,
    usuario: UsuarioDB = Depends(usuario_actual),
    db: Session = Depends(get_db),
):
    e = buscar_emergencia(db, emergencia_id)
    if datos.tipo not in TIPOS_VALIDOS:
        raise HTTPException(status_code=400, detail=f"El tipo debe ser uno de: {', '.join(TIPOS_VALIDOS)}")

    e.nombre = datos.nombre.strip()
    e.tipo = datos.tipo
    e.descripcion = datos.descripcion.strip()
    e.municipio = datos.municipio.strip() or "Ocaña"
    e.activa = datos.activa
    e.zonas_monitoreadas = datos.zonasMonitoreadas
    e.personas_registradas = datos.personasRegistradas
    db.commit()
    db.refresh(e)

    if datos.latitud is not None and datos.longitud is not None:
        cliente_ubicacion.actualizar_ubicacion_emergencia(
            emergencia_id=e.id,
            latitud=datos.latitud,
            longitud=datos.longitud,
            direccion=(datos.direccion or "").strip(),
            municipio=e.municipio,
        )

    zonas = cliente_ubicacion.listar_zonas(emergencia_id=e.id)
    return construir_emergencia_item(e, zonas)


@app.patch("/emergencias/{emergencia_id}", response_model=EmergenciaItemRespuesta, tags=["Emergencias"])
def actualizar_emergencia_parcial(
    emergencia_id: int,
    datos: EmergenciaActualizarParcial,
    usuario: UsuarioDB = Depends(usuario_actual),
    db: Session = Depends(get_db),
):
    e = buscar_emergencia(db, emergencia_id)
    cambios = datos.model_dump(exclude_unset=True)
    if "tipo" in cambios and cambios["tipo"] not in TIPOS_VALIDOS:
        raise HTTPException(status_code=400, detail=f"El tipo debe ser uno de: {', '.join(TIPOS_VALIDOS)}")

    mapeo = {
        "nombre": "nombre",
        "tipo": "tipo",
        "descripcion": "descripcion",
        "municipio": "municipio",
        "activa": "activa",
        "zonasMonitoreadas": "zonas_monitoreadas",
        "personasRegistradas": "personas_registradas",
    }
    for campo_api, valor in cambios.items():
        if isinstance(valor, str):
            valor = valor.strip()
        setattr(e, mapeo[campo_api], valor)

    db.commit()
    db.refresh(e)
    zonas = cliente_ubicacion.listar_zonas(emergencia_id=e.id)
    return construir_emergencia_item(e, zonas)


@app.delete("/emergencias/{emergencia_id}", tags=["Emergencias"])
def eliminar_o_cerrar_emergencia(
    emergencia_id: int,
    permanente: bool = False,
    usuario: UsuarioDB = Depends(usuario_actual),
    db: Session = Depends(get_db),
):
    """Cierra la emergencia (activa=False) o la elimina permanentemente junto con su ubicación y zonas."""
    e = buscar_emergencia(db, emergencia_id)
    if not permanente:
        e.activa = False
        db.commit()
        return {"mensaje": "Emergencia cerrada correctamente", "id": emergencia_id, "activa": False}

    try:
        cliente_ubicacion.eliminar_ubicacion_emergencia(emergencia_id)
    except HTTPException as exc:
        if exc.status_code != 404:
            raise

    db.delete(e)
    db.commit()
    return {"mensaje": "Emergencia eliminada permanentemente", "id": emergencia_id}


# ---------------- Zonas (Fachada SOA hacia servicio-ubicacion) ----------------


@app.get("/zonas", response_model=list[ZonaItemRespuesta], tags=["Zonas"])
def listar_zonas(
    emergenciaId: Optional[int] = None,
    gravedad: Optional[str] = None,
    usuario: UsuarioDB = Depends(usuario_actual),
    db: Session = Depends(get_db),
):
    activas = db.query(EmergenciaDB).filter(EmergenciaDB.activa == True).all()
    nombres_por_id = {e.id: e.nombre for e in activas}

    if emergenciaId is not None:
        if emergenciaId not in nombres_por_id:
            e = db.query(EmergenciaDB).filter(EmergenciaDB.id == emergenciaId).first()
            if not e:
                return []
            nombres_por_id[e.id] = e.nombre
        zonas = cliente_ubicacion.listar_zonas(emergencia_id=emergenciaId, gravedad=gravedad)
    else:
        zonas = cliente_ubicacion.listar_zonas(emergencia_ids=list(nombres_por_id.keys()), gravedad=gravedad)

    return [
        ZonaItemRespuesta(
            id=z["id"],
            emergenciaId=z["emergenciaId"],
            emergencia=nombres_por_id.get(z["emergenciaId"], ""),
            nombre=z["nombre"],
            latitud=z["latitud"],
            longitud=z["longitud"],
            gravedad=z["gravedad"],
            motivo=z["motivo"],
            personasAfectadas=z["personasAfectadas"],
        )
        for z in zonas
    ]


@app.get("/zonas/{zona_id}", response_model=ZonaDetalleRespuesta, tags=["Zonas"])
def detalle_zona(
    zona_id: int,
    usuario: UsuarioDB = Depends(usuario_actual),
    db: Session = Depends(get_db),
):
    z = cliente_ubicacion.obtener_zona(zona_id)
    e = db.query(EmergenciaDB).filter(EmergenciaDB.id == z["emergenciaId"]).first()
    nombre_emergencia = e.nombre if e else "Emergencia"

    return ZonaDetalleRespuesta(
        id=z["id"],
        emergenciaId=z["emergenciaId"],
        emergencia=nombre_emergencia,
        nombre=z["nombre"],
        latitud=z["latitud"],
        longitud=z["longitud"],
        gravedad=z["gravedad"],
        motivos=z["motivos"],
        personasAfectadas=z["personasAfectadas"],
        heridos=z["heridos"],
        desaparecidos=z["desaparecidos"],
        fallecidos=z["fallecidos"],
        viviendasAfectadas=z["viviendasAfectadas"],
        recursosDisponibles=z["recursosDisponibles"],
        recursosRequeridos=z["recursosRequeridos"],
        necesidades=z["necesidades"],
        actualizado=z["actualizado"],
    )


# ---------------- Criterio de Gravedad ----------------


@app.get("/gravedad/criterios", tags=["Gravedad"])
def criterios_gravedad():
    return {"criterios": CRITERIOS, "regla": REGLA}


# ---------------- Reportes (Generación en memoria para Vercel) ----------------


@app.post("/reportes", status_code=201, response_model=ReporteItemRespuesta, tags=["Reportes"])
def generar_reporte(
    datos: ReporteEntrada,
    usuario: UsuarioDB = Depends(usuario_actual),
    db: Session = Depends(get_db),
):
    e = buscar_emergencia(db, datos.emergenciaId)
    formato = datos.formato.upper().strip()
    if formato not in ("PDF", "CSV"):
        raise HTTPException(status_code=400, detail="El formato debe ser PDF o CSV")

    reporte = ReporteDB(
        emergencia_id=e.id,
        usuario_id=usuario.id,
        tipo=datos.tipo.strip() or "Reporte de situación actual",
        formato=formato,
        incluir_zonas=datos.incluirZonas,
        fecha=datetime.now(),
    )
    db.add(reporte)
    db.commit()
    db.refresh(reporte)
    return reporte_a_respuesta(reporte)


@app.get("/reportes", response_model=list[ReporteItemRespuesta], tags=["Reportes"])
def listar_reportes(
    emergenciaId: Optional[int] = None,
    usuario: UsuarioDB = Depends(usuario_actual),
    db: Session = Depends(get_db),
):
    consulta = db.query(ReporteDB)
    if emergenciaId is not None:
        consulta = consulta.filter(ReporteDB.emergencia_id == emergenciaId)
    return [reporte_a_respuesta(r) for r in consulta.order_by(ReporteDB.fecha.desc()).all()]


@app.get("/reportes/{reporte_id}/archivo", tags=["Reportes"])
def descargar_reporte(
    reporte_id: int,
    usuario: UsuarioDB = Depends(usuario_actual),
    db: Session = Depends(get_db),
):
    r = db.query(ReporteDB).filter(ReporteDB.id == reporte_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="El reporte no existe")

    zonas = cliente_ubicacion.listar_zonas(emergencia_id=r.emergencia_id)
    if r.formato == "PDF":
        contenido = crear_pdf_en_memoria(r, r.emergencia, r.usuario, zonas)
        media_type = "application/pdf"
    else:
        contenido = crear_csv_en_memoria(r.emergencia, zonas)
        media_type = "text/csv; charset=utf-8"

    nombre_archivo = f"reporte_{r.emergencia.nombre.replace(' ', '_')}_{r.id}.{r.formato.lower()}"
    return Response(
        content=contenido,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{nombre_archivo}"'},
    )
