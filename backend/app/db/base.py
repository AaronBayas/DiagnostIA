"""Base declarativa y tipos comunes del ORM.

PostgreSQL guarda en minusculas los nombres creados sin comillas, por eso las tablas y columnas
se declaran en minusculas (seccion 8.1).
"""

from datetime import datetime
from enum import StrEnum
from typing import Annotated

from sqlalchemy import BigInteger, DateTime, FetchedValue, Identity
from sqlalchemy.dialects.postgresql import ENUM
from sqlalchemy.orm import DeclarativeBase, mapped_column


class Base(DeclarativeBase):
    # Los triggers mantienen columnas (fechas, costo de revision): se leen con RETURNING tras cada escritura
    __mapper_args__ = {"eager_defaults": True}  # noqa: RUF012


def tipo_enum[T: StrEnum](clase: type[T], nombre: str) -> ENUM:
    return ENUM(clase, name=nombre, create_type=False, values_callable=lambda e: [m.value for m in e])


IdPk = Annotated[int, mapped_column(BigInteger, Identity(always=True), primary_key=True)]
FechaServidor = Annotated[
    datetime,
    mapped_column(DateTime(timezone=True), server_default=FetchedValue(), server_onupdate=FetchedValue()),
]
FechaOpcional = Annotated[datetime | None, mapped_column(DateTime(timezone=True))]
