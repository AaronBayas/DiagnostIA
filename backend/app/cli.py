"""Comandos de administracion: `python -m app.cli crear-admin` y `python -m app.cli cargar-demo`."""

import argparse
import asyncio
import getpass
import io
import re
import sys
from decimal import Decimal
from pathlib import Path
from typing import Any

from PIL import Image
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.ai.falso import FalsoDiagnostico
from app.adapters.messaging.puerto import Mensaje
from app.adapters.storage.almacenamiento import AlmacenamientoBD
from app.core.config import obtener_configuracion
from app.core.reloj import ahora
from app.core.seguridad import contrasena_cumple_politica, hashear_contrasena
from app.db.sesion import cerrar_motor, fabrica_sesiones
from app.domain.enums import CanalNotificacion, RolUsuario, TipoAnalisisIA, TipoItemOrden
from app.main import crear_adaptadores
from app.models import Usuario
from app.repositories.catalogos import CatalogosRepositorio
from app.repositories.usuarios import UsuariosRepositorio
from app.schemas.auth import TecnicoEntrada
from app.schemas.tickets import (
    ClienteIngreso,
    DiagnosticoFinalEntrada,
    EquipoIngreso,
    FormularioIngreso,
    FotoIngreso,
    LineaEntrada,
    RecepcionIngreso,
    SolicitudIAEntrada,
)
from app.services.avisos import AvisosServicio
from app.services.contexto import Actor, Adaptadores
from app.services.diagnosticos import DiagnosticosServicio, ejecutar_analisis
from app.services.ingreso import IngresoServicio
from app.services.ordenes import OrdenesServicio
from app.services.publico import PublicoServicio
from app.services.respaldos import ErrorRespaldo, RespaldosServicio
from app.services.tecnicos import TecnicosServicio
from app.services.tickets import TicketsServicio

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())  # psycopg async en Windows


async def crear_admin(usuario: str, correo: str, nombres: str, apellido: str, contrasena: str | None) -> None:
    clave = contrasena or getpass.getpass("Contraseña del administrador: ")
    if not contrasena_cumple_politica(clave):
        sys.exit("La contraseña necesita al menos 8 caracteres, una letra y un número.")
    async with fabrica_sesiones()() as sesion:
        repo = UsuariosRepositorio(sesion)
        if await repo.por_nombre_usuario(usuario):
            sys.exit(f"El usuario {usuario} ya existe.")
        if await repo.correo_en_uso(correo):
            sys.exit(f"El correo {correo} ya está registrado.")
        await repo.agregar(
            Usuario(
                usr_nombre_usuario=usuario.lower(),
                usr_nombres=nombres,
                usr_primer_apellido=apellido,
                usr_correo=correo.lower(),
                usr_hash_contrasena=hashear_contrasena(clave),
                usr_rol=RolUsuario.ADMINISTRADOR,
                usr_debe_cambiar_contrasena=False,
            )
        )
        await sesion.commit()
    print(f"Administrador {usuario} creado.")


# ---------------- Datos de demostracion ----------------


class CorreoCaptura:
    """Canal de correo de la demo: guarda los mensajes para leer el enlace de confirmacion."""

    canal = CanalNotificacion.CORREO

    def __init__(self) -> None:
        self.ultimo = ""

    async def enviar(self, destinatario: str, mensaje: Mensaje) -> str:
        self.ultimo = mensaje.texto
        return "demo"


TECNICOS = [
    ("Mateo", "Ruiz", "Paredes", "mateo.ruiz@diagnostia.ec", ["Laptop", "CPU"]),
    ("Daniela", "Vera", "Mora", "daniela.vera@diagnostia.ec", ["Impresora", "Monitor"]),
    ("Kevin", "Salazar", "Torres", "kevin.salazar@diagnostia.ec", ["Laptop", "Monitor"]),
    ("Andrea", "Castro", "León", "andrea.castro@diagnostia.ec", ["CPU", "Impresora"]),
]

CLIENTES = [
    ("María Fernanda López", "0991234567", "maria.lopez@correo.ec", "0912345675"),
    ("Carlos Andrade", "0987766554", "carlos.andrade@correo.ec", None),
    ("Lucía Benítez", "0998877665", "lucia.benitez@correo.ec", "0923456784"),
    ("Jorge Mendoza", "0976655443", "jorge.mendoza@correo.ec", None),
    ("Paola Cedeño", "0965544332", "paola.cedeno@correo.ec", "0934567892"),
    ("Ricardo Villacís", "0954433221", "ricardo.villacis@correo.ec", None),
    ("Estefanía Ortiz", "0943322110", "estefania.ortiz@correo.ec", "0945678902"),
    ("Fernando Jaramillo", "0932211009", "fernando.jaramillo@correo.ec", "1790012345001"),
]

# (cliente, tipo, marca, modelo, color, serial, sintomas, tecnico, estado_final)
TICKETS = [
    (
        0,
        "Laptop",
        "Lenovo",
        "ThinkPad E14",
        "Negro",
        "PF3KJGH5",
        "No enciende; el cargador muestra luz pero la pantalla queda negra.",
        0,
        "RECIBIDO",
    ),
    (
        1,
        "Impresora",
        "Epson",
        "L3250",
        "Negro",
        "X8AB120044",
        "Las hojas salen con franjas y el color no corresponde.",
        1,
        "DIAGNOSTICO",
    ),
    (
        2,
        "Laptop",
        "HP",
        "Pavilion 15",
        "Plata",
        "5CD1234XYZ",
        "Se apaga sola a los diez minutos y se calienta mucho.",
        0,
        "EN_REPARACION",
    ),
    (
        3,
        "Monitor",
        "Samsung",
        "S24R350",
        "Negro",
        "ZZTK900321",
        "Parpadea la imagen y aparecen líneas verticales.",
        1,
        "PRUEBAS",
    ),
    (
        4,
        "CPU",
        "Dell",
        "OptiPlex 3080",
        "Negro",
        "DL3080PX01",
        "Reinicios constantes al abrir programas pesados.",
        3,
        "LISTO",
    ),
    (
        5,
        "Laptop",
        "Asus",
        "VivoBook 14",
        "Azul",
        "ASV14N0077",
        "El teclado no responde en varias teclas tras derrame de café.",
        2,
        "CANCELADO",
    ),
    (
        6,
        "Impresora",
        "Canon",
        "G3110",
        "Negro",
        "CNG3110556",
        "No toma el papel y marca error de atasco.",
        3,
        "DIAGNOSTICO",
    ),
    (
        7,
        "Monitor",
        "LG",
        "24MK430H",
        "Negro",
        "LG24MK8890",
        "No muestra imagen, solo la luz de encendido.",
        2,
        "RECIBIDO",
    ),
    (
        0,
        "CPU",
        "HP",
        "ProDesk 400",
        "Gris",
        "HPPD400G7A",
        "Hace ruido fuerte el ventilador y se congela el sistema.",
        3,
        "EN_REPARACION",
    ),
    (
        2,
        "Laptop",
        "Apple",
        "MacBook Air M1",
        "Dorado",
        "C02FK1AAQ6L4",
        "La batería dura menos de una hora.",
        2,
        "LISTO",
    ),
]


# Danio reportado de cada ticket de la demo (por serial), tomado del catalogo de la migracion 0004
DANIOS_DEMO = {
    "PF3KJGH5": "No enciende",
    "X8AB120044": "Impresión con franjas o manchas",
    "5CD1234XYZ": "Se calienta y se apaga",
    "ZZTK900321": "Líneas en la pantalla",
    "DL3080PX01": "Se reinicia o se apaga solo",
    "ASV14N0077": "Derrame de líquido",
    "CNG3110556": "No toma el papel",
    "LG24MK8890": "No muestra imagen",
    "HPPD400G7A": "Ventilador ruidoso",
    "C02FK1AAQ6L4": "Batería no carga o dura poco",
}


def foto_demo(color: tuple[int, int, int]) -> bytes:
    salida = io.BytesIO()
    Image.new("RGB", (640, 480), color).save(salida, format="JPEG")
    return salida.getvalue()


async def _tecnicos_demo(sesion: AsyncSession, adaptadores: Adaptadores, admin: Actor) -> list[Actor]:
    tipos = {t.tdi_nombre: t.tdi_id for t in await CatalogosRepositorio(sesion).tipos_activos()}
    servicio = TecnicosServicio(sesion, AvisosServicio(sesion, adaptadores.configuracion))
    actores = []
    for i, (nombres, primer, segundo, correo, especialidades) in enumerate(TECNICOS):
        creado = await servicio.crear(
            TecnicoEntrada(
                nombres=nombres,
                primer_apellido=primer,
                segundo_apellido=segundo,
                correo=correo,
                especialidades=[tipos[e] for e in especialidades],
            ),
            admin,
        )
        usuario = await sesion.get(Usuario, creado.tecnico.id)
        assert usuario is not None
        provisional = i == len(TECNICOS) - 1
        usuario.usr_hash_contrasena = hashear_contrasena("Temporal2026" if provisional else "Tecnico2026!")
        usuario.usr_debe_cambiar_contrasena = provisional
        actores.append(Actor(usuario))
    await sesion.commit()
    return actores


async def _ingreso_demo(
    sesion: AsyncSession, a: Adaptadores, correo: CorreoCaptura, datos: tuple[Any, ...], tecnicos: list[Actor]
) -> str:
    cli, tipo, marca, modelo, color, serial, sintomas, tec, _ = datos
    nombre, telefono, mail, identificacion = CLIENTES[cli]
    catalogos = CatalogosRepositorio(sesion)
    tipos = {t.tdi_nombre: t.tdi_id for t in await catalogos.tipos_activos()}
    marca_id = (await catalogos.marca_por_nombre(marca)).mar_id  # type: ignore[union-attr]
    nombre_danio = DANIOS_DEMO.get(serial, "")
    danio = next((d for d in await catalogos.danios(tipos[tipo]) if d.cda_nombre == nombre_danio), None)
    actor = tecnicos[tec]
    servicio = IngresoServicio(sesion, a, AvisosServicio(sesion, a.configuracion))
    # Las 3 zonas son obligatorias desde la v1.3: vista general, zona afectada y otra zona afectada
    fotos = [await servicio.subir_temporal(foto_demo((40 + 30 * p, 60, 90))) for p in (1, 2, 3)]
    formulario = FormularioIngreso(
        cliente=ClienteIngreso(
            nombre_completo=nombre, telefono=telefono, correo=mail, identificacion=identificacion
        ),
        equipo=EquipoIngreso(
            tipo_id=tipos[tipo], marca_id=marca_id, modelo=modelo, color=color, numero_serie=serial
        ),
        recepcion=RecepcionIngreso(
            sintomas=sintomas,
            condicion="Rayones leves en la carcasa",
            accesorios="Cargador",
            tecnico_id=actor.id,
            danio_id=danio.cda_id if danio else None,
            danio_otro=None if danio else (nombre_danio or "Revisión general"),
        ),
        fotos=[FotoIngreso(posicion=i + 1, clave=f.clave) for i, f in enumerate(fotos)],
    )
    confirmacion = await servicio.crear_confirmacion(formulario, actor)
    token = re.search(r"/confirmar-ingreso/([\w-]+)", correo.ultimo)
    assert token is not None
    await PublicoServicio(sesion, AvisosServicio(sesion, a.configuracion)).aceptar_ingreso(
        token.group(1), "127.0.0.1"
    )
    ticket = await servicio.guardar_ticket(confirmacion.id, actor)
    await sesion.commit()
    return ticket.tkt_codigo_seguimiento


async def _hasta_estado(
    a: Adaptadores, codigo: str, actor: Actor, destino: str, con_correccion: bool
) -> None:
    fabrica = fabrica_sesiones()
    async with fabrica() as sesion:
        avisos = AvisosServicio(sesion, a.configuracion)
        tickets = TicketsServicio(sesion, avisos)
        if destino == "RECIBIDO":
            return
        await tickets.avanzar_estado(codigo, "Inicio del diagnóstico", actor)
        diag = DiagnosticosServicio(sesion, tickets)
        solicitud = await diag.solicitar(
            codigo, SolicitudIAEntrada(tipo=TipoAnalisisIA.IMAGEN, imagenes=[1, 2]), actor
        )
        await sesion.commit()
    await ejecutar_analisis(solicitud.dia_id, fabrica, a)
    if destino == "DIAGNOSTICO":
        return
    async with fabrica() as sesion:
        avisos = AvisosServicio(sesion, a.configuracion)
        tickets = TicketsServicio(sesion, avisos)
        diag = DiagnosticosServicio(sesion, tickets)
        sugerencia = await diag.validar(solicitud.dia_id, "APROBADO", actor)
        await diag.guardar_final(
            codigo,
            DiagnosticoFinalEntrada(
                danio=sugerencia.danio or "Falla identificada",
                procedimiento=sugerencia.procedimiento or "Reparación",
                diagnostico_ia_id=solicitud.dia_id,
            ),
            actor,
        )
        ordenes = OrdenesServicio(sesion, tickets, avisos)
        publico = PublicoServicio(sesion, avisos)
        ticket = await tickets.obtener(codigo, actor)
        await _orden_demo(
            ordenes, codigo, actor, [("Diagnóstico y mano de obra", "35.00"), ("Repuesto principal", "60.00")]
        )
        if con_correccion:
            await _orden_demo(
                ordenes,
                codigo,
                actor,
                [
                    ("Diagnóstico y mano de obra", "35.00"),
                    ("Repuesto principal", "75.00"),
                    ("Pasta térmica", "8.50"),
                ],
            )
        version = 2 if con_correccion else 1
        await publico.responder(ticket.tkt_id, version, "RECHAZADA" if destino == "CANCELADO" else "ACEPTADA")
        for _ in range(
            ["EN_REPARACION", "PRUEBAS", "LISTO"].index(destino) + 1 if destino != "CANCELADO" else 0
        ):
            await tickets.avanzar_estado(codigo, None, actor)
        await sesion.commit()


async def _orden_demo(
    ordenes: OrdenesServicio, codigo: str, actor: Actor, lineas: list[tuple[str, str]]
) -> None:
    orden = await ordenes.crear_version(codigo, False, actor)
    entrada = [
        LineaEntrada(
            tipo=TipoItemOrden.MANO_OBRA if i == 0 else TipoItemOrden.REPUESTO,
            descripcion=d,
            cantidad=Decimal(1),
            precio_unitario=Decimal(p),
        )
        for i, (d, p) in enumerate(lineas)
    ]
    await ordenes.reemplazar_lineas(orden.id, entrada, actor)
    await ordenes.enviar(orden.id, actor)


async def cargar_demo() -> None:
    cfg = obtener_configuracion()
    if cfg.app_env != "development":
        sys.exit("cargar-demo solo se ejecuta con APP_ENV=development.")
    correo = CorreoCaptura()
    base = crear_adaptadores(cfg)
    a = Adaptadores(
        cfg,
        FalsoDiagnostico(),
        {**base.canales, CanalNotificacion.CORREO: correo},
        base.almacenamiento,
        base.pdf,
    )
    async with fabrica_sesiones()() as sesion:
        repo = UsuariosRepositorio(sesion)
        if await repo.por_nombre_usuario("mruizp"):
            sys.exit("Los datos de demostración ya están cargados.")
        admin = await repo.por_nombre_usuario("admin")
        if admin is None:
            admin = await repo.agregar(
                Usuario(
                    usr_nombre_usuario="admin",
                    usr_nombres="Administrador",
                    usr_primer_apellido="DiagnostIA",
                    usr_correo="admin@diagnostia.ec",
                    usr_hash_contrasena=hashear_contrasena("Admin2026!"),
                    usr_rol=RolUsuario.ADMINISTRADOR,
                    usr_debe_cambiar_contrasena=False,
                )
            )
            await sesion.commit()
        tecnicos = await _tecnicos_demo(sesion, a, Actor(admin))
        codigos = [await _ingreso_demo(sesion, a, correo, datos, tecnicos) for datos in TICKETS]
    correcciones = {2, 5}  # dos ordenes con dos versiones (la primera queda reemplazada)
    for i, (datos, codigo) in enumerate(zip(TICKETS, codigos, strict=True)):
        await _hasta_estado(a, codigo, tecnicos[datos[7]], datos[8], i in correcciones)
    await cerrar_motor()
    print("Datos de demostración cargados.\n")
    print("  Administrador : admin / Admin2026!")
    for (nombres, primer, segundo, *_), t in zip(TECNICOS, tecnicos, strict=True):
        clave = "Temporal2026 (provisional)" if t.usuario.usr_debe_cambiar_contrasena else "Tecnico2026!"
        print(f"  Técnico       : {t.usuario.usr_nombre_usuario} / {clave}  ({nombres} {primer} {segundo})")
    print("\n  Códigos de seguimiento (4 últimos dígitos del teléfono del cliente):")
    for datos, codigo in zip(TICKETS, codigos, strict=True):
        print(f"    {codigo}  {datos[8]:<14} {CLIENTES[datos[0]][1][-4:]}")


async def subir_archivos_locales() -> None:
    cfg = obtener_configuracion()
    adaptadores = crear_adaptadores(cfg)
    if not isinstance(adaptadores.almacenamiento, AlmacenamientoBD):
        print("El almacenamiento configurado no es 'bd' (Neon). Configura ALMACENAMIENTO_PROVEEDOR=bd.")
        await cerrar_motor()
        return
    print(f"Buscando archivos locales en {cfg.almacenamiento_ruta}...")
    subidos = await adaptadores.almacenamiento.sincronizar_desde_disco(cfg.almacenamiento_ruta)
    await cerrar_motor()
    print(f"Listo. Se subieron {subidos} archivos a la base de datos de Neon en la nube.")


async def respaldar() -> None:
    cfg = obtener_configuracion()
    if not cfg.respaldo_ruta:
        sys.exit("Los respaldos están desactivados: define RESPALDO_RUTA.")
    try:
        archivo = await RespaldosServicio(Path(cfg.respaldo_ruta), cfg.database_url).crear(ahora())
    except ErrorRespaldo as error:
        sys.exit(f"No se pudo crear el respaldo: {error}")
    print(f"Respaldo correcto y verificado: {archivo.name}")


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    sub = parser.add_subparsers(dest="comando", required=True)
    admin = sub.add_parser("crear-admin", help="Crea el administrador inicial")
    admin.add_argument("--usuario", required=True)
    admin.add_argument("--correo", required=True)
    admin.add_argument("--nombres", default="Administrador")
    admin.add_argument("--apellido", default="DiagnostIA")
    admin.add_argument("--contrasena", help="Si se omite, se pide por consola")
    sub.add_parser("cargar-demo", help="Carga datos de demostración (solo desarrollo)")
    sub.add_parser("subir-archivos-locales", help="Sube los archivos de storage/ a Neon en la nube")
    sub.add_parser("respaldar", help="Crea ahora un respaldo verificado de la base")
    args = parser.parse_args()
    if args.comando == "crear-admin":
        asyncio.run(crear_admin(args.usuario, args.correo, args.nombres, args.apellido, args.contrasena))
    elif args.comando == "respaldar":
        asyncio.run(respaldar())
    elif args.comando == "subir-archivos-locales":
        asyncio.run(subir_archivos_locales())
    else:
        asyncio.run(cargar_demo())


if __name__ == "__main__":
    main()
