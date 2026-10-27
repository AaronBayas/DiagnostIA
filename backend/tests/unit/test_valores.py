from datetime import UTC, datetime
from decimal import Decimal

from app.core.config import ALFABETO_CODIGO
from app.core.reloj import ZONA_LOCAL, formatear_fecha_hora
from app.core.seguridad import contrasena_cumple_politica, generar_contrasena_provisional
from app.domain.valores import (
    calcular_fechas_estimadas,
    enmascarar_serial,
    enmascarar_telefono,
    formatear_dinero,
    generar_codigo_seguimiento,
    leer_precio,
    sumar_dias_habiles,
    total_linea,
    total_orden,
    usuario_base,
    usuario_disponible,
)


class TestUsuario:
    def test_inicial_apellido_inicial(self) -> None:
        assert usuario_base("Aaron Alejandro", "Bayas", "Caicedo") == "abayasc"

    def test_sin_tildes_ni_enie(self) -> None:
        assert usuario_base("Ángela", "Muñoz", "Ñauta") == "amunozn"

    def test_apellido_compuesto_sin_espacios(self) -> None:
        assert usuario_base("José", "De la Torre", None) == "jdelatorre"

    def test_agrega_numero_si_existe(self) -> None:
        assert usuario_disponible("abayasc", ["abayasc"]) == "abayasc2"
        assert usuario_disponible("abayasc", ["abayasc", "abayasc2"]) == "abayasc3"
        assert usuario_disponible("abayasc", []) == "abayasc"


class TestContrasenas:
    def test_provisional_cumple_politica_y_longitud(self) -> None:
        for _ in range(50):
            clave = generar_contrasena_provisional()
            assert len(clave) == 12
            assert contrasena_cumple_politica(clave)
            assert not set(clave) & set("0O1lI")

    def test_politica(self) -> None:
        assert contrasena_cumple_politica("Clave2026")
        assert not contrasena_cumple_politica("corta1")
        assert not contrasena_cumple_politica("sinnumeros")
        assert not contrasena_cumple_politica("12345678")


class TestCodigo:
    def test_alfabeto_y_longitud(self) -> None:
        for _ in range(200):
            codigo = generar_codigo_seguimiento()
            assert len(codigo) == 6
            assert set(codigo) <= set(ALFABETO_CODIGO)
            assert not set(codigo) & set("0O1I")


class TestDinero:
    def test_linea_redondeada_a_centavos(self) -> None:
        assert total_linea(Decimal("3"), Decimal("0.335")) == Decimal("1.01")

    def test_total_suma_lineas_redondeadas_sin_iva(self) -> None:
        lineas = [
            (Decimal("1"), Decimal("35.00")),
            (Decimal("2"), Decimal("10.50")),
            (Decimal("3"), Decimal("0.335")),
        ]
        assert total_orden(lineas) == Decimal("57.01")

    def test_total_vacio(self) -> None:
        assert total_orden([]) == Decimal("0.00")

    def test_formato_ecuador(self) -> None:
        assert formatear_dinero(Decimal("1234.5")) == "$1.234,50"
        assert formatear_dinero(Decimal("10")) == "$10,00"

    def test_leer_precio(self) -> None:
        assert leer_precio("10") == Decimal("10")
        assert leer_precio("10,50") == Decimal("10.50")
        assert leer_precio("10.5") == Decimal("10.5")
        assert leer_precio("10,505") is None
        assert leer_precio("abc") is None


class TestFechas:
    def test_dias_habiles_saltan_fin_de_semana(self) -> None:
        viernes = datetime(2026, 6, 12).date()
        assert sumar_dias_habiles(viernes, 1).isoformat() == "2026-06-15"
        assert sumar_dias_habiles(viernes, 4).isoformat() == "2026-06-18"

    def test_estimadas_crecientes_a_las_17(self) -> None:
        recepcion = datetime(2026, 6, 12, 15, 0, tzinfo=UTC)
        fechas = calcular_fechas_estimadas(recepcion)
        orden = [fechas[e] for e in ("DIAGNOSTICO", "EN_REPARACION", "PRUEBAS", "LISTO")]
        assert orden == sorted(orden)
        assert all(f.astimezone(ZONA_LOCAL).hour == 17 for f in orden)
        assert fechas["DIAGNOSTICO"].date().isoformat() == "2026-06-15"

    def test_formato_fecha_hora(self) -> None:
        assert formatear_fecha_hora(datetime(2026, 6, 14, 14, 24, tzinfo=UTC)) == "14 jun 2026 · 09:24"


class TestMascaras:
    def test_serial_y_telefono(self) -> None:
        assert enmascarar_serial("PF3KJGH5") == "••••JGH5"
        assert enmascarar_serial(None) is None
        assert enmascarar_telefono("0987654321").endswith("4321")
