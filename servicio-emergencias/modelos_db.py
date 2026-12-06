from datetime import datetime
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import relationship
from database import Base


class UsuarioDB(Base):
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(100), nullable=False)
    entidad = Column(String(100), nullable=False)
    correo = Column(String(100), unique=True, index=True, nullable=False)
    clave = Column(String(64), nullable=False)
    token = Column(String(64), nullable=True, index=True)


class EmergenciaDB(Base):
    __tablename__ = "emergencias"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(100), nullable=False)
    tipo = Column(String(30), nullable=False)
    descripcion = Column(String(300), default="")
    municipio = Column(String(60), nullable=False, default="Ocaña")
    fecha_inicio = Column(DateTime, default=datetime.now, nullable=False)
    activa = Column(Boolean, default=True, nullable=False)
    zonas_monitoreadas = Column(Integer, default=1, nullable=False)
    personas_registradas = Column(Integer, default=1, nullable=False)


class ReporteDB(Base):
    __tablename__ = "reportes"

    id = Column(Integer, primary_key=True, index=True)
    emergencia_id = Column(Integer, ForeignKey("emergencias.id", ondelete="CASCADE"), nullable=False)
    usuario_id = Column(Integer, ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False)
    tipo = Column(String(60), nullable=False)
    formato = Column(String(10), nullable=False)
    incluir_zonas = Column(Boolean, default=True, nullable=False)
    fecha = Column(DateTime, default=datetime.now, nullable=False)

    emergencia = relationship("EmergenciaDB")
    usuario = relationship("UsuarioDB")
