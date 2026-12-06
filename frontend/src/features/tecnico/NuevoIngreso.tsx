import { zodResolver } from "@hookform/resolvers/zod";
import { Camera, History, RefreshCw, Trash2, Upload, UserCheck } from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Controller, useForm, type UseFormRegisterReturn, type UseFormReturn } from "react-hook-form";
import { useNavigate } from "react-router";
import { z } from "zod";

import {
  useBuscarCliente,
  useBuscarSerial,
  useDanios,
  useDisponibles,
  useMarcas,
  useRegistrarIngreso,
  useSubirTemporal,
  useTipos,
} from "@/api/hooks";
import type { Formulario } from "@/api/tipos";
import {
  Alerta,
  AreaTexto,
  Boton,
  Campo,
  DialogoConfirmar,
  EncabezadoPagina,
  Entrada,
  Insignia,
  InsigniaEstado,
  Panel,
  PanelLateral,
  Selector,
  SelectorBuscable,
  cx,
  useAvisos,
} from "@/design-system";
import { fecha } from "@/lib/formato";
import { color, correo, tienePalabras, identificacion, MENSAJE_DESCRIBIR, marcaNueva, modelo, nombrePersona, serie, telefono, textoOpcional } from "@/lib/validaciones";

import { BarraGuardarIngreso, avisoCorreo } from "./BarraGuardarIngreso";
import { CamaraFoto, camaraDisponible, usaCamaraNativa } from "./CamaraFoto";
import { TecnicoResponsable } from "./TecnicoResponsable";

const OTRA_MARCA = "otra";
const LARGO_DOCUMENTO = { CEDULA: 10, RUC: 13 } as const;

/** Deja solo digitos al escribir o pegar, hasta `largo`: las letras ni siquiera aparecen en el campo. */
function soloDigitos(registro: UseFormRegisterReturn, largo: number): UseFormRegisterReturn {
  return {
    ...registro,
    onChange: (e: { target: { value: string } }) => {
      e.target.value = e.target.value.replace(/\D/g, "").slice(0, largo);
      return registro.onChange(e);
    },
  };
}
const OTRO_DANIO = "otro";
/** Tres fotos obligatorias, cada una desde un angulo distinto: la IA las analiza junto con el formulario. */
const ZONAS = [
  { posicion: 1, zona: "Vista general", ayuda: "El equipo completo" },
  { posicion: 2, zona: "Zona afectada", ayuda: "De cerca, donde está el daño" },
  { posicion: 3, zona: "Otra zona afectada", ayuda: "Otro ángulo del daño" },
];
const MENSAJE_FOTOS = "Agrega las 3 fotos: vista general, zona afectada y otra zona afectada.";

const esquema = z
  .object({
    nombre: nombrePersona("el nombre completo", 100, 3),
    telefono,
    correo,
    identificacion,
    documento: z.enum(["CEDULA", "RUC"]),
    tipo: z.string().min(1, "Elige el tipo de equipo."),
    marca: z.string().min(1, "Elige la marca."),
    marcaNueva,
    modelo,
    color,
    serial: serie,
    danio: z.string().min(1, "Elige el daño reportado."),
    danioOtro: textoOpcional(255),
    sintomas: z.string().trim().min(10, "Describe los síntomas con al menos 10 caracteres.").refine((v) => tienePalabras(v), MENSAJE_DESCRIBIR),
    condicion: textoOpcional(2000),
    accesorios: textoOpcional(1000),
    tecnico: z.string().min(1, "Elige el técnico responsable."),
    fotos: z.array(z.object({ posicion: z.number(), clave: z.string(), vista: z.string() })).min(ZONAS.length, MENSAJE_FOTOS),
  })
  // Cedula de 10 digitos o RUC de 13, segun lo elegido; la validez de los digitos la revisa `identificacion`
  .refine((d) => !d.identificacion || d.identificacion.length === LARGO_DOCUMENTO[d.documento], (d) => ({
    message: d.documento === "RUC" ? "El RUC tiene 13 dígitos." : "La cédula tiene 10 dígitos.",
    path: ["identificacion"],
  }))
  .refine((d) => d.marca !== OTRA_MARCA || d.marcaNueva.length >= 2, { message: "Escribe la nueva marca.", path: ["marcaNueva"] })
  .refine((d) => d.danio !== OTRO_DANIO || d.danioOtro.length >= 3, { message: "Describe el daño que reporta el cliente.", path: ["danioOtro"] });
type Datos = z.infer<typeof esquema>;

const VACIO: Datos = {
  nombre: "", telefono: "", correo: "", identificacion: "", documento: "CEDULA", tipo: "", marca: "", marcaNueva: "", modelo: "", color: "",
  serial: "", danio: "", danioOtro: "", sintomas: "", condicion: "", accesorios: "", tecnico: "", fotos: [],
};

function aFormulario(d: Datos): Formulario {
  const nulo = (v: string) => (v.trim() ? v.trim() : null);
  return {
    cliente: { nombre_completo: d.nombre, telefono: d.telefono, correo: d.correo, identificacion: nulo(d.identificacion ?? "") },
    equipo: {
      tipo_id: Number(d.tipo),
      marca_id: d.marca === OTRA_MARCA ? null : Number(d.marca),
      marca_nueva: d.marca === OTRA_MARCA ? d.marcaNueva : null,
      modelo: nulo(d.modelo),
      color: nulo(d.color),
      numero_serie: nulo(d.serial),
    },
    recepcion: {
      sintomas: d.sintomas,
      condicion: nulo(d.condicion),
      accesorios: nulo(d.accesorios),
      tecnico_id: Number(d.tecnico),
      danio_id: d.danio && d.danio !== OTRO_DANIO ? Number(d.danio) : null,
      danio_otro: d.danio === OTRO_DANIO ? nulo(d.danioOtro) : null,
    },
    fotos: d.fotos.map(({ posicion, clave }) => ({ posicion, clave })),
  };
}

export default function NuevoIngreso() {
  const navegar = useNavigate();
  const avisos = useAvisos();
  const [descartar, setDescartar] = useState(false);
  const formulario = useForm<Datos>({ resolver: zodResolver(esquema), mode: "onTouched", defaultValues: VACIO });
  const registrar = useRegistrarIngreso();

  // v1.8: el cliente acepta los terminos en el local; el ingreso se guarda de una vez y le llega una copia por correo
  const guardar = formulario.handleSubmit((datos) =>
    registrar.mutate(aFormulario(datos), {
      onSuccess: (salida) => {
        const aviso = avisoCorreo(salida);
        avisos.mostrar(aviso.texto, aviso.tono);
        navegar(`/tecnico/ingreso-creado/${salida.codigo}`, { replace: true });
      },
    }),
  );

  return (
    <>
      <EncabezadoPagina
        migas="Panel de control / Nuevo ingreso"
        titulo="Nuevo ingreso"
        descripcion="Registra el equipo; el cliente recibe por correo una copia de los datos y de los términos."
        accion={<Insignia tono="neutro">Estado inicial: Recibido</Insignia>}
      />
      <form onSubmit={(e) => e.preventDefault()} noValidate className="pb-48">
        <fieldset disabled={registrar.isPending} className="grid gap-4 xl:grid-cols-2">
          <legend className="sr-only">Datos del ingreso</legend>
          <SeccionCliente f={formulario} />
          <SeccionEquipo f={formulario} />
          <SeccionRecepcion f={formulario} />
          <SeccionFotos f={formulario} />
        </fieldset>
      </form>

      <div className="fixed inset-x-0 bottom-0 z-20 border-t border-borde bg-superficie/95 backdrop-blur lg:left-64">
        <BarraGuardarIngreso
          cargando={registrar.isPending}
          error={registrar.error?.message}
          alCancelar={() => (formulario.formState.isDirty ? setDescartar(true) : navegar("/tecnico"))}
          alGuardar={() => void guardar()}
        />
      </div>

      <DialogoConfirmar
        abierto={descartar}
        alCerrar={() => setDescartar(false)}
        alConfirmar={() => navegar("/tecnico")}
        titulo="¿Descartar el ingreso?"
        textoConfirmar="Descartar"
        textoCancelar="Seguir editando"
        peligro
      >
        Se perderán los datos escritos.
      </DialogoConfirmar>
    </>
  );
}

function Numero({ n }: { n: number }) {
  return <span className="mr-2 inline-flex size-6 items-center justify-center rounded-full bg-acento-suave text-sm font-semibold text-acento-texto">{n}</span>;
}

type SeccionProps = { f: UseFormReturn<Datos> };

function SeccionCliente({ f }: SeccionProps) {
  const { errors } = f.formState;
  const [id, tel, documento] = f.watch(["identificacion", "telefono", "documento"]);
  const largo = LARGO_DOCUMENTO[documento];
  const encontrado = useBuscarCliente(id ?? "", tel);
  const nombre = f.watch("nombre");
  const sugerido = encontrado.data && encontrado.data.nombre_completo !== nombre ? encontrado.data : null;
  return (
    <Panel titulo={<><Numero n={1} />Cliente</>} subtitulo="Datos de contacto">
      <div className="grid gap-4 sm:grid-cols-2">
        <Campo etiqueta="Nombre completo" error={errors.nombre?.message} className="sm:col-span-2">
          <Entrada autoComplete="off" {...f.register("nombre")} />
        </Campo>
        <Campo etiqueta="Teléfono / WhatsApp" error={errors.telefono?.message}>
          <Entrada inputMode="numeric" maxLength={10} placeholder="09XXXXXXXX" {...soloDigitos(f.register("telefono"), 10)} />
        </Campo>
        <div className="flex items-start gap-2">
          <Campo etiqueta="Documento" className="w-28 shrink-0">
            <Selector
              {...f.register("documento", {
                // Al cambiar a cedula se recortan los digitos que sobran del RUC
                onChange: () => {
                  const actual = f.getValues("identificacion") ?? "";
                  f.setValue("identificacion", actual.slice(0, LARGO_DOCUMENTO[f.getValues("documento")]), { shouldValidate: actual !== "" });
                },
              })}
            >
              <option value="CEDULA">Cédula</option>
              <option value="RUC">RUC</option>
            </Selector>
          </Campo>
          <Campo etiqueta={documento === "RUC" ? "RUC" : "Cédula"} opcional error={errors.identificacion?.message} className="min-w-0 flex-1">
            <Entrada inputMode="numeric" maxLength={largo} placeholder={`${largo} dígitos`} {...soloDigitos(f.register("identificacion"), largo)} />
          </Campo>
        </div>
        <Campo etiqueta="Correo" ayuda="Aquí recibirá la copia del ingreso" error={errors.correo?.message} className="sm:col-span-2">
          <Entrada type="email" autoComplete="off" {...f.register("correo")} />
        </Campo>
      </div>
      {sugerido && (
        <div className="mt-4">
          <Alerta
            tono="info"
            icono={UserCheck}
            titulo={`Cliente registrado: ${sugerido.nombre_completo}`}
            accion={
              <Boton
                variante="secundario"
                tamano="sm"
                onClick={() => {
                  f.setValue("nombre", sugerido.nombre_completo, { shouldValidate: true, shouldDirty: true });
                  f.setValue("telefono", sugerido.telefono, { shouldValidate: true });
                  f.setValue("correo", sugerido.correo, { shouldValidate: true });
                  f.setValue("documento", (sugerido.identificacion ?? "").length === 13 ? "RUC" : "CEDULA");
                  f.setValue("identificacion", sugerido.identificacion ?? "", { shouldValidate: true });
                }}
              >
                Usar sus datos
              </Boton>
            }
          />
        </div>
      )}
    </Panel>
  );
}

function SeccionEquipo({ f }: SeccionProps) {
  const { errors } = f.formState;
  const tipos = useTipos();
  const marcas = useMarcas();
  const [historial, setHistorial] = useState(false);
  const serial = f.watch("serial");
  const [serialDiferido, setSerialDiferido] = useState("");
  useEffect(() => {
    const id = window.setTimeout(() => setSerialDiferido(serial), 400);
    return () => window.clearTimeout(id);
  }, [serial]);
  const repetido = useBuscarSerial(serialDiferido);
  const opciones = useMemo(
    () => [...(marcas.data ?? []).map((m) => ({ valor: String(m.id), texto: m.nombre })), { valor: OTRA_MARCA, texto: "Otra marca…" }],
    [marcas.data],
  );
  return (
    <Panel titulo={<><Numero n={2} />Equipo</>} subtitulo="Identificación del dispositivo">
      <div className="grid gap-4 sm:grid-cols-2">
        <Campo etiqueta="Tipo" error={errors.tipo?.message}>
          <Selector
            {...f.register("tipo", {
              onChange: () => {
                // El tecnico y el danio dependen del tipo de equipo
                f.setValue("tecnico", "");
                f.setValue("danio", "");
                f.setValue("danioOtro", "");
              },
            })}
          >
            <option value="">Elige el tipo</option>
            {tipos.data?.map((t) => (
              <option key={t.id} value={t.id}>
                {t.nombre}
              </option>
            ))}
          </Selector>
        </Campo>
        <Controller
          control={f.control}
          name="marca"
          render={({ field }) => (
            <Campo etiqueta="Marca" error={errors.marca?.message}>
              <SelectorBuscable opciones={opciones} valor={field.value} alCambiar={field.onChange} marcador="Busca la marca" />
            </Campo>
          )}
        />
        {f.watch("marca") === OTRA_MARCA && (
          <Campo etiqueta="Nueva marca" error={errors.marcaNueva?.message} className="sm:col-span-2">
            <Entrada {...f.register("marcaNueva")} />
          </Campo>
        )}
        <Campo etiqueta="Modelo" opcional>
          <Entrada {...f.register("modelo")} />
        </Campo>
        <Campo etiqueta="Color" opcional>
          <Entrada {...f.register("color")} />
        </Campo>
        <Campo etiqueta="Número de serie" opcional className="sm:col-span-2">
          <Entrada className="codigo uppercase" autoComplete="off" {...f.register("serial")} />
        </Campo>
      </div>
      {repetido.data?.existe && (
        <div className="mt-4">
          <Alerta
            tono="advertencia"
            icono={History}
            titulo="Este equipo ya ingresó antes"
            accion={
              <Boton variante="secundario" tamano="sm" onClick={() => setHistorial(true)}>
                Ver historial
              </Boton>
            }
          >
            {repetido.data.ingresos.length} {repetido.data.ingresos.length === 1 ? "ingreso anterior" : "ingresos anteriores"}.
          </Alerta>
        </div>
      )}
      <PanelLateral abierto={historial} alCerrar={() => setHistorial(false)} titulo="Ingresos anteriores">
        {repetido.data?.equipo && (
          <p className="mb-4 text-base text-suave">
            {repetido.data.equipo.tipo} {repetido.data.equipo.marca} {repetido.data.equipo.modelo ?? ""} · <span className="codigo">{repetido.data.equipo.serial}</span>
          </p>
        )}
        <ul className="divide-y divide-borde-suave">
          {repetido.data?.ingresos.map((t) => (
            <li key={t.codigo} className="flex flex-col gap-1 py-3">
              <span className="flex items-center justify-between">
                <span className="codigo text-acento-texto">{t.codigo}</span>
                <InsigniaEstado estado={t.estado} />
              </span>
              <span className="text-sm text-suave">
                {t.cliente} · {fecha(t.fecha_ingreso)} · {t.tecnico.nombre}
              </span>
            </li>
          ))}
        </ul>
      </PanelLateral>
    </Panel>
  );
}

function SeccionRecepcion({ f }: SeccionProps) {
  const { errors } = f.formState;
  const tipo = f.watch("tipo");
  const disponibles = useDisponibles(tipo ? Number(tipo) : undefined);
  const danios = useDanios(tipo ? Number(tipo) : undefined);
  const danio = f.watch("danio");
  const tecnico = f.watch("tecnico");
  const cambiarTecnico = useCallback((valor: string) => f.setValue("tecnico", valor, { shouldValidate: valor !== "" }), [f]);
  return (
    <Panel titulo={<><Numero n={3} />Recepción</>} subtitulo="Condiciones y técnico responsable">
      <div className="grid gap-4">
        <div className="grid gap-4 sm:grid-cols-2">
          <Campo
            etiqueta="Daño reportado"
            error={errors.danio?.message}
            ayuda={!tipo ? "Elige primero el tipo de equipo" : "Si no está en la lista, elige “Otro daño” y escríbelo"}
            className={danio === OTRO_DANIO ? undefined : "sm:col-span-2"}
          >
            <Selector disabled={!tipo} {...f.register("danio", { onChange: () => f.setValue("danioOtro", "") })}>
              <option value="">{tipo ? "Elige el daño" : "Elige primero el tipo de equipo"}</option>
              {danios.data?.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.nombre}
                </option>
              ))}
              {tipo && <option value={OTRO_DANIO}>Otro daño…</option>}
            </Selector>
          </Campo>
          {danio === OTRO_DANIO && (
            <Campo etiqueta="Describe el daño" error={errors.danioOtro?.message}>
              <Entrada maxLength={255} placeholder="Ej.: No reconoce el cargador" {...f.register("danioOtro")} />
            </Campo>
          )}
        </div>
        <Campo etiqueta="Síntomas reportados" error={errors.sintomas?.message}>
          <AreaTexto rows={3} {...f.register("sintomas")} />
        </Campo>
        <div className="grid gap-4 sm:grid-cols-2">
          <Campo etiqueta="Estado físico" opcional>
            <AreaTexto rows={2} placeholder="Golpes, rayones, piezas faltantes" {...f.register("condicion")} />
          </Campo>
          <Campo etiqueta="Accesorios" opcional>
            <AreaTexto rows={2} placeholder="Cargador, cables, funda" {...f.register("accesorios")} />
          </Campo>
        </div>
        <TecnicoResponsable tipoElegido={Boolean(tipo)} disponibles={disponibles.data} valor={tecnico} alCambiar={cambiarTecnico} error={errors.tecnico?.message} />
      </div>
    </Panel>
  );
}

function SeccionFotos({ f }: SeccionProps) {
  const subir = useSubirTemporal();
  const avisos = useAvisos();
  const [subiendo, setSubiendo] = useState<number | null>(null);
  const archivos = useRef<Record<number, HTMLInputElement | null>>({});
  const camaras = useRef<Record<number, HTMLInputElement | null>>({});
  const [camaraWeb, setCamaraWeb] = useState<number | null>(null);
  const fotos = f.watch("fotos");
  const error = f.formState.errors.fotos?.message;

  const elegir = (posicion: number, archivo: File | undefined) => {
    if (!archivo) return;
    setSubiendo(posicion);
    subir.mutate(archivo, {
      onSuccess: (r) => {
        const resto = f.getValues("fotos").filter((x) => x.posicion !== posicion);
        f.setValue("fotos", [...resto, { posicion, clave: r.clave, vista: URL.createObjectURL(archivo) }].sort((a, b) => a.posicion - b.posicion), {
          shouldValidate: true,
          shouldDirty: true,
        });
      },
      onError: (e) => avisos.mostrar(e.message, "peligro"),
      onSettled: () => setSubiendo(null),
    });
  };

  /** Celular: camara nativa. PC o tableta con camara web: ventana con la camara en vivo. */
  /** Celular o tableta: camara nativa del dispositivo. PC: ventana con la camara web en vivo.
   *  PC sin HTTPS (por ejemplo, por la IP de la red local): el navegador bloquea la camara web, asi que se abre
   *  el selector del sistema con preferencia por la camara y se explica por que, en lugar de no hacer nada. */
  const tomarFoto = (posicion: number) => {
    if (usaCamaraNativa()) return camaras.current[posicion]?.click();
    if (!camaraDisponible()) {
      avisos.mostrar("El navegador solo permite la cámara web con HTTPS o en localhost. Elige la foto o usa la cámara desde el celular.", "info");
      camaras.current[posicion]?.click();
      return;
    }
    setCamaraWeb(posicion);
  };

  const quitar = (posicion: number) => f.setValue("fotos", fotos.filter((x) => x.posicion !== posicion), { shouldValidate: true });
  const zonaCamara = ZONAS.find((z) => z.posicion === camaraWeb);

  return (
    <Panel titulo={<><Numero n={4} />Fotos del daño</>} subtitulo="3 fotos obligatorias, desde ángulos distintos">
      <ul className="grid gap-3 sm:grid-cols-3">
        {ZONAS.map(({ posicion, zona, ayuda }) => {
          const foto = fotos.find((x) => x.posicion === posicion);
          const cargando = subiendo === posicion;
          return (
            <li key={posicion} className={cx("flex flex-col overflow-hidden rounded-boton border", foto ? "border-borde" : "border-dashed border-borde")}>
              <input
                ref={(el) => {
                  archivos.current[posicion] = el;
                }}
                type="file"
                accept="image/jpeg,image/png,image/webp"
                className="sr-only"
                tabIndex={-1}
                aria-label={`Foto: ${zona}`}
                onChange={(e) => (elegir(posicion, e.target.files?.[0]), (e.target.value = ""))}
              />
              <input
                ref={(el) => {
                  camaras.current[posicion] = el;
                }}
                type="file"
                accept="image/*"
                capture="environment"
                className="sr-only"
                tabIndex={-1}
                aria-label={`Cámara: ${zona}`}
                onChange={(e) => (elegir(posicion, e.target.files?.[0]), (e.target.value = ""))}
              />
              {foto?.vista ? (
                <img src={foto.vista} alt={`Vista previa: ${zona}`} className="aspect-[4/3] w-full object-cover" />
              ) : (
                <div className="flex aspect-[4/3] flex-col items-center justify-center gap-1 bg-superficie-2 px-2 text-center text-suave">
                  {cargando ? <RefreshCw size={22} className="animate-spin" aria-hidden /> : <Camera size={22} aria-hidden />}
                  <span className="text-sm">{foto ? "Foto guardada" : cargando ? "Subiendo…" : ayuda}</span>
                </div>
              )}
              <div className="flex flex-col gap-1 px-2 py-2">
                <span className="text-sm font-medium text-titulo">
                  {posicion}. {zona}
                </span>
                <span className="flex flex-wrap gap-1">
                  <Boton variante="texto" tamano="sm" icono={Upload} disabled={cargando} onClick={() => archivos.current[posicion]?.click()}>
                    {foto ? "Cambiar" : "Subir archivo"}
                  </Boton>
                  <Boton variante="texto" tamano="sm" icono={Camera} disabled={cargando} onClick={() => tomarFoto(posicion)}>
                    Tomar foto
                  </Boton>
                  {foto && (
                    <Boton variante="texto" tamano="sm" icono={Trash2} onClick={() => quitar(posicion)}>
                      Quitar
                    </Boton>
                  )}
                </span>
              </div>
            </li>
          );
        })}
      </ul>
      {error && (
        <p role="alert" className="mt-2 text-sm text-peligro">
          {error}
        </p>
      )}
      <CamaraFoto
        abierto={camaraWeb !== null}
        zona={zonaCamara?.zona ?? ""}
        alCerrar={() => setCamaraWeb(null)}
        alCapturar={(archivo) => {
          if (camaraWeb !== null) elegir(camaraWeb, archivo);
          setCamaraWeb(null);
        }}
      />
    </Panel>
  );
}
