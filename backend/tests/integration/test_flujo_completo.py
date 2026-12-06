"""Flujo de punta a punta por la API (equivalente backend de los E2E 1 a 7 de la seccion 16).

Las pruebas se ejecutan en orden y comparten el estado en `E`.
"""

import io
from datetime import datetime, timedelta
from typing import Any

import httpx
import pytest
from PIL import Image

from app.core.reloj import ZONA_LOCAL
from app.domain.enums import CanalNotificacion

pytestmark = pytest.mark.integracion
E: dict[str, Any] = {}


def _foto() -> bytes:
    salida = io.BytesIO()
    Image.new("RGB", (800, 600), (120, 40, 40)).save(salida, format="PNG")
    return salida.getvalue()


async def _tecnico_listo(crear_cliente: Any, usuario: str, clave: str) -> httpx.AsyncClient:
    cliente: httpx.AsyncClient = crear_cliente()
    r = await cliente.post("/auth/login", json={"usuario": usuario, "contrasena": clave})
    assert r.status_code == 200, r.text
    return cliente


async def test_1_admin_crea_tecnico_con_dos_especialidades(admin: httpx.AsyncClient, canales: Any) -> None:
    tipos = {t["nombre"]: t["id"] for t in (await admin.get("/catalogos/tipos-dispositivo")).json()}
    E["tipos"] = tipos
    sugerido = await admin.get(
        "/admin/tecnicos/usuario-sugerido",
        params={"nombres": "Aarón", "primer_apellido": "Bayas", "segundo_apellido": "Caicedo"},
    )
    assert sugerido.json()["usuario"] == "abayasc"
    r = await admin.post(
        "/admin/tecnicos",
        json={
            "nombres": "Aarón",
            "primer_apellido": "Bayas",
            "segundo_apellido": "Caicedo",
            "correo": "aaron@diagnostia.ec",
            "especialidades": [tipos["Laptop"], tipos["Monitor"]],
        },
    )
    assert r.status_code == 201, r.text
    datos = r.json()
    assert datos["tecnico"]["usuario"] == "abayasc"
    assert len(datos["contrasena_provisional"]) == 12
    assert {e["nombre"] for e in datos["tecnico"]["especialidades"]} == {"Laptop", "Monitor"}
    E["tecnico_id"], E["provisional"] = datos["tecnico"]["id"], datos["contrasena_provisional"]

    # Bienvenida por correo con el usuario y la contrasena provisional
    assert datos["correo_enviado"] is True
    destinatario, bienvenida = canales[CanalNotificacion.CORREO].enviados[-1]
    assert destinatario == "aaron@diagnostia.ec"
    assert "Usuario: abayasc" in bienvenida.texto and datos["contrasena_provisional"] in bienvenida.texto

    repetido = await admin.post(
        "/admin/tecnicos",
        json={
            "nombres": "Alba",
            "primer_apellido": "Bayas",
            "segundo_apellido": "Cruz",
            "correo": "AARON@diagnostia.ec",
            "especialidades": [tipos["CPU"]],
        },
    )
    assert repetido.status_code == 409 and repetido.json()["error"]["codigo"] == "CORREO_REPETIDO"
    otro = await admin.post(
        "/admin/tecnicos",
        json={
            "nombres": "Alba",
            "primer_apellido": "Bayas",
            "segundo_apellido": "Cruz",
            "correo": "alba@diagnostia.ec",
            "especialidades": [tipos["CPU"], tipos["Impresora"]],
        },
    )
    assert otro.json()["tecnico"]["usuario"] == "abayasc2"
    E["otro_id"], E["otro_clave"] = otro.json()["tecnico"]["id"], otro.json()["contrasena_provisional"]
    # Si el correo falla, el tecnico se crea igual y el administrador ve las credenciales
    canales[CanalNotificacion.CORREO].fallar = True
    try:
        sin_correo = await admin.post(
            "/admin/tecnicos",
            json={
                "nombres": "Inés",
                "primer_apellido": "Mena",
                "segundo_apellido": "Vega",
                "correo": "ines.mena@diagnostia.ec",
                "especialidades": [tipos["CPU"]],
            },
        )
    finally:
        canales[CanalNotificacion.CORREO].fallar = False
    assert sin_correo.status_code == 201, sin_correo.text
    assert sin_correo.json()["correo_enviado"] is False
    assert len(sin_correo.json()["contrasena_provisional"]) == 12

    sin_especialidad = await admin.post(
        "/admin/tecnicos",
        json={
            "nombres": "Luis",
            "primer_apellido": "Paz",
            "correo": "luis@diagnostia.ec",
            "especialidades": [],
        },
    )
    assert sin_especialidad.status_code == 422


async def test_2_primer_ingreso_obliga_a_cambiar_contrasena(crear_cliente: Any) -> None:
    tecnico = await _tecnico_listo(crear_cliente, "abayasc", E["provisional"])
    yo = (await tecnico.get("/auth/me")).json()
    assert yo["debe_cambiar_contrasena"] is True
    bloqueado = await tecnico.get("/tecnico/dashboard")
    assert (
        bloqueado.status_code == 403 and bloqueado.json()["error"]["codigo"] == "CAMBIO_CONTRASENA_PENDIENTE"
    )
    igual = await tecnico.post(
        "/auth/cambiar-contrasena", json={"nueva": E["provisional"], "confirmacion": E["provisional"]}
    )
    assert igual.status_code == 409
    debil = await tecnico.post(
        "/auth/cambiar-contrasena", json={"nueva": "sololetras", "confirmacion": "sololetras"}
    )
    assert debil.status_code == 422
    r = await tecnico.post(
        "/auth/cambiar-contrasena", json={"nueva": "Taller2026", "confirmacion": "Taller2026"}
    )
    assert r.status_code == 200 and r.json()["debe_cambiar_contrasena"] is False
    assert (await tecnico.get("/tecnico/dashboard")).status_code == 200
    E["tecnico"] = tecnico


async def test_bloqueo_tras_cinco_fallos(crear_cliente: Any) -> None:
    cliente: httpx.AsyncClient = crear_cliente()
    for _ in range(4):
        r = await cliente.post("/auth/login", json={"usuario": "abayasc2", "contrasena": "mala1234"})
        assert r.status_code == 401 and r.json()["error"]["mensaje"] == "Usuario o contraseña incorrectos"
    quinto = await cliente.post("/auth/login", json={"usuario": "abayasc2", "contrasena": "mala1234"})
    assert quinto.status_code == 429 and quinto.json()["error"]["segundos_restantes"] > 800
    correcto = await cliente.post("/auth/login", json={"usuario": "abayasc2", "contrasena": E["otro_clave"]})
    assert correcto.status_code == 429


async def test_3_ingreso_con_confirmacion_del_cliente(
    crear_cliente: Any, canales: dict[CanalNotificacion, Any]
) -> None:
    tecnico: httpx.AsyncClient = E["tecnico"]
    disponibles = (
        await tecnico.get("/tecnico/tecnicos-disponibles", params={"tipo": E["tipos"]["Laptop"]})
    ).json()
    assert [d["id"] for d in disponibles] == [E["tecnico_id"]] and disponibles[0]["es_usted"]
    fotos = []
    for _ in range(3):
        r = await tecnico.post(
            "/tecnico/archivos/temporales", files={"archivo": ("f.png", _foto(), "image/png")}
        )
        assert r.status_code == 201, r.text
        fotos.append(r.json()["clave"])
    falsa = await tecnico.post(
        "/tecnico/archivos/temporales", files={"archivo": ("f.png", b"GIF89a-no-es-imagen", "image/png")}
    )
    assert falsa.status_code == 422 and falsa.json()["error"]["codigo"] == "FOTO_TIPO"
    marca = (await tecnico.get("/catalogos/marcas", params={"q": "leno"})).json()[0]
    danios = (await tecnico.get("/catalogos/danios", params={"tipo": E["tipos"]["Laptop"]})).json()
    assert danios and danios[0]["nombre"] == "No enciende"
    danio_monitor = (await tecnico.get("/catalogos/danios", params={"tipo": E["tipos"]["Monitor"]})).json()[0]
    formulario = {
        "cliente": {
            "nombre_completo": "María López",
            "telefono": "0991234567",
            "correo": "maria@correo.ec",
            "identificacion": "0912345675",
        },
        "equipo": {
            "tipo_id": E["tipos"]["Laptop"],
            "marca_id": marca["id"],
            "modelo": "ThinkPad E14",
            "color": "Negro",
            "numero_serie": "PF3KJGH5",
        },
        "recepcion": {
            "sintomas": "No enciende y huele a quemado",
            "condicion": "Rayones",
            "accesorios": "Cargador",
            "tecnico_id": E["tecnico_id"],
        },
        "fotos": [{"posicion": n, "clave": clave} for n, clave in enumerate(fotos[:2], start=1)],
    }
    # El danio reportado es obligatorio y debe ser del catalogo del tipo de equipo (o escrito)
    sin_danio = await tecnico.post("/tecnico/confirmaciones", json=formulario)
    assert sin_danio.status_code == 409 and sin_danio.json()["error"]["codigo"] == "DANIO_REQUERIDO"
    formulario["recepcion"]["danio_id"] = danio_monitor["id"]
    de_otro_tipo = await tecnico.post("/tecnico/confirmaciones", json=formulario)
    assert de_otro_tipo.status_code == 409 and de_otro_tipo.json()["error"]["codigo"] == "DANIO_INVALIDO"
    formulario["recepcion"]["danio_id"] = danios[0]["id"]
    # Las tres zonas son obligatorias: vista general, zona afectada y otra zona afectada
    incompleto = await tecnico.post("/tecnico/confirmaciones", json=formulario)
    assert incompleto.status_code == 409 and incompleto.json()["error"]["codigo"] == "FOTOS_INCOMPLETAS"
    formulario["fotos"] = [{"posicion": n, "clave": clave} for n, clave in enumerate(fotos, start=1)]
    E["formulario"] = formulario
    r = await tecnico.post("/tecnico/confirmaciones", json=formulario)
    assert r.status_code == 201, r.text
    confirmacion = r.json()
    assert confirmacion["estado"] == "PENDIENTE" and confirmacion["envio_estado"] == "ENVIADO"
    token = canales[CanalNotificacion.CORREO].ultimo_token()

    sin_aceptar = await tecnico.post(f"/tecnico/confirmaciones/{confirmacion['id']}/ticket")
    assert sin_aceptar.status_code == 409

    publico: httpx.AsyncClient = crear_cliente()
    pagina = (await publico.get(f"/confirmaciones/{token}")).json()
    assert pagina["estado"] == "PENDIENTE" and pagina["equipo"]["serial"] == "PF3KJGH5"
    assert pagina["danio"] == "No enciende"
    assert "Términos" not in pagina["telefono"] and pagina["telefono"].endswith("4567")
    sin_casilla = await publico.post(f"/confirmaciones/{token}/aceptar", json={"acepta_terminos": False})
    assert sin_casilla.status_code == 422
    assert (
        await publico.post(f"/confirmaciones/{token}/aceptar", json={"acepta_terminos": True})
    ).status_code == 200
    usado = await publico.post(f"/confirmaciones/{token}/aceptar", json={"acepta_terminos": True})
    assert usado.status_code == 409 and usado.json()["error"]["mensaje"] == "Ya aceptaste este ingreso."

    estado = (await tecnico.get(f"/tecnico/confirmaciones/{confirmacion['id']}")).json()
    assert estado["estado"] == "ACEPTADA" and estado["fecha_aceptacion"]
    r = await tecnico.post(f"/tecnico/confirmaciones/{confirmacion['id']}/ticket")
    assert r.status_code == 201, r.text
    E["codigo"] = r.json()["codigo"]
    assert len(E["codigo"]) == 6
    doble = await tecnico.post(f"/tecnico/confirmaciones/{confirmacion['id']}/ticket")
    assert doble.status_code == 409

    detalle = (await tecnico.get(f"/tecnico/tickets/{E['codigo']}")).json()
    assert detalle["estado"] == "RECIBIDO" and len(detalle["fotos"]) == 3
    assert detalle["danio_reportado"] == "No enciende"
    assert detalle["confirmacion"]["terminos_version"] == "1.0"
    estimadas = [e["fecha_estimada"] for e in detalle["etapas"][1:]]
    assert all(estimadas) and estimadas == sorted(estimadas)
    avisos = (await tecnico.get(f"/tecnico/tickets/{E['codigo']}/notificaciones")).json()
    assert {(a["tipo"], a["canal"]) for a in avisos} == {
        ("ORDEN_SERVICIO", "WHATSAPP"),
        ("ORDEN_SERVICIO", "CORREO"),
    }
    foto = await tecnico.get(f"/tecnico/tickets/{E['codigo']}/fotos/1")
    assert foto.status_code == 200 and foto.headers["content-type"] == "image/png"


async def test_serial_repetido_y_cliente_existente() -> None:
    tecnico: httpx.AsyncClient = E["tecnico"]
    equipo = (await tecnico.get("/tecnico/dispositivos/buscar", params={"serial": "pf3kjgh5"})).json()
    assert equipo["existe"] and equipo["ingresos"][0]["codigo"] == E["codigo"]
    cliente = (await tecnico.get("/tecnico/clientes/buscar", params={"identificacion": "0912345675"})).json()
    assert cliente["nombre_completo"] == "María López"


async def test_outbox_envia_y_reintenta(app: Any, canales: dict[CanalNotificacion, Any]) -> None:
    from app.workers.trabajador import procesar_avisos

    canales[CanalNotificacion.WHATSAPP].fallar = True
    await procesar_avisos(app.state.adaptadores)
    avisos = (await E["tecnico"].get(f"/tecnico/tickets/{E['codigo']}/notificaciones")).json()
    por_canal = {a["canal"]: a for a in avisos}
    assert por_canal["CORREO"]["estado"] == "ENVIADO"
    assert por_canal["WHATSAPP"]["estado"] == "FALLIDO" and por_canal["WHATSAPP"]["intentos"] == 1
    canales[CanalNotificacion.WHATSAPP].fallar = False
    r = await E["tecnico"].post(f"/tecnico/notificaciones-cliente/{por_canal['WHATSAPP']['id']}/reintentar")
    assert r.status_code == 200 and r.json()["estado"] == "ENVIADO" and r.json()["intentos"] == 2


async def test_4_analisis_ia_aprobar_y_diagnostico_final() -> None:
    tecnico: httpx.AsyncClient = E["tecnico"]
    codigo = E["codigo"]
    sin_fotos = await tecnico.post(
        f"/tecnico/tickets/{codigo}/diagnosticos-ia", json={"tipo": "IMAGEN", "imagenes": []}
    )
    assert sin_fotos.status_code == 409
    r = await tecnico.post(
        f"/tecnico/tickets/{codigo}/diagnosticos-ia", json={"tipo": "IMAGEN", "imagenes": [1, 2]}
    )
    assert r.status_code == 202 and r.json()["estado"] == "PENDIENTE"
    lista = (await tecnico.get(f"/tecnico/tickets/{codigo}/diagnosticos-ia")).json()
    analisis = lista[0]
    assert analisis["estado"] == "COMPLETADA" and analisis["nivel_confianza"] == "ALTA"
    # Sin enlaces (la IA podia inventarlos); con observaciones por foto y pasos por fase
    assert analisis["referencias"] == []
    detalle = analisis["detalle"]
    assert [o["foto"] for o in detalle["observaciones_imagenes"]] == ["Vista general", "Zona afectada"]
    assert detalle["pasos"][0]["fase"] == "COMPROBACION"
    assert analisis["procedimiento"].startswith("1. ")
    assert "Dificultad" not in analisis["procedimiento"]
    recepcion = await tecnico.post(
        f"/tecnico/tickets/{codigo}/diagnosticos-ia", json={"tipo": "RECEPCION", "imagenes": [1]}
    )
    assert recepcion.status_code == 409
    validacion = await tecnico.post(
        f"/tecnico/diagnosticos-ia/{analisis['id']}/validacion", json={"decision": "APROBADO"}
    )
    assert validacion.json()["validacion"] == "APROBADO"
    # Sin diagnostico final no se puede crear la orden
    assert (
        await tecnico.post(f"/tecnico/tickets/{codigo}/estado", json={})
    ).status_code == 200  # Recibido -> Diagnostico
    sin_final = await tecnico.post(f"/tecnico/tickets/{codigo}/ordenes", json={"copiar_vigente": False})
    assert sin_final.status_code == 409 and sin_final.json()["error"]["codigo"] == "SIN_DIAGNOSTICO_FINAL"
    final = await tecnico.put(
        f"/tecnico/tickets/{codigo}/diagnostico-final",
        json={
            "danio": analisis["danio"],
            "procedimiento": analisis["procedimiento"],
            "diagnostico_ia_id": analisis["id"],
        },
    )
    assert final.status_code == 200 and final.json()["basado_en"]["tipo"] == "IMAGEN"


async def test_5_orden_enviada_aceptada_y_hasta_listo(crear_cliente: Any) -> None:
    tecnico: httpx.AsyncClient = E["tecnico"]
    codigo = E["codigo"]
    detalle = (await tecnico.get(f"/tecnico/tickets/{codigo}")).json()
    assert not detalle["permisos"]["avanzar"]["permitido"]
    assert detalle["permisos"]["avanzar"]["motivo"] == "Envía una orden de trabajo y espera su aceptación"
    orden = (await tecnico.post(f"/tecnico/tickets/{codigo}/ordenes", json={"copiar_vigente": False})).json()
    assert (
        orden["estado"] == "BORRADOR"
        and orden["costo_revision"] == "10.00"
        and orden["numero"].startswith("OT-")
    )
    # La orden muestra el danio reportado al ingreso; el tecnico anota el que encontro si fue otro
    assert orden["danio_reportado"] == "No enciende" and orden["danio_encontrado"] is None
    con_danio = await tecnico.put(
        f"/tecnico/ordenes/{orden['id']}/danio", json={"danio_encontrado": "  Placa madre en corto  "}
    )
    assert con_danio.status_code == 200 and con_danio.json()["danio_encontrado"] == "Placa madre en corto"
    vacia = await tecnico.post(f"/tecnico/ordenes/{orden['id']}/enviar")
    assert vacia.status_code == 409 and vacia.json()["error"]["codigo"] == "ORDEN_SIN_LINEAS"
    lineas = [
        {
            "tipo": "MANO_OBRA",
            "descripcion": "Diagnóstico y mano de obra",
            "cantidad": "1",
            "precio_unitario": "35",
        },
        {"tipo": "REPUESTO", "descripcion": "Pantalla", "cantidad": "1", "precio_unitario": "95.00"},
        {"tipo": "OTRO", "descripcion": "Limpieza", "cantidad": "3", "precio_unitario": "0.335"},
    ]
    tres_decimales = await tecnico.put(f"/tecnico/ordenes/{orden['id']}/lineas", json={"lineas": lineas})
    assert tres_decimales.status_code == 422
    lineas[2]["precio_unitario"] = "3.50"
    guardada = (await tecnico.put(f"/tecnico/ordenes/{orden['id']}/lineas", json={"lineas": lineas})).json()
    assert guardada["total"] == "140.50"
    enviada = await tecnico.post(f"/tecnico/ordenes/{orden['id']}/enviar")
    assert enviada.status_code == 200 and enviada.json()["orden"]["estado"] == "ENVIADA"
    assert len(enviada.json()["avisos"]) == 2
    bloqueada = await tecnico.put(f"/tecnico/ordenes/{orden['id']}/lineas", json={"lineas": lineas})
    assert bloqueada.status_code == 409
    danio_bloqueado = await tecnico.put(
        f"/tecnico/ordenes/{orden['id']}/danio", json={"danio_encontrado": None}
    )
    assert (
        danio_bloqueado.status_code == 409 and danio_bloqueado.json()["error"]["codigo"] == "ORDEN_BLOQUEADA"
    )
    detalle = (await tecnico.get(f"/tecnico/tickets/{codigo}")).json()
    assert detalle["permisos"]["avanzar"]["motivo"] == "Esperando que el cliente acepte la orden de trabajo"

    cliente: httpx.AsyncClient = crear_cliente()
    r = await cliente.post("/publico/consultas", json={"codigo": codigo.lower(), "ultimos4": "4567"})
    assert r.status_code == 200, r.text
    seguimiento = (await cliente.get("/publico/seguimiento")).json()
    assert seguimiento["equipo"]["serial"] == "••••JGH5"
    assert (
        seguimiento["orden_pendiente"]["total"] == "140.50"
        and seguimiento["orden_pendiente"]["costo_revision"] == "10.00"
    )
    assert seguimiento["orden_pendiente"]["danio_reportado"] == "No enciende"
    assert seguimiento["orden_pendiente"]["danio_encontrado"] == "Placa madre en corto"
    assert seguimiento["danio_reportado"] == "No enciende"
    assert seguimiento["danio_encontrado"] == "Placa madre en corto"
    assert seguimiento["etapas"][0]["fecha_real"]
    respuesta = await cliente.post("/publico/ordenes/1/respuesta", json={"decision": "ACEPTADA"})
    assert respuesta.status_code == 200 and respuesta.json()["orden_pendiente"] is None
    assert (
        await cliente.post("/publico/ordenes/1/respuesta", json={"decision": "RECHAZADA"})
    ).status_code == 409

    for esperado in ("EN_REPARACION", "PRUEBAS", "LISTO"):
        r = await tecnico.post(f"/tecnico/tickets/{codigo}/estado", json={"nota": f"Paso a {esperado}"})
        assert r.status_code == 200 and r.json()["estado"] == esperado
    assert (await tecnico.post(f"/tecnico/tickets/{codigo}/estado", json={})).status_code == 409
    final = (await cliente.get("/publico/seguimiento")).json()
    assert final["estado"] == "LISTO" and final["version_aceptada"] == 1
    pdf = await cliente.get("/publico/ordenes/1/pdf")
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")
    tipos = {a["tipo"] for a in (await tecnico.get(f"/tecnico/tickets/{codigo}/notificaciones")).json()}
    assert {"CAMBIO_ESTADO", "AVISO_FINALIZACION", "ORDEN_TRABAJO_ENVIADA"} <= tipos


async def _nuevo_ticket_en_diagnostico(
    crear_cliente: Any, canales: dict[CanalNotificacion, Any], serial: str
) -> str:
    tecnico: httpx.AsyncClient = E["tecnico"]
    fotos = []
    for posicion in (1, 2, 3):
        r = await tecnico.post(
            "/tecnico/archivos/temporales", files={"archivo": ("f.png", _foto(), "image/png")}
        )
        fotos.append({"posicion": posicion, "clave": r.json()["clave"]})
    formulario = {**E["formulario"], "fotos": fotos}
    formulario["equipo"] = {**formulario["equipo"], "numero_serie": serial}
    confirmacion = (await tecnico.post("/tecnico/confirmaciones", json=formulario)).json()
    publico: httpx.AsyncClient = crear_cliente()
    await publico.post(
        f"/confirmaciones/{canales[CanalNotificacion.CORREO].ultimo_token()}/aceptar",
        json={"acepta_terminos": True},
    )
    codigo: str = (await tecnico.post(f"/tecnico/confirmaciones/{confirmacion['id']}/ticket")).json()[
        "codigo"
    ]
    await tecnico.post(f"/tecnico/tickets/{codigo}/estado", json={})
    await tecnico.put(
        f"/tecnico/tickets/{codigo}/diagnostico-final",
        json={"danio": "Bisagra rota", "procedimiento": "Cambiar bisagra"},
    )
    return codigo


async def test_6_correccion_version_2_y_rechazo(
    crear_cliente: Any, canales: dict[CanalNotificacion, Any], admin: httpx.AsyncClient
) -> None:
    tecnico: httpx.AsyncClient = E["tecnico"]
    codigo = await _nuevo_ticket_en_diagnostico(crear_cliente, canales, "SERIAL-V2")
    v1 = (await tecnico.post(f"/tecnico/tickets/{codigo}/ordenes", json={"copiar_vigente": False})).json()
    await tecnico.put(
        f"/tecnico/ordenes/{v1['id']}/lineas",
        json={
            "lineas": [
                {
                    "tipo": "MANO_OBRA",
                    "descripcion": "Mano de obra",
                    "cantidad": "1",
                    "precio_unitario": "35",
                },
                {"tipo": "REPUESTO", "descripcion": "Bisagra", "cantidad": "1", "precio_unitario": "20"},
            ]
        },
    )
    await tecnico.post(f"/tecnico/ordenes/{v1['id']}/enviar")
    v2 = (await tecnico.post(f"/tecnico/tickets/{codigo}/ordenes", json={"copiar_vigente": True})).json()
    assert v2["version"] == 2 and len(v2["lineas"]) == 2
    duplicado = await tecnico.post(f"/tecnico/tickets/{codigo}/ordenes", json={"copiar_vigente": True})
    assert duplicado.status_code == 409
    await tecnico.put(
        f"/tecnico/ordenes/{v2['id']}/lineas",
        json={
            "lineas": [
                {
                    "tipo": "MANO_OBRA",
                    "descripcion": "Mano de obra",
                    "cantidad": "1",
                    "precio_unitario": "35",
                },
                {"tipo": "REPUESTO", "descripcion": "Bisagra", "cantidad": "2", "precio_unitario": "20"},
                {"tipo": "REPUESTO", "descripcion": "Tornillos", "cantidad": "1", "precio_unitario": "2"},
            ]
        },
    )
    await tecnico.post(f"/tecnico/ordenes/{v2['id']}/enviar")
    versiones = {
        o["version"]: o["estado"] for o in (await tecnico.get(f"/tecnico/tickets/{codigo}/ordenes")).json()
    }
    assert versiones == {1: "REEMPLAZADA", 2: "ENVIADA"}

    cliente: httpx.AsyncClient = crear_cliente()
    await cliente.post("/publico/consultas", json={"codigo": codigo, "ultimos4": "4567"})
    pendiente = (await cliente.get("/publico/seguimiento")).json()["orden_pendiente"]
    cambios = {linea["descripcion"]: linea["cambio"] for linea in pendiente["lineas"]}
    assert cambios == {"Mano de obra": None, "Bisagra": "MODIFICADA", "Tornillos": "NUEVA"}
    assert pendiente["anterior"]["version"] == 1
    r = await cliente.post("/publico/ordenes/2/respuesta", json={"decision": "RECHAZADA"})
    assert r.status_code == 200
    cancelado = r.json()
    assert cancelado["estado"] == "CANCELADO" and cancelado["cancelacion"]["version"] == 2
    assert cancelado["cancelacion"]["costo_revision"] == "10.00"
    bandeja = (await admin.get("/notificaciones")).json()
    assert any(n["tipo"] == "TICKET_CANCELADO" and n["codigo"] == codigo for n in bandeja["elementos"])
    detalle_admin = (await admin.get(f"/admin/tickets/{codigo}")).json()
    assert detalle_admin["resumen"]["cancelacion"]["version"] == 2
    assert [o["estado"] for o in detalle_admin["ordenes"]] == ["REEMPLAZADA", "RECHAZADA"]
    assert detalle_admin["historial"]["ingresos_equipo"] == []


async def test_7_portal_bloquea_tras_cinco_fallos(crear_cliente: Any) -> None:
    cliente: httpx.AsyncClient = crear_cliente()
    for intento in range(1, 5):
        r = await cliente.post("/publico/consultas", json={"codigo": E["codigo"], "ultimos4": "0000"})
        assert r.status_code == 401
        assert r.json()["error"]["intento"] == intento and r.json()["error"]["maximo"] == 5
    quinto = await cliente.post("/publico/consultas", json={"codigo": E["codigo"], "ultimos4": "0000"})
    assert quinto.status_code == 429
    correcto = await cliente.post("/publico/consultas", json={"codigo": E["codigo"], "ultimos4": "4567"})
    assert correcto.status_code == 429 and correcto.json()["error"]["segundos_restantes"] > 0


async def test_rendimiento_del_mes(admin: httpx.AsyncClient) -> None:
    respuesta = await admin.get("/admin/rendimiento", params={"periodo": "mes"})
    assert respuesta.status_code == 200, respuesta.text
    datos = respuesta.json()
    assert datos["periodo"] == "mes"
    assert {t["id"] for t in datos["tecnicos_disponibles"]} >= {E["tecnico_id"], E["otro_id"]}
    fila = next(f for f in datos["filas"] if f["id"] == E["tecnico_id"])
    assert fila["finalizados"] >= 1 and fila["asignados"] >= 1
    assert fila["porcentaje_a_tiempo"] is not None and fila["promedio_segundos"] is not None
    assert datos["total"]["asignados"] == sum(f["asignados"] for f in datos["filas"])
    solo = (
        await admin.get("/admin/rendimiento", params={"periodo": "mes", "tecnico_id": E["tecnico_id"]})
    ).json()
    assert [f["id"] for f in solo["filas"]] == [E["tecnico_id"]]
    assert solo["total"]["asignados"] == fila["asignados"]
    assert (await E["tecnico"].get("/admin/rendimiento")).status_code == 403


async def test_rendimiento_parametros_invalidos(admin: httpx.AsyncClient) -> None:
    manana = (datetime.now(ZONA_LOCAL) + timedelta(days=1)).date().isoformat()
    assert (await admin.get("/admin/rendimiento", params={"fecha": manana})).status_code == 422
    assert (await admin.get("/admin/rendimiento", params={"periodo": "anio"})).status_code == 422
    assert (await admin.get("/admin/rendimiento", params={"tecnico_id": 999999})).status_code == 404


async def test_admin_supervisa_y_reasigna(admin: httpx.AsyncClient) -> None:
    panel = (await admin.get("/admin/dashboard")).json()
    assert len(panel["ultimos"]) == 3 or len(panel["ultimos"]) == panel["indicadores"]["activos"] + 2
    assert panel["indicadores"]["finalizados_mes"] == 1 and panel["indicadores"]["cancelados_mes"] == 1
    lista = (await admin.get("/admin/tickets", params={"estado": "LISTO"})).json()
    assert lista["total"] == 1 and lista["elementos"][0]["codigo"] == E["codigo"]
    finalizado = await admin.patch(f"/admin/tickets/{E['codigo']}/tecnico", json={"tecnico_id": E["otro_id"]})
    assert finalizado.status_code == 409
    inactivar = await admin.patch(f"/admin/tecnicos/{E['otro_id']}/estado", json={"estado": "INACTIVO"})
    assert inactivar.status_code == 200 and inactivar.json()["estado"] == "INACTIVO"


async def test_tecnico_no_ve_tickets_ajenos_ni_rutas_admin(
    crear_cliente: Any, admin: httpx.AsyncClient
) -> None:
    tipos = E["tipos"]
    creado = (
        await admin.post(
            "/admin/tecnicos",
            json={
                "nombres": "Rosa",
                "primer_apellido": "Mora",
                "correo": "rosa@diagnostia.ec",
                "especialidades": [tipos["Laptop"]],
            },
        )
    ).json()
    rosa: httpx.AsyncClient = crear_cliente()
    await rosa.post("/auth/login", json={"usuario": "rmora", "contrasena": creado["contrasena_provisional"]})
    await rosa.post("/auth/cambiar-contrasena", json={"nueva": "Rosa2026x", "confirmacion": "Rosa2026x"})
    # Con la especialidad del equipo, el responsable es quien registra el ingreso
    formulario = {
        **E["formulario"],
        "recepcion": {**E["formulario"]["recepcion"], "tecnico_id": E["tecnico_id"]},
    }
    ajena = await rosa.post("/tecnico/confirmaciones", json={**formulario, "fotos": formulario["fotos"][:2]})
    assert (
        ajena.status_code == 409 and ajena.json()["error"]["codigo"] == "RESPONSABLE_DEBE_SER_QUIEN_REGISTRA"
    )
    # Sin la especialidad no puede registrar el ingreso, ni a nombre de otro tecnico que si la tenga (v1.12)
    sin_especialidad = {
        **formulario,
        "equipo": {**formulario["equipo"], "tipo_id": tipos["CPU"]},
        "recepcion": {**formulario["recepcion"], "danio_id": None, "danio_otro": "No enciende el equipo"},
    }
    for responsable in (creado["tecnico"]["id"], E["otro_id"]):
        recepcion = {**sin_especialidad["recepcion"], "tecnico_id": responsable}
        r = await rosa.post(
            "/tecnico/ingresos",
            json={"formulario": {**sin_especialidad, "recepcion": recepcion}, "acepta_terminos": True},
        )
        assert r.status_code == 409 and r.json()["error"]["codigo"] == "INGRESO_REQUIERE_ESPECIALIDAD"
    ajeno = await rosa.get(f"/tecnico/tickets/{E['codigo']}")
    assert ajeno.status_code == 403
    assert (await rosa.get("/admin/dashboard")).status_code == 403
    assert (await E["tecnico"].get("/admin/tecnicos")).status_code == 403


async def test_ingreso_presencial_sin_confirmacion_del_cliente(canales: dict[CanalNotificacion, Any]) -> None:
    """v1.8: el cliente acepta los terminos en el local; el correo es solo una copia, sin enlace."""
    tecnico: httpx.AsyncClient = E["tecnico"]
    fotos = []
    for _ in range(3):
        r = await tecnico.post(
            "/tecnico/archivos/temporales", files={"archivo": ("f.png", _foto(), "image/png")}
        )
        fotos.append(r.json()["clave"])
    formulario = {
        **E["formulario"],
        "cliente": {
            "nombre_completo": "Pedro Vera",
            "telefono": "0987770011",
            "correo": "pedro@correo.ec",
            "identificacion": None,
        },
        "equipo": {**E["formulario"]["equipo"], "numero_serie": "PRES-0001"},
        "fotos": [{"posicion": n, "clave": clave} for n, clave in enumerate(fotos, start=1)],
    }
    sin_aceptar = await tecnico.post(
        "/tecnico/ingresos", json={"formulario": formulario, "acepta_terminos": False}
    )
    assert sin_aceptar.status_code == 422
    assert sin_aceptar.json()["error"]["codigo"] == "TERMINOS_NO_ACEPTADOS"

    correos = canales[CanalNotificacion.CORREO]
    antes = len(correos.enviados)
    r = await tecnico.post("/tecnico/ingresos", json={"formulario": formulario, "acepta_terminos": True})
    assert r.status_code == 201, r.text
    datos = r.json()
    assert datos["correo"] == "pedro@correo.ec" and datos["envio_estado"] == "ENVIADO"
    destino, copia = correos.enviados[antes]
    assert destino == "pedro@correo.ec" and len(correos.enviados) == antes + 1
    assert copia.asunto.startswith("Datos del ingreso de tu equipo")
    assert (
        copia.html
        and "Aceptar ingreso del equipo" not in copia.html
        and "confirmar-ingreso" not in copia.texto
    )
    assert "aceptaste en el local" in copia.html and "PRES-0001" in copia.html

    detalle = await tecnico.get(f"/tecnico/tickets/{datos['codigo']}")
    assert detalle.status_code == 200 and detalle.json()["estado"] == "RECIBIDO"
