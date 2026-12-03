"""Contenido de los campos de los formularios: cada campo acepta solo lo que le corresponde."""

from typing import Any

import pytest
from pydantic import ValidationError

from app.schemas.auth import PerfilEntrada
from app.schemas.comun import cedula_valida, ruc_valido
from app.schemas.tickets import AvanceEntrada, ClienteIngreso, EquipoIngreso, LineaEntrada, RecepcionIngreso

CLIENTE = {"nombre_completo": "María José Ñañez", "telefono": "0991234567", "correo": "mj@correo.ec"}


def _falla(modelo: Any, datos: dict[str, Any], mensaje: str) -> None:
    with pytest.raises(ValidationError) as error:
        modelo(**datos)
    assert mensaje in str(error.value)


@pytest.mark.parametrize("nombre", ["547477", "Juan 2 Pérez", "Ana @ Mora", "!!!"])
def test_nombre_del_cliente_solo_con_letras(nombre: str) -> None:
    _falla(ClienteIngreso, {**CLIENTE, "nombre_completo": nombre}, "Usa solo letras")


def test_nombre_valido_con_tildes_guion_y_apostrofo() -> None:
    assert ClienteIngreso(**{**CLIENTE, "nombre_completo": "  Ana   O'Brien-Ñañez "}).nombre_completo == (
        "Ana O'Brien-Ñañez"
    )


def test_cedula_y_ruc_con_digito_verificador() -> None:
    assert cedula_valida("1710034065") and not cedula_valida("1710034066")
    assert not cedula_valida("7777777777")
    assert ruc_valido("1710034065001") and ruc_valido("1790011674001")
    assert not ruc_valido("7777777777777") and not ruc_valido("1710034065000")
    _falla(ClienteIngreso, {**CLIENTE, "identificacion": "7777777777777"}, "El RUC no es válido")
    _falla(ClienteIngreso, {**CLIENTE, "identificacion": "1234567890"}, "La cédula no es válida")
    assert ClienteIngreso(**{**CLIENTE, "identificacion": ""}).identificacion is None


def test_nombres_del_personal_solo_con_letras() -> None:
    base = {"nombres": "Rosa", "primer_apellido": "Mora", "correo": "rosa@diagnostia.ec"}
    _falla(PerfilEntrada, {**base, "nombres": "R0sa"}, "Usa solo letras")
    _falla(PerfilEntrada, {**base, "segundo_apellido": "123"}, "Usa solo letras")
    assert PerfilEntrada(**{**base, "segundo_apellido": ""}).segundo_apellido is None


@pytest.mark.parametrize(
    ("campo", "valor", "mensaje"),
    [
        ("color", "123", "color solo con letras"),
        ("modelo", "<script>", "El modelo admite"),
        ("numero_serie", "SN@#$", "El número de serie admite"),
        ("marca_nueva", "1234", "Escribe la marca"),
    ],
)
def test_datos_del_equipo(campo: str, valor: str, mensaje: str) -> None:
    _falla(EquipoIngreso, {"tipo_id": 1, campo: valor}, mensaje)


def test_datos_del_equipo_validos() -> None:
    equipo = EquipoIngreso(
        tipo_id=1, marca_nueva="3M", modelo="Inspiron 15 (3520)", color="Negro/Rojo", numero_serie="SN-4F7/22"
    )
    assert equipo.color == "Negro/Rojo"


def test_textos_descriptivos_no_son_solo_numeros() -> None:
    _falla(RecepcionIngreso, {"sintomas": "1111111111", "tecnico_id": 1}, "Describe con palabras")
    _falla(
        RecepcionIngreso,
        {"sintomas": "No enciende el equipo", "tecnico_id": 1, "accesorios": "!!"},
        "Describe",
    )
    _falla(AvanceEntrada, {"nota": "12345"}, "Describe con palabras")
    _falla(
        LineaEntrada,
        {"tipo": "REPUESTO", "descripcion": "999", "cantidad": 1, "precio_unitario": 5},
        "Describe",
    )
    assert AvanceEntrada(nota="").nota is None
