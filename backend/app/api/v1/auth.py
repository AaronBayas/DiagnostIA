"""Acceso, perfil, catalogos, notificaciones internas y archivos del personal."""

from fastapi import APIRouter, Query, Request, Response, UploadFile
from fastapi.responses import Response as RespuestaBinaria

from app.api.deps import (
    COOKIE_RENOVACION,
    AdaptadoresDep,
    Personal,
    PersonalPendiente,
    Sesion,
    cerrar_sesion,
    emitir_sesion,
    usuario_de_token,
)
from app.core.config import MAX_BYTES_FOTO
from app.core.errores import NoEncontradoError
from app.models import Usuario
from app.repositories.catalogos import CatalogosRepositorio
from app.schemas.auth import CambioContrasenaEntrada, LoginEntrada, PerfilEntrada, UsuarioActualSalida
from app.schemas.comun import MarcaSalida, Ok, TipoSalida
from app.schemas.tickets import BandejaSalida
from app.services.auth import AuthServicio
from app.services.supervision import SupervisionServicio

router = APIRouter(tags=["acceso"])


@router.post("/auth/login", response_model=UsuarioActualSalida)
async def iniciar_sesion(entrada: LoginEntrada, respuesta: Response, sesion: Sesion) -> UsuarioActualSalida:
    servicio = AuthServicio(sesion)
    usuario = await servicio.iniciar_sesion(entrada.usuario, entrada.contrasena)
    emitir_sesion(respuesta, usuario)
    return await servicio.usuario_actual(usuario)


@router.post("/auth/logout", response_model=Ok)
async def salir(respuesta: Response, _: PersonalPendiente) -> Ok:
    cerrar_sesion(respuesta)
    return Ok()


@router.post("/auth/refresh", response_model=UsuarioActualSalida)
async def renovar(request: Request, respuesta: Response, sesion: Sesion) -> UsuarioActualSalida:
    usuario = await usuario_de_token(sesion, request.cookies.get(COOKIE_RENOVACION), "renovacion")
    emitir_sesion(respuesta, usuario)
    return await AuthServicio(sesion).usuario_actual(usuario)


@router.get("/auth/me", response_model=UsuarioActualSalida)
async def yo(actor: PersonalPendiente, sesion: Sesion) -> UsuarioActualSalida:
    return await AuthServicio(sesion).usuario_actual(actor.usuario)


@router.post("/auth/cambiar-contrasena", response_model=UsuarioActualSalida)
async def cambiar_contrasena(
    entrada: CambioContrasenaEntrada, respuesta: Response, actor: PersonalPendiente, sesion: Sesion
) -> UsuarioActualSalida:
    servicio = AuthServicio(sesion)
    usuario = await servicio.cambiar_contrasena(actor.usuario, entrada)
    await sesion.flush()
    emitir_sesion(respuesta, usuario)  # las demas sesiones quedan revocadas por el nuevo sello
    return await servicio.usuario_actual(usuario)


@router.get("/perfil", response_model=UsuarioActualSalida)
async def ver_perfil(actor: Personal, sesion: Sesion) -> UsuarioActualSalida:
    return await AuthServicio(sesion).usuario_actual(actor.usuario)


@router.patch("/perfil", response_model=UsuarioActualSalida)
async def editar_perfil(entrada: PerfilEntrada, actor: Personal, sesion: Sesion) -> UsuarioActualSalida:
    servicio = AuthServicio(sesion)
    return await servicio.usuario_actual(await servicio.actualizar_perfil(actor.usuario, entrada))


@router.post("/perfil/foto", response_model=UsuarioActualSalida)
async def subir_foto(
    archivo: UploadFile, actor: Personal, sesion: Sesion, a: AdaptadoresDep
) -> UsuarioActualSalida:
    contenido = await archivo.read(MAX_BYTES_FOTO + 1)
    usuario = await AuthServicio.guardar_foto(actor.usuario, contenido, a.almacenamiento)
    return await AuthServicio(sesion).usuario_actual(usuario)


@router.get("/archivos/usuarios/{usr_id}/foto")
async def foto_usuario(usr_id: int, _: Personal, sesion: Sesion, a: AdaptadoresDep) -> RespuestaBinaria:
    usuario = await sesion.get(Usuario, usr_id)
    if usuario is None or not usuario.usr_foto_clave:
        raise NoEncontradoError("Sin foto.")
    contenido = await a.almacenamiento.leer(usuario.usr_foto_clave)
    tipo = (
        "image/png"
        if usuario.usr_foto_clave.endswith("png")
        else "image/webp"
        if usuario.usr_foto_clave.endswith("webp")
        else "image/jpeg"
    )
    return RespuestaBinaria(contenido, media_type=tipo, headers={"Cache-Control": "private, max-age=86400"})


@router.get("/catalogos/tipos-dispositivo", response_model=list[TipoSalida])
async def tipos(_: Personal, sesion: Sesion) -> list[TipoSalida]:
    return [
        TipoSalida(id=t.tdi_id, nombre=t.tdi_nombre)
        for t in await CatalogosRepositorio(sesion).tipos_activos()
    ]


@router.get("/catalogos/marcas", response_model=list[MarcaSalida])
async def marcas(
    _: Personal, sesion: Sesion, q: str | None = Query(default=None, max_length=80)
) -> list[MarcaSalida]:
    return [
        MarcaSalida(id=m.mar_id, nombre=m.mar_nombre) for m in await CatalogosRepositorio(sesion).marcas(q)
    ]


@router.get("/notificaciones", response_model=BandejaSalida)
async def notificaciones(
    actor: Personal, sesion: Sesion, pagina: int = Query(default=1, ge=1)
) -> BandejaSalida:
    return await SupervisionServicio(sesion).bandeja(actor, pagina)


@router.post("/notificaciones/leer-todas", response_model=Ok)
async def leer_todas(actor: Personal, sesion: Sesion) -> Ok:
    await SupervisionServicio(sesion).marcar_leidas(actor)
    return Ok()


@router.post("/notificaciones/{nus_id}/leer", response_model=Ok)
async def leer(nus_id: int, actor: Personal, sesion: Sesion) -> Ok:
    await SupervisionServicio(sesion).marcar_leidas(actor, nus_id)
    return Ok()


@router.get("/contadores", response_model=dict[str, int])
async def contadores(actor: Personal, sesion: Sesion) -> dict[str, int]:
    return {"tickets_activos": await SupervisionServicio(sesion).contador_activos(actor)}
