from typing import Optional
from pydantic import BaseModel, Field


class UbicacionBase(BaseModel):
    latitud: float = Field(..., ge=-90, le=90)
    longitud: float = Field(..., ge=-180, le=180)
    direccion: str = ""
    municipio: str = "Ocaña"


class UbicacionRegistrarEntrada(UbicacionBase):
    emergenciaId: int = Field(..., ge=1)
    personasAfectadas: int = Field(0, ge=0)
    heridos: int = Field(0, ge=0)
    desaparecidos: int = Field(0, ge=0)
    fallecidos: int = Field(0, ge=0)


class UbicacionActualizarEntrada(UbicacionBase):
    pass


class ZonaCrearEntrada(BaseModel):
    emergenciaId: int = Field(..., ge=1)
    nombre: str = Field(..., min_length=1, max_length=100)
    latitud: float = Field(..., ge=-90, le=90)
    longitud: float = Field(..., ge=-180, le=180)
    personasAfectadas: int = Field(0, ge=0)
    heridos: int = Field(0, ge=0)
    desaparecidos: int = Field(0, ge=0)
    fallecidos: int = Field(0, ge=0)
    viviendasAfectadas: int = Field(0, ge=0)
    recursosDisponibles: int = Field(0, ge=0)
    recursosRequeridos: int = Field(0, ge=0)
    necesidades: str = ""


class ZonaActualizarEntrada(BaseModel):
    nombre: Optional[str] = Field(None, min_length=1, max_length=100)
    latitud: Optional[float] = Field(None, ge=-90, le=90)
    longitud: Optional[float] = Field(None, ge=-180, le=180)
    personasAfectadas: Optional[int] = Field(None, ge=0)
    heridos: Optional[int] = Field(None, ge=0)
    desaparecidos: Optional[int] = Field(None, ge=0)
    fallecidos: Optional[int] = Field(None, ge=0)
    viviendasAfectadas: Optional[int] = Field(None, ge=0)
    recursosDisponibles: Optional[int] = Field(None, ge=0)
    recursosRequeridos: Optional[int] = Field(None, ge=0)
    necesidades: Optional[str] = None


class ZonaCortaRespuesta(BaseModel):
    id: int
    emergenciaId: int
    emergencia: str = ""
    nombre: str
    latitud: float
    longitud: float
    gravedad: str
    motivo: str
    personasAfectadas: int


class ZonaCompletaInterna(ZonaCortaRespuesta):
    motivos: list[str]
    heridos: int
    desaparecidos: int
    fallecidos: int
    viviendasAfectadas: int
    recursosDisponibles: int
    recursosRequeridos: int
    necesidades: list[str]
    actualizado: str
    actualizadoHora: str


class UbicacionConZonasRespuesta(BaseModel):
    emergenciaId: int
    ubicacion: UbicacionBase
    zonas: list[ZonaCompletaInterna]
