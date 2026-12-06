from datetime import datetime
from sqlalchemy import Column, DateTime, Float, Integer, String
from database import Base


class UbicacionEmergenciaDB(Base):
    __tablename__ = "ubicaciones_emergencia"

    id = Column(Integer, primary_key=True, index=True)
    emergencia_id = Column(Integer, unique=True, index=True, nullable=False)
    latitud = Column(Float, nullable=False)
    longitud = Column(Float, nullable=False)
    direccion = Column(String(150), default="")
    municipio = Column(String(60), nullable=False, default="Ocaña")
    actualizado = Column(DateTime, default=datetime.now, nullable=False)


class ZonaDB(Base):
    __tablename__ = "zonas"

    id = Column(Integer, primary_key=True, index=True)
    emergencia_id = Column(Integer, index=True, nullable=False)
    nombre = Column(String(100), nullable=False)
    latitud = Column(Float, nullable=False)
    longitud = Column(Float, nullable=False)
    personas_afectadas = Column(Integer, default=0, nullable=False)
    heridos = Column(Integer, default=0, nullable=False)
    desaparecidos = Column(Integer, default=0, nullable=False)
    fallecidos = Column(Integer, default=0, nullable=False)
    viviendas_afectadas = Column(Integer, default=0, nullable=False)
    recursos_disponibles = Column(Integer, default=0, nullable=False)
    recursos_requeridos = Column(Integer, default=0, nullable=False)
    necesidades = Column(String(200), default="")
    actualizado = Column(DateTime, default=datetime.now, nullable=False)
