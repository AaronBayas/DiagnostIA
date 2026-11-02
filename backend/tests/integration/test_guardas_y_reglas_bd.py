"""Guardas por rol en cada endpoint (seccion 7.3, punto 12) y reglas de la base que deben fallar (DG0xx)."""

from typing import Any

import httpx
import psycopg
import pytest
from fastapi.routing import APIRoute

pytestmark = pytest.mark.integracion

RUTAS_PUBLICAS = {
    "/api/v1/auth/login",
    "/api/v1/auth/refresh",
    "/api/v1/auth/recuperar",
    "/api/v1/auth/recuperacion/validar",
    "/api/v1/auth/restablecer",
    "/api/v1/salud",
    "/api/v1/publico/configuracion",
    "/api/v1/publico/terminos",
    "/api/v1/publico/consultas",
    "/api/v1/publico/seguimiento",
    "/api/v1/publico/ordenes/{version}/respuesta",
    "/api/v1/publico/ordenes/{version}/pdf",
    "/api/v1/publico/salir",
    "/api/v1/confirmaciones/{token}",
    "/api/v1/confirmaciones/{token}/aceptar",
}


def _tiene_guarda(dependant: Any) -> bool:
    if getattr(dependant.call, "requiere_rol", None):
        return True
    return any(_tiene_guarda(d) for d in dependant.dependencies)


def _rutas(app: Any) -> list[tuple[str, APIRoute]]:
    """Rutas con su ruta completa; FastAPI reciente agrupa los routers incluidos en `_IncludedRouter`."""
    rutas: list[tuple[str, APIRoute]] = []
    for ruta in app.router.routes:
        if isinstance(ruta, APIRoute):
            rutas.append((ruta.path, ruta))
        candidatos = getattr(ruta, "effective_candidates", None)
        for contexto in (candidatos() if callable(candidatos) else candidatos) or []:
            if isinstance(contexto.original_route, APIRoute):
                rutas.append((contexto.path, contexto.original_route))
    return rutas


def test_todo_endpoint_privado_declara_su_rol(app: Any) -> None:
    rutas = [(p, r) for p, r in _rutas(app) if p.startswith("/api/v1")]
    assert len(rutas) > 50
    sin_guarda = [p for p, r in rutas if p not in RUTAS_PUBLICAS and not _tiene_guarda(r.dependant)]
    assert sin_guarda == []


async def test_sin_sesion_responde_401(crear_cliente: Any) -> None:
    cliente: httpx.AsyncClient = crear_cliente()
    for ruta in (
        "/admin/dashboard",
        "/tecnico/dashboard",
        "/perfil",
        "/notificaciones",
        "/publico/seguimiento",
    ):
        assert (await cliente.get(ruta)).status_code == 401, ruta


async def test_escritura_sin_cabecera_csrf(crear_cliente: Any) -> None:
    cliente: httpx.AsyncClient = crear_cliente()
    r = await cliente.post(
        "/auth/login", json={"usuario": "x", "contrasena": "y"}, headers={"X-Requested-With": ""}
    )
    assert r.status_code == 403 and r.json()["error"]["codigo"] == "CSRF"


def _sql(url: str) -> psycopg.Connection[Any]:
    return psycopg.connect(url.replace("postgresql+psycopg", "postgresql"), autocommit=True)


@pytest.mark.parametrize(
    ("codigo", "sentencia"),
    [
        (
            "DG001",
            "INSERT INTO MAE_USUARIOS_ESPECIALIDADES (USR_ID, TDI_ID) SELECT USR_ID, 1 FROM MAE_USUARIOS WHERE USR_ROL='ADMINISTRADOR' LIMIT 1",
        ),
        (
            "DG002",
            "UPDATE TRA_TICKETS_SERVICIO SET USR_ID_TECNICO = (SELECT USR_ID FROM MAE_USUARIOS WHERE USR_ROL='ADMINISTRADOR' LIMIT 1)",
        ),
        (
            "DG011",
            "INSERT INTO HIS_ESTADOS_TICKET (TKT_ID, HET_ESTADO_REPARACION, USR_ID) SELECT TKT_ID, 'RECIBIDO', USR_ID_TECNICO FROM TRA_TICKETS_SERVICIO WHERE TKT_ESTADO_REPARACION='LISTO' LIMIT 1",
        ),
        ("DG014", "UPDATE HIS_ESTADOS_TICKET SET HET_NOTAS = 'editado'"),
        ("DG014", "DELETE FROM HIS_ESTADOS_TICKET"),
        (
            "DG020",
            "INSERT INTO TRA_ORDENES_TRABAJO (TKT_ID, ORT_VERSION, USR_ID, ORT_NOMBRE_CLIENTE) SELECT TKT_ID, 9, USR_ID_TECNICO, 'X' FROM TRA_TICKETS_SERVICIO WHERE TKT_ESTADO_REPARACION='LISTO' LIMIT 1",
        ),
        (
            "DG021",
            "UPDATE TRA_ORDENES_TRABAJO SET ORT_NOMBRE_CLIENTE = 'Otro' WHERE ORT_ESTADO_ORDEN <> 'BORRADOR'",
        ),
        (
            "DG022",
            "UPDATE TRA_ORDENES_TRABAJO SET ORT_ESTADO_ORDEN = 'BORRADOR', ORT_FECHA_ENVIO = NULL, ORT_FECHA_RESPUESTA = NULL WHERE ORT_ESTADO_ORDEN = 'ACEPTADA'",
        ),
        ("DG026", "UPDATE TRA_ORDENES_TRABAJO_DETALLE SET ODT_PRECIO_UNITARIO = 1"),
        # Migracion 0004: una version enviada no cambia su danio; el danio del catalogo es del tipo del equipo
        (
            "DG021",
            "UPDATE TRA_ORDENES_TRABAJO SET ORT_DANIO_ENCONTRADO = 'Otro daño' WHERE ORT_ESTADO_ORDEN <> 'BORRADOR'",
        ),
        (
            "DG030",
            "UPDATE TRA_TICKETS_SERVICIO SET CDA_ID = (SELECT C.CDA_ID FROM MAE_CATALOGO_DANIOS C "
            "JOIN MAE_TIPOS_DISPOSITIVO T USING (TDI_ID) WHERE T.TDI_NOMBRE = 'Monitor' LIMIT 1), "
            "TKT_DANIO_REPORTADO = 'x' WHERE TKT_ID = (SELECT MIN(TKT_ID) FROM TRA_TICKETS_SERVICIO)",
        ),
    ],
)
async def test_reglas_de_la_base_rechazan(
    codigo: str, sentencia: str, postgres: str, crear_cliente: Any
) -> None:
    from tests.integration import test_flujo_completo  # noqa: F401  (los datos los crea el flujo completo)

    with _sql(postgres) as conexion, pytest.raises(psycopg.Error) as error:
        conexion.execute(sentencia)
    assert codigo in str(error.value)


async def test_dg010_dg012_dg013_dg024_dg025_sobre_ticket_nuevo(postgres: str) -> None:
    with _sql(postgres) as c:
        c.execute("""
          INSERT INTO MAE_CLIENTES (CLI_NOMBRE_COMPLETO, CLI_TELEFONO, CLI_CORREO, CLI_FECHA_CONSENTIMIENTO)
          VALUES ('Prueba DG', '0990000000', 'dg@correo.ec', now());
          INSERT INTO MAE_DISPOSITIVOS (TDI_ID, MAR_ID) VALUES (1, 1);
        """)
        tecnico = c.execute(
            "SELECT U.USR_ID FROM MAE_USUARIOS U JOIN MAE_USUARIOS_ESPECIALIDADES E USING (USR_ID) "
            "WHERE E.TDI_ID = 1 AND U.USR_ESTADO = 'ACTIVO' LIMIT 1"
        ).fetchone()[0]  # type: ignore[index]
        ticket = c.execute(
            "INSERT INTO TRA_TICKETS_SERVICIO (TKT_CODIGO_SEGUIMIENTO, CLI_ID, DIS_ID, USR_ID_TECNICO, USR_ID_REGISTRA, "
            "TKT_SINTOMAS_REPORTADOS) VALUES ('DGTEST', (SELECT MAX(CLI_ID) FROM MAE_CLIENTES), "
            "(SELECT MAX(DIS_ID) FROM MAE_DISPOSITIVOS), %s, %s, 'No enciende') RETURNING TKT_ID",
            (tecnico, tecnico),
        ).fetchone()[0]  # type: ignore[index]
        with pytest.raises(psycopg.Error, match="DG010"):
            c.execute(
                "INSERT INTO HIS_ESTADOS_TICKET (TKT_ID, HET_ESTADO_REPARACION, USR_ID) VALUES (%s, 'DIAGNOSTICO', %s)",
                (ticket, tecnico),
            )
        c.execute(
            "INSERT INTO HIS_ESTADOS_TICKET (TKT_ID, HET_ESTADO_REPARACION, USR_ID) VALUES (%s, 'RECIBIDO', %s)",
            (ticket, tecnico),
        )
        c.execute(
            "INSERT INTO HIS_ESTADOS_TICKET (TKT_ID, HET_ESTADO_REPARACION, USR_ID) VALUES (%s, 'DIAGNOSTICO', %s)",
            (ticket, tecnico),
        )
        for estado, codigo in (("EN_REPARACION", "DG012"), ("CANCELADO", "DG013")):
            with pytest.raises(psycopg.Error, match=codigo):
                c.execute(
                    "INSERT INTO HIS_ESTADOS_TICKET (TKT_ID, HET_ESTADO_REPARACION, USR_ID) VALUES (%s, %s, %s)",
                    (ticket, estado, tecnico),
                )
        orden = c.execute(
            "INSERT INTO TRA_ORDENES_TRABAJO (TKT_ID, USR_ID, ORT_NOMBRE_CLIENTE) VALUES (%s, %s, 'X') RETURNING ORT_ID",
            (ticket, tecnico),
        ).fetchone()[0]  # type: ignore[index]
        with pytest.raises(psycopg.Error, match="DG024"):
            c.execute(
                "UPDATE TRA_ORDENES_TRABAJO SET ORT_ESTADO_ORDEN='ENVIADA', ORT_FECHA_ENVIO=now() WHERE ORT_ID=%s",
                (orden,),
            )
        c.execute(
            "INSERT INTO TRA_ORDENES_TRABAJO_DETALLE (ORT_ID, ODT_TIPO_ITEM, ODT_DESCRIPCION, ODT_PRECIO_UNITARIO) VALUES (%s, 'OTRO', 'x', 1)",
            (orden,),
        )
        with pytest.raises(psycopg.Error, match="DG025"):
            c.execute(
                "UPDATE TRA_ORDENES_TRABAJO SET ORT_ESTADO_ORDEN='ENVIADA', ORT_FECHA_ENVIO=now() WHERE ORT_ID=%s",
                (orden,),
            )
