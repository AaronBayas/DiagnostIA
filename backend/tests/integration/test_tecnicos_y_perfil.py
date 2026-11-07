"""Administracion de tecnicos (editar, foto, reasignar, eliminar), fechas estimadas y perfil."""

import io
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest
from PIL import Image

from app.domain.enums import CanalNotificacion
from tests.integration import test_flujo_completo as flujo

pytestmark = pytest.mark.integracion


def _jpeg() -> bytes:
    salida = io.BytesIO()
    Image.new("RGB", (300, 300), (10, 120, 90)).save(salida, format="JPEG")
    return salida.getvalue()


async def _tres_fotos(tecnico: httpx.AsyncClient) -> list[dict[str, Any]]:
    """Las tres zonas obligatorias del ingreso, cada una con su archivo temporal."""
    fotos = []
    for posicion in (1, 2, 3):
        r = await tecnico.post(
            "/tecnico/archivos/temporales", files={"archivo": ("f.jpg", _jpeg(), "image/jpeg")}
        )
        fotos.append({"posicion": posicion, "clave": r.json()["clave"]})
    return fotos


async def test_editar_foto_y_eliminar_tecnico(admin: httpx.AsyncClient) -> None:
    tipos = {t["nombre"]: t["id"] for t in (await admin.get("/catalogos/tipos-dispositivo")).json()}
    creado = (
        await admin.post(
            "/admin/tecnicos",
            json={
                "nombres": "Pedro",
                "primer_apellido": "Ñauta",
                "segundo_apellido": "Ortiz",
                "correo": "pedro@diagnostia.ec",
                "especialidades": [tipos["Impresora"]],
            },
        )
    ).json()["tecnico"]
    assert creado["usuario"] == "pnautao"
    editado = await admin.patch(
        f"/admin/tecnicos/{creado['id']}",
        json={
            "nombres": "Pedro José",
            "primer_apellido": "Ñauta",
            "segundo_apellido": "Ortiz",
            "correo": "pedro.nauta@diagnostia.ec",
            "especialidades": [tipos["Impresora"], tipos["CPU"]],
        },
    )
    assert editado.status_code == 200 and len(editado.json()["especialidades"]) == 2
    foto = await admin.post(
        f"/admin/tecnicos/{creado['id']}/foto", files={"archivo": ("f.jpg", _jpeg(), "image/jpeg")}
    )
    assert foto.status_code == 200 and foto.json()["foto_url"]
    assert (await admin.get(foto.json()["foto_url"].removeprefix("/api/v1"))).status_code == 200
    lista = (await admin.get("/admin/tecnicos")).json()
    assert any(t["id"] == creado["id"] for t in lista)
    assert (await admin.get(f"/admin/tecnicos/{creado['id']}/tickets")).json() == []
    eliminado = await admin.patch(f"/admin/tecnicos/{creado['id']}/estado", json={"estado": "ELIMINADO"})
    assert eliminado.status_code == 200
    assert (
        await admin.patch(
            f"/admin/tecnicos/{creado['id']}",
            json={
                "nombres": "X",
                "primer_apellido": "Y",
                "correo": "x@diagnostia.ec",
                "especialidades": [tipos["CPU"]],
            },
        )
    ).status_code in (404, 422)


async def test_tecnico_con_tickets_no_se_desactiva_ni_pierde_especialidad(admin: httpx.AsyncClient) -> None:
    tipos = {t["nombre"]: t["id"] for t in (await admin.get("/catalogos/tipos-dispositivo")).json()}
    inactivar = await admin.patch(
        f"/admin/tecnicos/{flujo.E['tecnico_id']}/estado", json={"estado": "INACTIVO"}
    )
    assert inactivar.status_code == 409 and inactivar.json()["error"]["codigo"] == "TECNICO_CON_TICKETS"
    quitar = await admin.patch(
        f"/admin/tecnicos/{flujo.E['tecnico_id']}",
        json={
            "nombres": "Aarón",
            "primer_apellido": "Bayas",
            "segundo_apellido": "Caicedo",
            "correo": "aaron@diagnostia.ec",
            "especialidades": [tipos["Monitor"]],
        },
    )
    assert quitar.status_code == 409 and quitar.json()["error"]["codigo"] == "ESPECIALIDAD_EN_USO"


async def test_reasignar_ticket_activo(
    admin: httpx.AsyncClient, crear_cliente: Any, canales: dict[CanalNotificacion, Any]
) -> None:
    codigo = await flujo._nuevo_ticket_en_diagnostico(crear_cliente, canales, "SERIAL-REASIG")
    tipos = {t["nombre"]: t["id"] for t in (await admin.get("/catalogos/tipos-dispositivo")).json()}
    otro = (
        await admin.post(
            "/admin/tecnicos",
            json={
                "nombres": "Lucía",
                "primer_apellido": "Paz",
                "correo": "lucia.paz@diagnostia.ec",
                "especialidades": [tipos["Laptop"]],
            },
        )
    ).json()["tecnico"]
    disponibles = (await admin.get(f"/admin/tecnicos-disponibles?tipo={tipos['Laptop']}")).json()
    assert any(d["id"] == otro["id"] for d in disponibles)
    sin_especialidad = (
        await admin.post(
            "/admin/tecnicos",
            json={
                "nombres": "Mario",
                "primer_apellido": "Rey",
                "correo": "mario.rey@diagnostia.ec",
                "especialidades": [tipos["CPU"]],
            },
        )
    ).json()["tecnico"]
    malo = await admin.patch(f"/admin/tickets/{codigo}/tecnico", json={"tecnico_id": sin_especialidad["id"]})
    assert malo.status_code == 409
    mismo = await admin.patch(f"/admin/tickets/{codigo}/tecnico", json={"tecnico_id": flujo.E["tecnico_id"]})
    assert mismo.status_code == 409
    r = await admin.patch(f"/admin/tickets/{codigo}/tecnico", json={"tecnico_id": otro["id"]})
    assert r.status_code == 200 and r.json()["tecnico"]["id"] == otro["id"]
    assert (await flujo.E["tecnico"].get(f"/tecnico/tickets/{codigo}")).status_code == 403


async def test_fechas_estimadas_y_busqueda(crear_cliente: Any, canales: dict[CanalNotificacion, Any]) -> None:
    tecnico: httpx.AsyncClient = flujo.E["tecnico"]
    codigo = await flujo._nuevo_ticket_en_diagnostico(crear_cliente, canales, "SERIAL-FECHAS")
    base = datetime.now(UTC) + timedelta(days=1)
    fechas = {
        e: (base + timedelta(days=i)).isoformat()
        for i, e in enumerate(["DIAGNOSTICO", "EN_REPARACION", "PRUEBAS", "LISTO"])
    }
    r = await tecnico.put(f"/tecnico/tickets/{codigo}/fechas-estimadas", json=fechas)
    assert r.status_code == 200
    desordenadas = {**fechas, "PRUEBAS": fechas["DIAGNOSTICO"]}
    assert (
        await tecnico.put(f"/tecnico/tickets/{codigo}/fechas-estimadas", json=desordenadas)
    ).status_code == 409
    assert (
        (await tecnico.get("/tecnico/buscar", params={"q": codigo[:4]}))
        .json()[0]["codigo"]
        .startswith(codigo[:4])
    )
    assert (await tecnico.get("/tecnico/buscar", params={"q": "ab"})).json() == []
    panel = (await tecnico.get("/tecnico/dashboard")).json()
    assert sum(c["total"] for c in panel["contadores"]) >= 1
    lista = (
        await tecnico.get("/tecnico/tickets", params={"estado": "DIAGNOSTICO", "orden": "antiguos"})
    ).json()
    assert all(t["estado"] == "DIAGNOSTICO" for t in lista["elementos"])
    historial = (await tecnico.get(f"/tecnico/tickets/{codigo}/historial")).json()
    assert historial["eventos"] and historial["otros_equipos"]


async def test_perfil_y_notificaciones(admin: httpx.AsyncClient) -> None:
    perfil = await admin.patch(
        "/perfil",
        json={
            "nombres": "Ana María",
            "primer_apellido": "Paredes",
            "segundo_apellido": None,
            "correo": "admin@diagnostia.ec",
        },
    )
    assert perfil.status_code == 200 and perfil.json()["nombres"] == "Ana María"
    repetido = await admin.patch(
        "/perfil", json={"nombres": "Ana", "primer_apellido": "Paredes", "correo": "aaron@diagnostia.ec"}
    )
    assert repetido.status_code == 409
    foto = await admin.post("/perfil/foto", files={"archivo": ("f.jpg", _jpeg(), "image/jpeg")})
    assert foto.status_code == 200 and foto.json()["foto_url"]
    mala = await admin.post(
        "/auth/cambiar-contrasena",
        json={"actual": "incorrecta1", "nueva": "Nueva2026x", "confirmacion": "Nueva2026x"},
    )
    assert mala.status_code == 409
    bandeja = (await admin.get("/notificaciones")).json()
    assert bandeja["sin_leer"] > 0
    await admin.post(f"/notificaciones/{bandeja['elementos'][0]['id']}/leer")
    await admin.post("/notificaciones/leer-todas")
    assert (await admin.get("/notificaciones")).json()["sin_leer"] == 0
    assert (await admin.get("/contadores")).json()["tickets_activos"] >= 1
    panel = (await admin.get("/admin/dashboard")).json()
    assert len(panel["ultimos"]) == 3 and panel["carga"]


async def test_foto_sin_archivo_en_este_equipo_responde_404(
    app: Any, admin: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """La base es compartida y el disco no: la clave puede existir sin su archivo."""
    subida = await admin.post("/perfil/foto", files={"archivo": ("f.jpg", _jpeg(), "image/jpeg")})
    ruta_foto = subida.json()["foto_url"].removeprefix("/api/v1")
    assert (await admin.get(ruta_foto)).status_code == 200

    async def sin_archivo(clave: str) -> bytes:
        raise FileNotFoundError(clave)

    monkeypatch.setattr(app.state.adaptadores.almacenamiento, "leer", sin_archivo)
    assert (await admin.get(ruta_foto)).status_code == 404
    tecnico: httpx.AsyncClient = flujo.E["tecnico"]
    assert (await tecnico.get(f"/tecnico/tickets/{flujo.E['codigo']}/fotos/1")).status_code == 404


async def test_confirmacion_reenviar_anular_y_marca_nueva(
    crear_cliente: Any, canales: dict[CanalNotificacion, Any]
) -> None:
    tecnico: httpx.AsyncClient = flujo.E["tecnico"]
    clave = (
        await tecnico.post(
            "/tecnico/archivos/temporales", files={"archivo": ("f.jpg", _jpeg(), "image/jpeg")}
        )
    ).json()["clave"]
    formulario = {
        **flujo.E["formulario"],
        "cliente": {
            "nombre_completo": "Nuevo Cliente",
            "telefono": "0981112233",
            "correo": "nuevo@correo.ec",
            "identificacion": "",
        },
        "equipo": {
            **flujo.E["formulario"]["equipo"],
            "marca_id": None,
            "marca_nueva": "Huawei",
            "numero_serie": None,
        },
        "fotos": [{"posicion": 1, "clave": clave}, *(await _tres_fotos(tecnico))[1:]],
    }
    confirmacion = (await tecnico.post("/tecnico/confirmaciones", json=formulario)).json()
    primer_token = canales[CanalNotificacion.CORREO].ultimo_token()
    reenviada = (await tecnico.post(f"/tecnico/confirmaciones/{confirmacion['id']}/reenviar")).json()
    assert reenviada["estado"] == "PENDIENTE"
    publico: httpx.AsyncClient = crear_cliente()
    assert (await publico.get(f"/confirmaciones/{primer_token}")).status_code == 404
    anulada = (await tecnico.post(f"/tecnico/confirmaciones/{confirmacion['id']}/anular")).json()
    assert anulada["estado"] == "ANULADA"
    token = canales[CanalNotificacion.CORREO].ultimo_token()
    assert (await publico.get(f"/confirmaciones/{token}")).json()["estado"] == "ANULADA"
    assert (
        await publico.post(f"/confirmaciones/{token}/aceptar", json={"acepta_terminos": True})
    ).status_code == 409
    await tecnico.post(f"/tecnico/confirmaciones/{confirmacion['id']}/reenviar")
    await publico.post(
        f"/confirmaciones/{canales[CanalNotificacion.CORREO].ultimo_token()}/aceptar",
        json={"acepta_terminos": True},
    )
    ticket = await tecnico.post(f"/tecnico/confirmaciones/{confirmacion['id']}/ticket")
    assert ticket.status_code == 201
    marcas = (await tecnico.get("/catalogos/marcas", params={"q": "huawei"})).json()
    assert marcas and marcas[0]["nombre"] == "Huawei"
    canales[CanalNotificacion.CORREO].fallar = True
    try:
        fallida = (
            await tecnico.post(
                "/tecnico/confirmaciones",
                json={
                    **formulario,
                    "fotos": await _tres_fotos(tecnico),
                },
            )
        ).json()
        assert fallida["envio_estado"] == "FALLIDO" and fallida["envio_error"]
    finally:
        canales[CanalNotificacion.CORREO].fallar = False


async def test_ia_fallida_y_pdf_personal(crear_cliente: Any, canales: dict[CanalNotificacion, Any]) -> None:
    tecnico: httpx.AsyncClient = flujo.E["tecnico"]
    clave = (
        await tecnico.post(
            "/tecnico/archivos/temporales", files={"archivo": ("f.jpg", _jpeg(), "image/jpeg")}
        )
    ).json()["clave"]
    formulario = {
        **flujo.E["formulario"],
        "fotos": [{"posicion": 1, "clave": clave}, *(await _tres_fotos(tecnico))[1:]],
    }
    formulario["equipo"] = {**formulario["equipo"], "numero_serie": "SERIAL-IA-FALLA"}
    formulario["recepcion"] = {**formulario["recepcion"], "sintomas": "No enciende forzar-fallo-ia"}
    c = (await tecnico.post("/tecnico/confirmaciones", json=formulario)).json()
    publico: httpx.AsyncClient = crear_cliente()
    await publico.post(
        f"/confirmaciones/{canales[CanalNotificacion.CORREO].ultimo_token()}/aceptar",
        json={"acepta_terminos": True},
    )
    codigo = (await tecnico.post(f"/tecnico/confirmaciones/{c['id']}/ticket")).json()["codigo"]
    await tecnico.post(
        f"/tecnico/tickets/{codigo}/diagnosticos-ia", json={"tipo": "RECEPCION", "imagenes": []}
    )
    analisis = (await tecnico.get(f"/tecnico/tickets/{codigo}/diagnosticos-ia")).json()[0]
    assert analisis["estado"] == "FALLIDA" and analisis["mensaje_error"]
    no_valida = await tecnico.post(
        f"/tecnico/diagnosticos-ia/{analisis['id']}/validacion", json={"decision": "APROBADO"}
    )
    assert no_valida.status_code == 409
    ordenes = (await flujo.E["tecnico"].get(f"/tecnico/tickets/{flujo.E['codigo']}/ordenes")).json()
    pdf = await tecnico.get(f"/ordenes/{ordenes[0]['id']}/pdf")
    assert pdf.status_code == 200 and pdf.headers["content-type"] == "application/pdf"
