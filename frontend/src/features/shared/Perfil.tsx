import { zodResolver } from "@hookform/resolvers/zod";
import { Camera, LogOut, Pencil } from "lucide-react";
import { useRef, useState } from "react";
import { useForm } from "react-hook-form";
import { useNavigate } from "react-router";
import { z } from "zod";

import { useCambiarContrasena, useCerrarSesion, useEditarPerfil, useSubirFotoPerfil, useUsuarioActual } from "@/api/hooks";
import type { Usuario } from "@/api/tipos";
import { Requisitos } from "@/features/auth/CambiarContrasena";
import { Alerta, Avatar, Boton, Campo, Cargando, EncabezadoPagina, Entrada, Etiqueta, Insignia, Panel, useAvisos } from "@/design-system";
import { contrasena, correo, nombreOpcional, nombrePersona } from "@/lib/validaciones";

const esquemaDatos = z.object({
  nombres: nombrePersona("tus nombres"),
  primer_apellido: nombrePersona("tu primer apellido", 60),
  segundo_apellido: nombreOpcional().optional(),
  correo,
});
type Datos = z.infer<typeof esquemaDatos>;

const esquemaClave = z
  .object({ actual: z.string().min(1, "Escribe tu contraseña actual."), nueva: contrasena, confirmacion: z.string() })
  .refine((d) => d.nueva === d.confirmacion, { message: "Las contraseñas no coinciden.", path: ["confirmacion"] });
type Clave = z.infer<typeof esquemaClave>;

function valoresDe(u: Usuario): Datos {
  return { nombres: u.nombres, primer_apellido: u.primer_apellido, segundo_apellido: u.segundo_apellido ?? "", correo: u.correo };
}

export default function Perfil() {
  const { data: usuario } = useUsuarioActual();
  const salir = useCerrarSesion();
  const navegar = useNavigate();
  if (!usuario) return <Cargando />;
  return (
    <>
      <EncabezadoPagina migas="Panel de control / Perfil" titulo="Perfil" descripcion="Actualiza tus datos y tu contraseña." />
      <div className="grid gap-4 lg:grid-cols-[320px_1fr]">
        <TarjetaUsuario usuario={usuario} alSalir={() => salir.mutate(undefined, { onSettled: () => navegar("/login", { replace: true }) })} />
        <div className="flex flex-col gap-4">
          <InformacionPersonal usuario={usuario} />
          <CambioClave />
        </div>
      </div>
    </>
  );
}

function TarjetaUsuario({ usuario, alSalir }: { usuario: Usuario; alSalir: () => void }) {
  const subir = useSubirFotoPerfil();
  const avisos = useAvisos();
  const entrada = useRef<HTMLInputElement>(null);
  return (
    <Panel>
      <div className="flex flex-col items-center text-center">
        <div className="relative">
          <Avatar nombre={usuario.nombre_completo} foto={usuario.foto_url} tamano={96} />
          <button
            type="button"
            aria-label="Cambiar foto"
            onClick={() => entrada.current?.click()}
            className="absolute right-0 bottom-0 flex size-9 items-center justify-center rounded-full border border-borde bg-superficie text-titulo hover:bg-superficie-2"
          >
            <Camera size={16} aria-hidden />
          </button>
          <input
            ref={entrada}
            type="file"
            aria-label="Subir foto de perfil"
            accept="image/jpeg,image/png,image/webp"
            className="sr-only"
            onChange={(e) => {
              const archivo = e.target.files?.[0];
              if (archivo)
                subir.mutate(archivo, {
                  onSuccess: () => avisos.mostrar("Foto actualizada"),
                  onError: (error) => avisos.mostrar(error.message, "peligro"),
                });
            }}
          />
        </div>
        <p className="mt-4 text-h2 font-semibold text-titulo">{usuario.nombre_completo}</p>
        <p className="text-sm text-suave">{usuario.rol === "ADMINISTRADOR" ? "Administrador" : "Técnico"} · <span className="codigo">{usuario.usuario}</span></p>
        <div className="mt-3">
          <Insignia tono="exito">Cuenta activa</Insignia>
        </div>
        {usuario.rol === "TECNICO" && (
          <div className="mt-5 w-full border-t border-borde-suave pt-4 text-left">
            <p className="eyebrow text-suave">Especialidades</p>
            <div className="mt-2 flex flex-wrap gap-1.5">
              {usuario.especialidades.map((e) => (
                <Etiqueta key={e.id}>{e.nombre}</Etiqueta>
              ))}
            </div>
            <p className="mt-2 text-sm text-suave">Asignadas por el administrador.</p>
          </div>
        )}
        <Boton variante="secundario" icono={LogOut} className="mt-6" bloque onClick={alSalir}>
          Cerrar sesión
        </Boton>
      </div>
    </Panel>
  );
}

function InformacionPersonal({ usuario }: { usuario: Usuario }) {
  const [editando, setEditando] = useState(false);
  const editar = useEditarPerfil();
  const avisos = useAvisos();
  const formulario = useForm<Datos>({ resolver: zodResolver(esquemaDatos), mode: "onTouched", values: valoresDe(usuario) });
  const { errors } = formulario.formState;
  const guardar = formulario.handleSubmit((d) =>
    editar.mutate(
      { ...d, segundo_apellido: d.segundo_apellido?.trim() || null },
      {
        onSuccess: () => {
          setEditando(false);
          avisos.mostrar("Cambios guardados");
        },
      },
    ),
  );
  return (
    <Panel
      titulo="Información personal"
      accion={
        !editando && (
          <Boton variante="secundario" tamano="sm" icono={Pencil} onClick={() => setEditando(true)}>
            Editar
          </Boton>
        )
      }
    >
      <form onSubmit={guardar} noValidate className="grid gap-4 sm:grid-cols-2">
        <Campo etiqueta="Nombres" error={errors.nombres?.message}>
          <Entrada readOnly={!editando} {...formulario.register("nombres")} />
        </Campo>
        <Campo etiqueta="Primer apellido" error={errors.primer_apellido?.message}>
          <Entrada readOnly={!editando} {...formulario.register("primer_apellido")} />
        </Campo>
        <Campo etiqueta="Segundo apellido" opcional error={errors.segundo_apellido?.message}>
          <Entrada readOnly={!editando} {...formulario.register("segundo_apellido")} />
        </Campo>
        <Campo etiqueta="Correo" error={errors.correo?.message}>
          <Entrada type="email" readOnly={!editando} {...formulario.register("correo")} />
        </Campo>
        {editar.error && (
          <div className="sm:col-span-2">
            <Alerta tono="peligro">{editar.error.message}</Alerta>
          </div>
        )}
        {editando && (
          <div className="flex justify-end gap-2 sm:col-span-2">
            <Boton
              variante="secundario"
              onClick={() => {
                formulario.reset(valoresDe(usuario));
                setEditando(false);
              }}
            >
              Cancelar
            </Boton>
            <Boton type="submit" cargando={editar.isPending}>
              Guardar cambios
            </Boton>
          </div>
        )}
      </form>
    </Panel>
  );
}

function CambioClave() {
  const cambiar = useCambiarContrasena();
  const avisos = useAvisos();
  const formulario = useForm<Clave>({ resolver: zodResolver(esquemaClave), mode: "onTouched", defaultValues: { actual: "", nueva: "", confirmacion: "" } });
  const { errors } = formulario.formState;
  const guardar = formulario.handleSubmit((d) =>
    cambiar.mutate(d, {
      onSuccess: () => {
        formulario.reset();
        avisos.mostrar("Contraseña actualizada. Cerramos tus demás sesiones.");
      },
    }),
  );
  return (
    <Panel titulo="Contraseña">
      <form onSubmit={guardar} noValidate className="grid gap-4 sm:grid-cols-3">
        <Campo etiqueta="Contraseña actual" error={errors.actual?.message}>
          <Entrada type="password" autoComplete="current-password" {...formulario.register("actual")} />
        </Campo>
        <Campo etiqueta="Nueva contraseña" error={errors.nueva?.message}>
          <Entrada type="password" autoComplete="new-password" {...formulario.register("nueva")} />
        </Campo>
        <Campo etiqueta="Confirmar" error={errors.confirmacion?.message}>
          <Entrada type="password" autoComplete="new-password" {...formulario.register("confirmacion")} />
        </Campo>
        <div className="sm:col-span-3">
          <Requisitos valor={formulario.watch("nueva")} />
        </div>
        {cambiar.error && (
          <div className="sm:col-span-3">
            <Alerta tono="peligro">{cambiar.error.message}</Alerta>
          </div>
        )}
        <div className="flex justify-end sm:col-span-3">
          <Boton type="submit" cargando={cambiar.isPending}>
            Actualizar contraseña
          </Boton>
        </div>
      </form>
    </Panel>
  );
}
