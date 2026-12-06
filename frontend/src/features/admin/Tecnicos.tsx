import { zodResolver } from "@hookform/resolvers/zod";
import { Check, Copy, KeyRound, MailCheck, MailWarning, Pencil, Trash2, UserPlus, Users } from "lucide-react";
import { useState } from "react";
import { Controller, useForm } from "react-hook-form";
import { z } from "zod";

import { api } from "@/api/cliente";
import { useEstadoTecnico, useGuardarTecnico, useTecnicos, useTipos, useUsuarioSugerido } from "@/api/hooks";
import type { Tecnico, TecnicoCreado } from "@/api/tipos";
import {
  Alerta,
  Avatar,
  Boton,
  BotonIcono,
  Campo,
  Casilla,
  DialogoConfirmar,
  EncabezadoPagina,
  Entrada,
  EstadoError,
  EstadoVacio,
  Esqueleto,
  Etiqueta,
  Interruptor,
  Modal,
  Panel,
  Tabla,
  useAvisos,
} from "@/design-system";
import { correo, nombreOpcional, nombrePersona } from "@/lib/validaciones";

import { DialogoTicketsTecnico } from "./Dashboard";

const esquema = z.object({
  nombres: nombrePersona("los nombres"),
  primer_apellido: nombrePersona("el primer apellido", 60),
  segundo_apellido: nombreOpcional(),
  correo,
  especialidades: z.array(z.number()).min(1, "Elige al menos una especialidad."),
  foto: z.instanceof(File).nullable().optional(),
});
type Datos = z.infer<typeof esquema>;

export default function Tecnicos() {
  const tecnicos = useTecnicos();
  const [editar, setEditar] = useState<Tecnico | "nuevo" | null>(null);
  const [eliminar, setEliminar] = useState<Tecnico | null>(null);
  const [bloqueado, setBloqueado] = useState<Tecnico | null>(null);
  const [confirmarEstado, setConfirmarEstado] = useState<Tecnico | null>(null);
  const [verTickets, setVerTickets] = useState<{ id: number; nombre: string } | null>(null);
  const estado = useEstadoTecnico();
  const avisos = useAvisos();
  const lista = tecnicos.data ?? [];
  const activos = lista.filter((t) => t.estado === "ACTIVO").length;

  const alternar = (t: Tecnico) => {
    if (t.estado === "ACTIVO" && t.tickets_activos > 0) setBloqueado(t);
    else setConfirmarEstado(t);
  };

  return (
    <>
      <EncabezadoPagina
        migas="Panel de control / Técnicos"
        titulo="Técnicos"
        descripcion="Credenciales y especialidades del equipo técnico."
        accion={<Boton icono={UserPlus} onClick={() => setEditar("nuevo")}>Nuevo técnico</Boton>}
      />
      <Panel titulo="Equipo técnico" subtitulo={tecnicos.data ? `${activos} activos de ${lista.length} integrantes` : undefined} cuerpoClassName="p-3 md:p-0">
        {tecnicos.isLoading && <Esqueleto className="m-4 h-48" />}
        {tecnicos.error && <EstadoError error={tecnicos.error} alReintentar={() => void tecnicos.refetch()} />}
        {tecnicos.data && (
          <Tabla
            filas={lista}
            clave={(t) => t.id}
            vacio={<EstadoVacio icono={Users} titulo="Aún no hay técnicos" accion={<Boton icono={UserPlus} onClick={() => setEditar("nuevo")}>Nuevo técnico</Boton>} />}
            columnas={[
              {
                id: "nombre",
                titulo: "Nombre",
                celda: (t) => (
                  <span className="flex items-center gap-3">
                    <Avatar nombre={t.nombre_completo} foto={t.foto_url} tamano={36} />
                    <span className="font-medium text-titulo">{t.nombre_completo}</span>
                  </span>
                ),
              },
              { id: "usuario", titulo: "Usuario", celda: (t) => <span className="codigo">{t.usuario}</span> },
              { id: "correo", titulo: "Correo", celda: (t) => <span className="text-sm">{t.correo}</span> },
              { id: "esp", titulo: "Especialidades", celda: (t) => <span className="flex flex-wrap gap-1">{t.especialidades.map((e) => <Etiqueta key={e.id}>{e.nombre}</Etiqueta>)}</span> },
              { id: "tickets", titulo: "Tickets activos", derecha: true, celda: (t) => t.tickets_activos },
              {
                id: "estado",
                titulo: "Estado",
                celda: (t) => (
                  <span className="flex items-center gap-2">
                    <Interruptor activo={t.estado === "ACTIVO"} etiqueta={`Activar o inactivar a ${t.nombre_completo}`} alCambiar={() => alternar(t)} />
                    <span className="text-sm text-suave">{t.estado === "ACTIVO" ? "Activo" : "Inactivo"}</span>
                  </span>
                ),
              },
              {
                id: "acciones",
                titulo: "Acciones",
                celda: (t) => (
                  <span className="flex gap-1">
                    <BotonIcono icono={Pencil} etiqueta={`Editar a ${t.nombre_completo}`} tamano="sm" onClick={() => setEditar(t)} />
                    <BotonIcono icono={Trash2} etiqueta={`Eliminar a ${t.nombre_completo}`} tono="peligro" tamano="sm" onClick={() => setEliminar(t)} />
                  </span>
                ),
              },
            ]}
            tarjeta={(t) => (
              <div className="flex flex-col gap-2">
                <div className="flex items-center gap-3">
                  <Avatar nombre={t.nombre_completo} foto={t.foto_url} tamano={36} />
                  <div className="min-w-0 flex-1">
                    <p className="truncate font-medium text-titulo">{t.nombre_completo}</p>
                    <p className="codigo text-sm">{t.usuario}</p>
                  </div>
                  <Interruptor activo={t.estado === "ACTIVO"} etiqueta={`Activar o inactivar a ${t.nombre_completo}`} alCambiar={() => alternar(t)} />
                </div>
                <div className="flex flex-wrap gap-1">{t.especialidades.map((e) => <Etiqueta key={e.id}>{e.nombre}</Etiqueta>)}</div>
                <div className="flex items-center justify-between text-sm text-suave">
                  <span>{t.tickets_activos} tickets activos</span>
                  <span className="flex gap-1">
                    <BotonIcono icono={Pencil} etiqueta={`Editar a ${t.nombre_completo}`} tamano="sm" onClick={() => setEditar(t)} />
                    <BotonIcono icono={Trash2} etiqueta={`Eliminar a ${t.nombre_completo}`} tono="peligro" tamano="sm" onClick={() => setEliminar(t)} />
                  </span>
                </div>
              </div>
            )}
          />
        )}
      </Panel>

      {editar && <DialogoTecnico tecnico={editar === "nuevo" ? null : editar} alCerrar={() => setEditar(null)} />}

      <DialogoConfirmar
        abierto={confirmarEstado !== null}
        alCerrar={() => setConfirmarEstado(null)}
        titulo={confirmarEstado?.estado === "ACTIVO" ? "¿Inactivar al técnico?" : "¿Activar al técnico?"}
        textoConfirmar={confirmarEstado?.estado === "ACTIVO" ? "Inactivar" : "Activar"}
        cargando={estado.isPending}
        alConfirmar={() =>
          confirmarEstado &&
          estado.mutate(
            { id: confirmarEstado.id, estado: confirmarEstado.estado === "ACTIVO" ? "INACTIVO" : "ACTIVO" },
            {
              onSuccess: () => {
                avisos.mostrar("Estado actualizado");
                setConfirmarEstado(null);
              },
              onError: (e) => avisos.mostrar(e.message, "peligro"),
            },
          )
        }
      >
        {confirmarEstado?.estado === "ACTIVO"
          ? `${confirmarEstado?.nombre_completo} no podrá ingresar ni recibir nuevos ingresos.`
          : `${confirmarEstado?.nombre_completo} podrá ingresar y recibir ingresos de nuevo.`}
      </DialogoConfirmar>

      <Modal
        abierto={bloqueado !== null}
        alCerrar={() => setBloqueado(null)}
        titulo="No se puede desactivar"
        ancho="sm"
        pie={
          <>
            <Boton variante="secundario" onClick={() => bloqueado && (setVerTickets({ id: bloqueado.id, nombre: bloqueado.nombre_completo }), setBloqueado(null))}>
              Ver sus tickets
            </Boton>
            <Boton onClick={() => setBloqueado(null)}>Entendido</Boton>
          </>
        }
      >
        <p>Reasigna o finaliza sus {bloqueado?.tickets_activos} tickets activos antes de desactivarlo.</p>
      </Modal>

      <DialogoEliminar tecnico={eliminar} alCerrar={() => setEliminar(null)} alVerTickets={(t) => setVerTickets({ id: t.id, nombre: t.nombre_completo })} />
      <DialogoTicketsTecnico tecnico={verTickets} alCerrar={() => setVerTickets(null)} />
    </>
  );
}

function DialogoEliminar({ tecnico, alCerrar, alVerTickets }: { tecnico: Tecnico | null; alCerrar: () => void; alVerTickets: (t: Tecnico) => void }) {
  const estado = useEstadoTecnico();
  const avisos = useAvisos();
  if (!tecnico) return null;
  if (tecnico.tickets_activos > 0) {
    return (
      <Modal
        abierto
        alCerrar={alCerrar}
        titulo="No se puede eliminar"
        ancho="sm"
        pie={
          <>
            <Boton variante="secundario" onClick={() => (alVerTickets(tecnico), alCerrar())}>
              Ver sus tickets
            </Boton>
            <Boton onClick={alCerrar}>Entendido</Boton>
          </>
        }
      >
        <p>
          {tecnico.nombre_completo} tiene {tecnico.tickets_activos} tickets activos. Reasígnalos o finalízalos antes de eliminar su acceso.
        </p>
      </Modal>
    );
  }
  return (
    <DialogoConfirmar
      abierto
      peligro
      alCerrar={alCerrar}
      titulo="Eliminar técnico"
      textoConfirmar="Eliminar acceso"
      cargando={estado.isPending}
      alConfirmar={() =>
        estado.mutate(
          { id: tecnico.id, estado: "ELIMINADO" },
          { onSuccess: () => (avisos.mostrar("Acceso eliminado"), alCerrar()), onError: (e) => avisos.mostrar(e.message, "peligro") },
        )
      }
    >
      ¿Eliminar el acceso de {tecnico.nombre_completo}? Su historial se conserva.
    </DialogoConfirmar>
  );
}

function DialogoTecnico({ tecnico, alCerrar }: { tecnico: Tecnico | null; alCerrar: () => void }) {
  const tipos = useTipos();
  const guardar = useGuardarTecnico();
  const avisos = useAvisos();
  const [creado, setCreado] = useState<TecnicoCreado | null>(null);
  const [vista, setVista] = useState<string | null>(tecnico?.foto_url ?? null);
  const formulario = useForm<Datos>({
    resolver: zodResolver(esquema),
    mode: "onTouched",
    defaultValues: {
      nombres: tecnico?.nombres ?? "",
      primer_apellido: tecnico?.primer_apellido ?? "",
      segundo_apellido: tecnico?.segundo_apellido ?? "",
      correo: tecnico?.correo ?? "",
      especialidades: tecnico?.especialidades.map((e) => e.id) ?? [],
      foto: null,
    },
  });
  const { errors } = formulario.formState;
  const [nombres, primer, segundo] = formulario.watch(["nombres", "primer_apellido", "segundo_apellido"]);
  const sugerido = useUsuarioSugerido(tecnico ? "" : nombres, primer, segundo);

  if (creado) return <CredencialesCreadas creado={creado} alCerrar={alCerrar} />;

  const enviar = formulario.handleSubmit(({ foto, ...datos }) =>
    guardar.mutate(
      { id: tecnico?.id, datos: { ...datos, segundo_apellido: datos.segundo_apellido || null } },
      {
        onSuccess: async (respuesta) => {
          const id = "contrasena_provisional" in respuesta ? respuesta.tecnico.id : respuesta.id;
          if (foto) await api.subir(`/admin/tecnicos/${id}/foto`, foto).catch(() => avisos.mostrar("El técnico se guardó, pero la foto no se pudo subir.", "peligro"));
          if ("contrasena_provisional" in respuesta) setCreado(respuesta);
          else {
            avisos.mostrar("Técnico actualizado");
            alCerrar();
          }
        },
      },
    ),
  );

  return (
    <Modal
      abierto
      alCerrar={alCerrar}
      titulo={tecnico ? "Editar técnico" : "Nuevo técnico"}
      ancho="lg"
      pie={
        <>
          <Boton variante="secundario" onClick={alCerrar}>
            Cancelar
          </Boton>
          <Boton onClick={() => void enviar()} cargando={guardar.isPending}>
            {tecnico ? "Guardar cambios" : "Crear técnico"}
          </Boton>
        </>
      }
    >
      <form onSubmit={enviar} noValidate className="grid gap-4 sm:grid-cols-2">
        <Campo etiqueta="Nombres" error={errors.nombres?.message}>
          <Entrada autoComplete="off" {...formulario.register("nombres")} />
        </Campo>
        <Campo etiqueta="Correo" error={errors.correo?.message}>
          <Entrada type="email" autoComplete="off" {...formulario.register("correo")} />
        </Campo>
        <Campo etiqueta="Primer apellido" error={errors.primer_apellido?.message}>
          <Entrada autoComplete="off" {...formulario.register("primer_apellido")} />
        </Campo>
        <Campo etiqueta="Segundo apellido" opcional error={errors.segundo_apellido?.message}>
          <Entrada autoComplete="off" {...formulario.register("segundo_apellido")} />
        </Campo>
        {!tecnico && (
          <Campo etiqueta="Usuario generado" ayuda="Inicial del nombre + primer apellido + inicial del segundo apellido">
            <Entrada readOnly value={sugerido.data?.usuario ?? ""} className="codigo" />
          </Campo>
        )}
        <Controller
          control={formulario.control}
          name="foto"
          render={({ field }) => (
            <Campo etiqueta="Foto" opcional ayuda="JPG, PNG o WEBP, hasta 8 MB.">
              <div className="flex items-center gap-3">
                <Avatar nombre={nombres || "?"} foto={vista} tamano={44} />
                <input
                  type="file"
                  aria-label="Foto del técnico"
                  accept="image/jpeg,image/png,image/webp"
                  className="text-sm file:mr-3 file:rounded-boton file:border file:border-borde file:bg-superficie file:px-3 file:py-1.5 file:text-titulo"
                  onChange={(e) => {
                    const archivo = e.target.files?.[0] ?? null;
                    field.onChange(archivo);
                    setVista(archivo ? URL.createObjectURL(archivo) : null);
                  }}
                />
              </div>
            </Campo>
          )}
        />
        <fieldset className="sm:col-span-2">
          <legend className="text-sm font-medium text-titulo">Especialidades</legend>
          <Controller
            control={formulario.control}
            name="especialidades"
            render={({ field }) => (
              <div className="mt-2 grid grid-cols-2 gap-3 sm:grid-cols-4">
                {tipos.data?.map((t) => (
                  <Casilla
                    key={t.id}
                    etiqueta={t.nombre}
                    checked={field.value.includes(t.id)}
                    onChange={(e) => field.onChange(e.target.checked ? [...field.value, t.id] : field.value.filter((v) => v !== t.id))}
                  />
                ))}
              </div>
            )}
          />
          {errors.especialidades && (
            <p role="alert" className="mt-1 text-sm text-peligro">
              {errors.especialidades.message}
            </p>
          )}
        </fieldset>
        {guardar.error && (
          <div className="sm:col-span-2">
            <Alerta tono="peligro">{guardar.error.message}</Alerta>
          </div>
        )}
      </form>
    </Modal>
  );
}

function CredencialesCreadas({ creado, alCerrar }: { creado: TecnicoCreado; alCerrar: () => void }) {
  const [copiado, setCopiado] = useState(false);
  const texto = `${creado.tecnico.usuario} / ${creado.contrasena_provisional}`;
  return (
    <Modal abierto alCerrar={alCerrar} titulo="Técnico creado" ancho="sm" pie={<Boton onClick={alCerrar}>Finalizar</Boton>}>
      <div className="flex flex-col gap-4">
        <div className="rounded-boton border border-borde bg-superficie-2 p-4">
          <p className="text-sm text-suave">Usuario</p>
          <p className="codigo text-h3">{creado.tecnico.usuario}</p>
          <p className="mt-3 text-sm text-suave">Contraseña provisional</p>
          <p className="codigo text-h3">{creado.contrasena_provisional}</p>
        </div>
        <Boton
          variante="secundario"
          icono={copiado ? Check : Copy}
          onClick={() =>
            void navigator.clipboard?.writeText(texto).then(() => {
              setCopiado(true);
              window.setTimeout(() => setCopiado(false), 2500);
            })
          }
        >
          {copiado ? "Copiado" : "Copiar credenciales"}
        </Boton>
        {creado.correo_enviado ? (
          <Alerta tono="exito" icono={MailCheck}>
            Enviamos un correo de bienvenida con estas credenciales a {creado.tecnico.correo}.
          </Alerta>
        ) : (
          <Alerta tono="advertencia" icono={MailWarning}>
            No pudimos enviar el correo de bienvenida a {creado.tecnico.correo}. Entrégale estas credenciales personalmente.
          </Alerta>
        )}
        <Alerta tono="advertencia" icono={KeyRound}>
          Esta contraseña se mostrará una sola vez en esta pantalla. Al ingresar por primera vez deberá cambiarla.
        </Alerta>
      </div>
    </Modal>
  );
}
