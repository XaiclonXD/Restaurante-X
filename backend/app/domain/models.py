"""Modelo de datos (documento maestro, sección 6.2, tabla 6).

Entidades del documento: PLATO, INSUMO, RECETA_INSUMO, VENTA_DIARIA, DÍA_CALENDARIO, CLIMA_DIARIO,
PREDICCIÓN, REGISTRO_CIERRE, VERSIÓN_MODELO.
Añadidas por los requerimientos: USUARIO (RF-12), EVENTO_LOCAL (RF-05) y AJUSTE_PLAN (RF-09).
"""
from datetime import date, datetime
from sqlalchemy import (JSON, Boolean, CheckConstraint, Date, DateTime, Float, ForeignKey, Integer, Numeric,
                        String, Text, UniqueConstraint, func)
from pgvector.sqlalchemy import Vector
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.db import Base


class Plato(Base):
    __tablename__ = "plato"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)          # "ejecutivo", "sopa"…
    nombre: Mapped[str] = mapped_column(String(120), unique=True)
    categoria: Mapped[str] = mapped_column(String(60))
    precio: Mapped[int] = mapped_column(Integer)                           # COP
    margen_k: Mapped[float] = mapped_column(Float, default=1.0)            # margen de seguridad (RF-07)
    activo: Mapped[bool] = mapped_column(Boolean, default=True)            # desactivar sin borrar (RF-01)
    receta: Mapped[list["RecetaInsumo"]] = relationship(back_populates="plato", cascade="all, delete-orphan")
    __table_args__ = (CheckConstraint("precio >= 0"), CheckConstraint("margen_k >= 0"))


class Insumo(Base):
    __tablename__ = "insumo"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    nombre: Mapped[str] = mapped_column(String(120), unique=True)
    unidad: Mapped[str] = mapped_column(String(10))                        # "kg", "und"
    grupo: Mapped[str] = mapped_column(String(60))                         # para agrupar la lista de compras


class RecetaInsumo(Base):
    """Cantidad de un insumo que lleva UNA porción de un plato."""
    __tablename__ = "receta_insumo"
    plato_id: Mapped[str] = mapped_column(ForeignKey("plato.id", ondelete="CASCADE"), primary_key=True)
    insumo_id: Mapped[str] = mapped_column(ForeignKey("insumo.id"), primary_key=True)
    cantidad: Mapped[float] = mapped_column(Numeric(10, 4))
    plato: Mapped[Plato] = relationship(back_populates="receta")
    insumo: Mapped[Insumo] = relationship()
    __table_args__ = (CheckConstraint("cantidad > 0"),)


class VentaDiaria(Base):
    """Variable que se predice: unidades vendidas de un plato en una fecha."""
    __tablename__ = "venta_diaria"
    fecha: Mapped[date] = mapped_column(Date, primary_key=True)
    plato_id: Mapped[str] = mapped_column(ForeignKey("plato.id"), primary_key=True)
    unidades: Mapped[int] = mapped_column(Integer)
    origen: Mapped[str] = mapped_column(String(20), default="pos")         # "pos" (real) | "sintetico"
    __table_args__ = (CheckConstraint("unidades >= 0"),)


class DiaCalendario(Base):
    __tablename__ = "dia_calendario"
    fecha: Mapped[date] = mapped_column(Date, primary_key=True)
    festivo: Mapped[str | None] = mapped_column(String(120))               # nombre del festivo o None
    periodo: Mapped[str] = mapped_column(String(20), default="clases")     # clases | parciales | vacaciones


class EventoLocal(Base):
    __tablename__ = "evento_local"
    id: Mapped[int] = mapped_column(primary_key=True)
    fecha: Mapped[date] = mapped_column(Date, index=True)
    nombre: Mapped[str] = mapped_column(String(160))
    efecto: Mapped[float] = mapped_column(Float)                           # -0.30 = baja 30 %
    creado_por: Mapped[str] = mapped_column(String(20), default="manual")  # "manual" | "asistente"
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ClimaDiario(Base):
    __tablename__ = "clima_diario"
    fecha: Mapped[date] = mapped_column(Date, primary_key=True)
    lluvia_mm: Mapped[float] = mapped_column(Float)
    temp_c: Mapped[float] = mapped_column(Float)
    origen: Mapped[str] = mapped_column(String(20), default="sintetico")   # "api" | "promedio" | "sintetico" (RNF-04)


class VersionModelo(Base):
    __tablename__ = "version_modelo"
    id: Mapped[int] = mapped_column(primary_key=True)
    algoritmo: Mapped[str] = mapped_column(String(60))
    entrenado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    entrenado_con_dias: Mapped[int] = mapped_column(Integer)
    metricas: Mapped[dict] = mapped_column(JSON)                           # MAE, RMSE, WAPE del modelo y del ingenuo
    activa: Mapped[bool] = mapped_column(Boolean, default=False)
    datos: Mapped[str] = mapped_column(String(20), default="sintetico")


class Prediccion(Base):
    """RNF-07: cada predicción guarda la versión del modelo que la generó."""
    __tablename__ = "prediccion"
    fecha: Mapped[date] = mapped_column(Date, primary_key=True)
    plato_id: Mapped[str] = mapped_column(ForeignKey("plato.id"), primary_key=True)
    version_id: Mapped[int] = mapped_column(ForeignKey("version_modelo.id"), primary_key=True)
    esperado: Mapped[float] = mapped_column(Float)
    bajo: Mapped[float] = mapped_column(Float)
    alto: Mapped[float] = mapped_column(Float)
    sugerido: Mapped[int] = mapped_column(Integer)
    razones: Mapped[list] = mapped_column(JSON, default=list)
    generada_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    es_respaldo: Mapped[bool] = mapped_column(Boolean, default=False)      # RNF-04: pronóstico ingenuo por falla


class RegistroCierre(Base):
    __tablename__ = "registro_cierre"
    fecha: Mapped[date] = mapped_column(Date, primary_key=True)
    plato_id: Mapped[str] = mapped_column(ForeignKey("plato.id"), primary_key=True)
    preparadas: Mapped[int] = mapped_column(Integer)
    vendidas: Mapped[int] = mapped_column(Integer)
    desechadas: Mapped[int] = mapped_column(Integer)
    agotado: Mapped[bool] = mapped_column(Boolean, default=False)
    nota: Mapped[str | None] = mapped_column(Text)                         # alimenta el RAG del asistente
    __table_args__ = (CheckConstraint("preparadas >= 0 AND vendidas >= 0 AND desechadas >= 0"),)


class AjustePlan(Base):
    """RF-09: ajuste manual al plan con su motivo."""
    __tablename__ = "ajuste_plan"
    fecha: Mapped[date] = mapped_column(Date, primary_key=True)
    plato_id: Mapped[str] = mapped_column(ForeignKey("plato.id"), primary_key=True)
    delta: Mapped[int] = mapped_column(Integer)
    motivo: Mapped[str] = mapped_column(Text, default="")
    usuario_id: Mapped[int | None] = mapped_column(ForeignKey("usuario.id"))
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Usuario(Base):
    """RF-12 y RNF-05: contraseña solo como hash."""
    __tablename__ = "usuario"
    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(120))
    correo: Mapped[str] = mapped_column(String(160), unique=True)
    rol: Mapped[str] = mapped_column(String(20))                           # "administrador" | "jefe_cocina"
    clave_hash: Mapped[str] = mapped_column(String(255))
    activo: Mapped[bool] = mapped_column(Boolean, default=True)
    __table_args__ = (CheckConstraint("rol IN ('administrador','jefe_cocina')"),)


class DocumentoChunk(Base):
    """Fragmento de texto no estructurado para el RAG del asistente (manual, recetas, notas de cierre).
    Los NÚMEROS del negocio no van aquí: salen de las herramientas SQL."""
    __tablename__ = "documento_chunk"
    id: Mapped[int] = mapped_column(primary_key=True)
    fuente: Mapped[str] = mapped_column(String(20))        # "manual" | "receta" | "nota_cierre"
    referencia: Mapped[str] = mapped_column(String(80))    # sección, plato_id o fecha
    contenido: Mapped[str] = mapped_column(Text)
    embedding = mapped_column(Vector(768))
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (UniqueConstraint("fuente", "referencia"),)
