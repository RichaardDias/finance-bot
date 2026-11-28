from enum import Enum
from pydantic import BaseModel, Field
from app.models.gasto import CategoriaGasto
from typing import Optional
from decimal import Decimal

class ExtraccionGasto(BaseModel):
    monto: Optional[Decimal] = Field(gt=0, description="Valor gasto em reais, como número positivo")
    categoria: CategoriaGasto = Field(description="La categoria del gasto")
    descripcion: str = Field(description="Breve descripcion de en que se gasto")

class TipoConsulta(str, Enum):
    """
    Qué tipo de pregunta está haciendo el usuario.
    - TOTAL_GENERAL: "¿cuánto gasté en total?"
    - POR_CATEGORIA: "¿cuánto gasté en comida?"  (necesita categoría específica)
    - DESGLOSE: "¿en qué gasté?" / "resumen de gastos"
    - DESGLOSE_CATEGORIA: "Desglosame cuanto gaste en salud" (detalle linea por linea)
    """
    TOTAL_GENERAL = "total_general"
    POR_CATEGORIA = "por_categoria"
    DESGLOSE = "desglose"
    DESGLOSE_CATEGORIA = "desglose_categoria"

class PeriodoConsulta(str, Enum):
    """
    Periodo de tiempo que el usuario quiere consultar. Groq va a extraer esto del texto libre y devolverlo como String
    """

    HOY = "hoy"
    AYER = "ayer"
    ESTA_SEMANA = "esta_semana"
    SEMANA_PASADA = "semana_pasada"
    MES_PASADO = "mes_pasado"
    ESTE_MES = "este_mes"

class ConsultaGasto(BaseModel):
    tipo: TipoConsulta
    categoria: Optional[CategoriaGasto] = None
    periodo: PeriodoConsulta = PeriodoConsulta.ESTE_MES
    dia_especifico: Optional[int] = Field(default=None, ge=1, le=31)


class ExtraccionGastoFijo(BaseModel):
    monto: Decimal = Field(gt=0, description="Valor a pagar mensalmente em reais")
    categoria: CategoriaGasto = Field(description="La categoria del pago fijo")
    descripcion: str = Field(description="Que es el pago fijo, ej: 'Netflix', 'Prestamo', etc")
    dia_mes: int = Field(ge=1, le=31, description="Dia del mes en que se cobra")

class ConsultaGastoFijo(BaseModel):
    termino: Optional[str] = None
    categoria: Optional[CategoriaGasto] = None
    