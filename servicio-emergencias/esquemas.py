from typing import Optional
from pydantic import BaseModel, Field


class LoginEntrada(BaseModel):
    correo: str
    clave: str


class LoginRespuesta(BaseModel):
    token: str
    nombre: str
    entidad: str


class InicioRespuesta(BaseModel):
    nombre: str
    entidad: str
    emergenciasActivas: int
    reportesGenerados: int


class EmergenciaEntrada(BaseModel):
    nombre: str
    tipo: str
    descripcion: str = ""
    municipio: str = "Ocaña"
    direccion: str = ""
    latitud: float
    longitud: float
    personasAfectadas: int = 0
    heridos: int = 0
    desaparecidos: int = 0
    fallecidos: int = 0


class EmergenciaActualizarCompleta(BaseModel):
    nombre: str = Field(..., min_length=1, max_length=100)
    tipo: str
    descripcion: str = ""
    municipio: str = "Ocaña"
    activa: bool = True
    zonasMonitoreadas: int = Field(1, ge=1)
    personasRegistradas: int = Field(1, ge=1)
    direccion: Optional[str] = None
    latitud: Optional[float] = Field(None, ge=-90, le=90)
    longitud: Optional[float] = Field(None, ge=-180, le=180)


class EmergenciaActualizarParcial(BaseModel):
    nombre: Optional[str] = Field(None, min_length=1, max_length=100)
    tipo: Optional[str] = None
    descripcion: Optional[str] = None
    municipio: Optional[str] = None
    activa: Optional[bool] = None
    zonasMonitoreadas: Optional[int] = Field(None, ge=1)
    personasRegistradas: Optional[int] = Field(None, ge=1)


class EmergenciaItemRespuesta(BaseModel):
    id: int
    nombre: str
    tipo: str
    descripcion: str
    municipio: str
    fechaInicio: str
    gravedad: str
    motivo: str
    zonasAfectadas: int
    personasAfectadas: int


class UbicacionDto(BaseModel):
    latitud: float
    longitud: float
    direccion: str
    municipio: str


class ZonaItemRespuesta(BaseModel):
    id: int
    emergenciaId: int
    emergencia: str
    nombre: str
    latitud: float
    longitud: float
    gravedad: str
    motivo: str
    personasAfectadas: int


class UbicacionEmergenciaRespuesta(BaseModel):
    idEmergencia: int
    nombre: str
    tipo: str
    gravedad: str
    fechaInicio: str
    ubicacion: UbicacionDto
    zonas: list[ZonaItemRespuesta]


class ResumenRespuesta(BaseModel):
    id: int
    nombre: str
    tipo: str
    fechaInicio: str
    gravedad: str
    motivos: list[str]
    zonasAfectadas: int
    zonasMonitoreadas: int
    personasAfectadas: int
    personasRegistradas: int
    recursosDisponibles: int
    recursosRequeridos: int
    porcentajeRecursos: int
    actualizado: str


class ZonaDetalleRespuesta(BaseModel):
    id: int
    emergenciaId: int
    emergencia: str
    nombre: str
    latitud: float
    longitud: float
    gravedad: str
    motivos: list[str]
    personasAfectadas: int
    heridos: int
    desaparecidos: int
    fallecidos: int
    viviendasAfectadas: int
    recursosDisponibles: int
    recursosRequeridos: int
    necesidades: list[str]
    actualizado: str


class ReporteEntrada(BaseModel):
    emergenciaId: int
    tipo: str = "Reporte de situación actual"
    formato: str = "PDF"
    incluirZonas: bool = True


class ReporteItemRespuesta(BaseModel):
    id: int
    emergenciaId: int
    nombre: str
    tipo: str
    formato: str
    fecha: str
