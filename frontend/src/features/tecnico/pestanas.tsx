import { Bot, Check, Copy, FileText, Link2Off, Lock, Plus, Save, Send, Sparkles, Trash2 } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router";

import {
  useAvanzarEstado,
  useAvisosTicket,
  useCrearVersion,
  useDiagnosticoFinal,
  useDiagnosticosIA,
  useEnviarOrden,
  useGuardarDanioOrden,
  useGuardarFinal,
  useGuardarLineas,
  useHistorial,
  useOrdenes,
  useReintentarAviso,
  useSolicitarIA,
  useValidarIA,
  type LineaEditable,
} from "@/api/hooks";
import type { DiagnosticoIA, Orden, TicketDetalle, TipoItem } from "@/api/tipos";
import {
  Alerta,
  AreaTexto,
  Boton,
  BotonIcono,
  Campo,
  Cargando,
  DialogoConfirmar,
  Entrada,
  EntradaDinero,
  EstadoError,
  EstadoVacio,
  InsigniaOrden,
  Panel,
  Selector,
  cx,
  useAvisos,
} from "@/design-system";
import { DanioOrden, HistorialAnalisis, LineasOrden, RegistroAvisos, TarjetaAnalisis, VistaHistorial } from "@/features/shared/detalle";
import { NOMBRE_ITEM } from "@/lib/estados";
import { dinero, fechaHora } from "@/lib/formato";
import { aDecimal, tienePalabras, MENSAJE_DESCRIBIR, MENSAJE_PRECIO, PATRON_PRECIO } from "@/lib/validaciones";

import { useBorradorFinal } from "./DetalleTicket";

// ---------------- Diagnostico IA ----------------

export function PestanaIA({ t }: { t: TicketDetalle }) {
  const lista = useDiagnosticosIA(t.codigo);
  const solicitar = useSolicitarIA(t.codigo);
  const validar = useValidarIA(t.codigo);
  const avanzar = useAvanzarEstado(t.codigo);
  const { setBorrador } = useBorradorFinal();
  const navegar = useNavigate();
  const avisos = useAvisos();
  const [marcadas, setMarcadas] = useState<number[]>(t.fotos.map((f) => f.posicion));
  const [preguntarAvance, setPreguntarAvance] = useState(false);
  const [rechazar, setRechazar] = useState<DiagnosticoIA | null>(null);
  const permiso = t.permisos.solicitar_ia;
  const decisionAbierta = t.estado_ultima_orden === null && t.permisos.editar_diagnostico.permitido;

  const pedir = (tipo: "IMAGEN" | "RECEPCION", imagenes: number[]) => {
    const primera = (lista.data?.length ?? 0) === 0;
    solicitar.mutate(
      { tipo, imagenes },
      {
        onSuccess: () => {
          if (primera && t.estado === "RECIBIDO") setPreguntarAvance(true);
        },
        onError: (e) => avisos.mostrar(e.message, "peligro"),
      },
    );
  };

  const decidir = (d: DiagnosticoIA, decision: "APROBADO" | "AJUSTADO") =>
    validar.mutate(
      { id: d.id, decision },
      {
        onSuccess: () => {
          setBorrador({ danio: d.danio ?? "", procedimiento: d.procedimiento ?? "", dia_id: d.id, enfocar: decision === "AJUSTADO", aviso: true });
          navegar(`/tecnico/tickets/${t.codigo}/diagnostico-final`, { replace: true });
        },
        onError: (e) => avisos.mostrar(e.message, "peligro"),
      },
    );

  return (
    <div className="flex flex-col gap-4">
      <Alerta tono="info" icono={Sparkles} titulo="Diagnóstico asistido">
        La IA analiza el formulario de recepción junto con las fotos y propone un diagnóstico general con los pasos de reparación. Tú decides: aprueba, ajusta o rechaza cada sugerencia.
      </Alerta>
      {!permiso.permitido && permiso.motivo && <Alerta tono="advertencia">{permiso.motivo}</Alerta>}
      <div className="grid gap-4 lg:grid-cols-2">
        <Panel titulo="Formulario y fotos" subtitulo="Análisis conjunto · marca de 1 a 3 fotos">
          <ul className="grid grid-cols-3 gap-2">
            {t.fotos.map((f) => {
              const activa = marcadas.includes(f.posicion);
              return (
                <li key={f.posicion}>
                  <label className={cx("relative block cursor-pointer overflow-hidden rounded-boton border-2", activa ? "border-acento" : "border-borde")}>
                    <img src={f.url} alt={f.zona ?? ""} className="aspect-[4/3] w-full object-cover" />
                    <input
                      type="checkbox"
                      className="absolute top-2 left-2 size-5 accent-[var(--dg-acento)]"
                      checked={activa}
                      onChange={(e) => setMarcadas((m) => (e.target.checked ? [...m, f.posicion] : m.filter((p) => p !== f.posicion)))}
                      aria-label={`Incluir foto: ${f.zona}`}
                    />
                    <span className="block px-2 py-1 text-xs text-suave">{f.zona}</span>
                  </label>
                </li>
              );
            })}
          </ul>
          <dl className="mt-3 flex flex-col gap-1 text-sm">
            <div><dt className="inline text-suave">Daño reportado: </dt><dd className="inline text-titulo">{t.danio_reportado ?? "No registrado"}</dd></div>
            <div><dt className="inline text-suave">Síntomas: </dt><dd className="inline text-titulo">{t.sintomas}</dd></div>
            <div><dt className="inline text-suave">Estado físico: </dt><dd className="inline text-titulo">{t.condicion ?? "Sin observaciones"}</dd></div>
            <div><dt className="inline text-suave">Accesorios: </dt><dd className="inline text-titulo">{t.accesorios ?? "Ninguno"}</dd></div>
          </dl>
          <Boton className="mt-4" icono={Bot} disabled={!permiso.permitido || marcadas.length === 0} cargando={solicitar.isPending && solicitar.variables?.tipo === "IMAGEN"} onClick={() => pedir("IMAGEN", marcadas)}>
            Solicitar análisis
          </Boton>
          {marcadas.length === 0 && <p className="mt-2 text-sm text-suave">Marca al menos una foto.</p>}
        </Panel>
        <Panel titulo="Solo formulario" subtitulo="Sin fotos: usa lo registrado al recibir el equipo">
          <dl className="flex flex-col gap-1 text-base">
            <div><dt className="inline text-suave">Equipo: </dt><dd className="inline">{t.equipo.tipo} {t.equipo.marca} {t.equipo.modelo ?? ""}</dd></div>
            <div><dt className="inline text-suave">Serial: </dt><dd className="inline codigo">{t.equipo.serial ?? "No registrado"}</dd></div>
            <div><dt className="inline text-suave">Daño reportado: </dt><dd className="inline">{t.danio_reportado ?? "No registrado"}</dd></div>
            <div><dt className="inline text-suave">Síntomas: </dt><dd className="inline">{t.sintomas}</dd></div>
            <div><dt className="inline text-suave">Estado físico: </dt><dd className="inline">{t.condicion ?? "Sin observaciones"}</dd></div>
            <div><dt className="inline text-suave">Accesorios: </dt><dd className="inline">{t.accesorios ?? "Ninguno"}</dd></div>
          </dl>
          <Boton className="mt-4" icono={Bot} disabled={!permiso.permitido} cargando={solicitar.isPending && solicitar.variables?.tipo === "RECEPCION"} onClick={() => pedir("RECEPCION", [])}>
            Solicitar análisis
          </Boton>
        </Panel>
      </div>

      {lista.isLoading && <Cargando />}
      {lista.data?.map((d) => (
        <TarjetaAnalisis
          key={d.id}
          d={d}
          alReintentar={permiso.permitido ? () => pedir(d.tipo, d.imagenes) : undefined}
          acciones={
            decisionAbierta && (
              <>
                <Boton tamano="sm" variante={d.validacion === "APROBADO" ? "principal" : "secundario"} icono={Check} cargando={validar.isPending && validar.variables?.id === d.id && validar.variables.decision === "APROBADO"} onClick={() => decidir(d, "APROBADO")}>
                  Aprobar
                </Boton>
                <Boton tamano="sm" variante={d.validacion === "AJUSTADO" ? "principal" : "secundario"} onClick={() => decidir(d, "AJUSTADO")}>
                  Ajustar
                </Boton>
                <Boton tamano="sm" variante={d.validacion === "RECHAZADO" ? "peligro" : "texto"} onClick={() => setRechazar(d)}>
                  Rechazar
                </Boton>
              </>
            )
          }
        />
      ))}
      {lista.data && <HistorialAnalisis lista={lista.data} />}

      <DialogoConfirmar
        abierto={preguntarAvance}
        alCerrar={() => setPreguntarAvance(false)}
        alConfirmar={() => avanzar.mutate("Inicio del diagnóstico", { onSettled: () => setPreguntarAvance(false) })}
        titulo="¿Pasar el ticket a Diagnóstico?"
        textoConfirmar="Sí"
        textoCancelar="No"
        cargando={avanzar.isPending}
      >
        Iniciaste el análisis del equipo. El cliente verá que estamos identificando la falla.
      </DialogoConfirmar>
      <DialogoConfirmar
        abierto={rechazar !== null}
        alCerrar={() => setRechazar(null)}
        alConfirmar={() => rechazar && validar.mutate({ id: rechazar.id, decision: "RECHAZADO" }, { onSettled: () => setRechazar(null) })}
        titulo="¿Rechazar la sugerencia?"
        textoConfirmar="Rechazar"
        peligro
        cargando={validar.isPending}
      >
        La sugerencia queda registrada como rechazada y no se copia al diagnóstico final.
      </DialogoConfirmar>
    </div>
  );
}

// ---------------- Diagnostico final ----------------

export function PestanaDiagnosticoFinal({ t }: { t: TicketDetalle }) {
  const final = useDiagnosticoFinal(t.codigo);
  const ia = useDiagnosticosIA(t.codigo);
  const guardar = useGuardarFinal(t.codigo);
  const { borrador, setBorrador } = useBorradorFinal();
  const avisos = useAvisos();
  const refDanio = useRef<HTMLTextAreaElement>(null);
  const [valores, setValores] = useState({ danio: "", procedimiento: "", notas: "", dia_id: null as number | null });
  const [tocado, setTocado] = useState(false);
  const editable = t.permisos.editar_diagnostico.permitido;

  useEffect(() => {
    if (final.isLoading) return;
    const actual = final.data;
    setValores({
      danio: borrador?.danio ?? actual?.danio ?? "",
      procedimiento: borrador?.procedimiento ?? actual?.procedimiento ?? "",
      notas: actual?.notas ?? "",
      dia_id: borrador?.dia_id ?? actual?.basado_en?.id ?? null,
    });
    if (borrador?.enfocar) window.setTimeout(() => refDanio.current?.focus(), 50);
  }, [final.isLoading, final.data, borrador]);

  if (final.isLoading) return <Cargando />;
  if (final.error) return <EstadoError error={final.error} alReintentar={() => void final.refetch()} />;
  const base = ia.data?.find((d) => d.id === valores.dia_id);
  const errores = { danio: !tienePalabras(valores.danio), procedimiento: !tienePalabras(valores.procedimiento), notas: Boolean(valores.notas.trim()) && !tienePalabras(valores.notas, 2) };

  const enviar = () => {
    setTocado(true);
    if (errores.danio || errores.procedimiento || errores.notas) return;
    guardar.mutate(
      { danio: valores.danio, procedimiento: valores.procedimiento, notas: valores.notas.trim() || null, diagnostico_ia_id: valores.dia_id },
      { onSuccess: () => (setBorrador(null), avisos.mostrar("Diagnóstico guardado")) },
    );
  };

  return (
    <Panel titulo="Diagnóstico final" subtitulo={final.data ? `Última edición: ${final.data.autor} · ${fechaHora(final.data.fecha_actualizacion)}` : "Aún no se registra"}>
      <div className="flex flex-col gap-4">
        {borrador?.aviso && <Alerta tono="info">Se copió la sugerencia; revísala y guarda.</Alerta>}
        {base && (
          <div className="flex flex-wrap items-center gap-2 text-sm text-suave">
            <Bot size={16} aria-hidden /> Basado en el análisis por {base.tipo === "IMAGEN" ? "imágenes" : "recepción"} del {fechaHora(base.fecha)}
            {editable && (
              <Boton variante="texto" tamano="sm" icono={Link2Off} onClick={() => setValores((v) => ({ ...v, dia_id: null }))}>
                Quitar vínculo
              </Boton>
            )}
          </div>
        )}
        <Campo etiqueta="Daño identificado" error={tocado && errores.danio ? `Describe el daño. ${MENSAJE_DESCRIBIR}` : undefined}>
          <AreaTexto ref={refDanio} rows={3} readOnly={!editable} value={valores.danio} onChange={(e) => setValores((v) => ({ ...v, danio: e.target.value }))} />
        </Campo>
        <Campo etiqueta="Procedimiento" error={tocado && errores.procedimiento ? `Describe el procedimiento. ${MENSAJE_DESCRIBIR}` : undefined}>
          <AreaTexto rows={6} readOnly={!editable} value={valores.procedimiento} onChange={(e) => setValores((v) => ({ ...v, procedimiento: e.target.value }))} />
        </Campo>
        <Campo etiqueta="Notas" opcional error={tocado && errores.notas ? MENSAJE_DESCRIBIR : undefined}>
          <AreaTexto rows={2} readOnly={!editable} value={valores.notas} onChange={(e) => setValores((v) => ({ ...v, notas: e.target.value }))} />
        </Campo>
        {guardar.error && <Alerta tono="peligro">{guardar.error.message}</Alerta>}
        {editable ? (
          <div className="flex justify-end">
            <Boton icono={Save} cargando={guardar.isPending} onClick={enviar}>
              Guardar diagnóstico
            </Boton>
          </div>
        ) : (
          <p className="text-sm text-suave">{t.permisos.editar_diagnostico.motivo}</p>
        )}
      </div>
    </Panel>
  );
}

// ---------------- Orden de trabajo ----------------

const LINEA_VACIA: LineaEditable = { tipo: "MANO_OBRA", descripcion: "", cantidad: "1", precio_unitario: "" };

function deOrden(o: Orden): LineaEditable[] {
  return o.lineas.map((l) => ({ tipo: l.tipo, descripcion: l.descripcion, cantidad: String(l.cantidad).replace(".", ","), precio_unitario: String(l.precio_unitario).replace(".", ",") }));
}

function lineaValida(l: LineaEditable) {
  const cantidad = Number(aDecimal(l.cantidad));
  return {
    descripcion: tienePalabras(l.descripcion, 2),
    cantidad: /^\d+([.,]\d{1,2})?$/.test(l.cantidad.trim()) && cantidad > 0,
    precio: PATRON_PRECIO.test(l.precio_unitario.trim()),
  };
}

function totalEnVivo(lineas: LineaEditable[]): number {
  return lineas.reduce((s, l) => {
    const v = lineaValida(l);
    if (!v.cantidad || !v.precio) return s;
    return s + Math.round(Number(aDecimal(l.cantidad)) * Number(aDecimal(l.precio_unitario)) * 100) / 100;
  }, 0);
}

export function PestanaOrden({ t }: { t: TicketDetalle }) {
  const ordenes = useOrdenes(t.codigo);
  const crear = useCrearVersion(t.codigo);
  const [seleccion, setSeleccion] = useState<number | null>(null);
  const lista = ordenes.data ?? [];
  const vigente = lista[lista.length - 1];
  const actual = lista.find((o) => o.id === seleccion) ?? vigente;
  const puedeCrear = t.permisos.crear_orden;

  if (ordenes.isLoading) return <Cargando />;
  if (ordenes.error) return <EstadoError error={ordenes.error} alReintentar={() => void ordenes.refetch()} />;
  if (!vigente) {
    return (
      <Panel>
        <EstadoVacio
          icono={puedeCrear.permitido ? FileText : Lock}
          titulo={puedeCrear.permitido ? "Aún no hay una orden de trabajo" : "Orden de trabajo bloqueada"}
          descripcion={puedeCrear.permitido ? "Crea la versión 1 con mano de obra y repuestos." : puedeCrear.motivo}
          accion={
            <Boton icono={Plus} disabled={!puedeCrear.permitido} cargando={crear.isPending} onClick={() => crear.mutate(false, { onSuccess: (o) => setSeleccion(o.id) })}>
              Crear orden de trabajo
            </Boton>
          }
        />
      </Panel>
    );
  }
  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div role="tablist" aria-label="Versiones de la orden" className="flex flex-wrap gap-2">
          {lista.map((o) => (
            <button
              key={o.id}
              role="tab"
              type="button"
              aria-selected={o.id === actual.id}
              onClick={() => setSeleccion(o.id)}
              className={cx("transicion inline-flex h-9 items-center gap-2 rounded-boton border px-3 text-sm font-medium", o.id === actual.id ? "border-acento bg-acento-suave text-titulo" : "border-borde bg-superficie text-suave hover:text-titulo")}
            >
              Versión {o.version} <InsigniaOrden estado={o.estado} />
            </button>
          ))}
        </div>
        {vigente.estado !== "BORRADOR" && puedeCrear.permitido && (
          <Boton variante="secundario" icono={Plus} cargando={crear.isPending} onClick={() => crear.mutate(true, { onSuccess: (o) => setSeleccion(o.id) })}>
            Crear nueva versión
          </Boton>
        )}
      </div>
      {actual.estado === "BORRADOR" ? <EditorOrden key={actual.id} orden={actual} t={t} /> : <OrdenEnviada orden={actual} />}
    </div>
  );
}

function CabeceraOrden({ orden }: { orden: Orden }) {
  return (
    <div className="mb-4 grid gap-2 text-base sm:grid-cols-4">
      <div><p className="text-sm text-suave">Número</p><p className="codigo">{orden.numero}</p></div>
      <div><p className="text-sm text-suave">Cliente</p><p>{orden.cliente}</p></div>
      <div><p className="text-sm text-suave">Enviada</p><p>{orden.fecha_envio ? fechaHora(orden.fecha_envio) : "Sin enviar"}</p></div>
      <div><p className="text-sm text-suave">Estado</p><InsigniaOrden estado={orden.estado} /></div>
    </div>
  );
}

function OrdenEnviada({ orden }: { orden: Orden }) {
  return (
    <Panel
      titulo={`Versión ${orden.version}`}
      accion={
        <a href={`/api/v1/ordenes/${orden.id}/pdf`} className="inline-flex h-8 items-center gap-1.5 rounded-boton border border-borde px-3 text-sm font-medium text-titulo hover:bg-superficie-2">
          <FileText size={16} aria-hidden /> Descargar PDF
        </a>
      }
    >
      <CabeceraOrden orden={orden} />
      <DanioOrden orden={orden} />
      {orden.estado === "ENVIADA" && (
        <div className="mb-4">
          <Alerta tono="advertencia">Esperando la respuesta del cliente desde {fechaHora(orden.fecha_envio)}.</Alerta>
        </div>
      )}
      <Alerta tono="info" icono={Lock}>
        Esta versión ya fue enviada y no puede editarse. Crea una nueva versión para corregir valores o agregar piezas; el cliente deberá aceptarla o rechazarla nuevamente.
      </Alerta>
      <div className="mt-4">
        <LineasOrden orden={orden} />
      </div>
      <div className="mt-4 flex flex-col items-end gap-1">
        <p className="text-sm text-suave">Total de la orden</p>
        <p className="text-kpi font-semibold tabular text-titulo">{dinero(orden.total)}</p>
        <p className="text-sm text-suave">Si el cliente rechaza esta orden, se cobrará {dinero(orden.costo_revision)} por la revisión y el diagnóstico.</p>
      </div>
    </Panel>
  );
}

function EditorOrden({ orden, t }: { orden: Orden; t: TicketDetalle }) {
  const [lineas, setLineas] = useState<LineaEditable[]>(() => (orden.lineas.length ? deOrden(orden) : [{ ...LINEA_VACIA }]));
  const [sucio, setSucio] = useState(false);
  const [enviar, setEnviar] = useState(false);
  const guardar = useGuardarLineas(t.codigo);
  const envio = useEnviarOrden(t.codigo);
  const avisos = useAvisos();
  const validez = useMemo(() => lineas.map(lineaValida), [lineas]);
  const todasValidas = lineas.length > 0 && validez.every((v) => v.descripcion && v.cantidad && v.precio);
  const total = totalEnVivo(lineas);
  const normalizadas = () => lineas.map((l) => ({ ...l, cantidad: aDecimal(l.cantidad), precio_unitario: aDecimal(l.precio_unitario), descripcion: l.descripcion.trim() }));

  // Danio de la orden: se confirma el reportado al ingreso o se describe el que se encontro (guardado con 800 ms de espera)
  const guardarDanio = useGuardarDanioOrden(t.codigo);
  const final = useDiagnosticoFinal(t.codigo);
  const [otroDanio, setOtroDanio] = useState(Boolean(orden.danio_encontrado));
  const [textoDanio, setTextoDanio] = useState(orden.danio_encontrado ?? "");
  const valorDanio = otroDanio ? textoDanio.trim() || null : null;
  const danioPendiente = otroDanio && !tienePalabras(textoDanio, 2);
  const danioGuardado = orden.danio_encontrado ?? null;
  const { mutate: mutarDanio } = guardarDanio;
  useEffect(() => {
    if (danioPendiente || valorDanio === danioGuardado) return;
    const id = window.setTimeout(() => mutarDanio({ id: orden.id, danio: valorDanio }), 800);
    return () => window.clearTimeout(id);
  }, [valorDanio, danioPendiente, danioGuardado, orden.id, mutarDanio]);

  const confirmarEnvio = async () => {
    try {
      if (valorDanio !== danioGuardado) await guardarDanio.mutateAsync({ id: orden.id, danio: valorDanio });
      await guardar.mutateAsync({ id: orden.id, lineas: normalizadas() });
      await envio.mutateAsync(orden.id);
      avisos.mostrar("Orden de trabajo enviada. Avisos en cola por WhatsApp y correo.");
    } catch (error) {
      avisos.mostrar((error as Error).message, "peligro");
    }
    setEnviar(false);
  };

  // Guardado automatico con 800 ms de espera
  useEffect(() => {
    if (!sucio || !todasValidas) return;
    const id = window.setTimeout(() => guardar.mutate({ id: orden.id, lineas: normalizadas() }, { onSuccess: () => setSucio(false) }), 800);
    return () => window.clearTimeout(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lineas, sucio, todasValidas]);

  const cambiar = (i: number, cambio: Partial<LineaEditable>) => {
    setLineas((ls) => ls.map((l, j) => (j === i ? { ...l, ...cambio } : l)));
    setSucio(true);
  };
  const motivoEnvio = !t.tiene_diagnostico_final
    ? "Registra el diagnóstico final"
    : danioPendiente
      ? "Describe el daño encontrado o marca que se confirmó el reportado"
      : !todasValidas
        ? "Completa las líneas: descripción, cantidad y precio"
        : null;

  return (
    <Panel titulo={`Versión ${orden.version} · Borrador`} subtitulo={guardar.isPending ? "Guardando…" : sucio ? "Cambios sin guardar" : "Borrador guardado"}>
      <CabeceraOrden orden={orden} />
      <section aria-labelledby={`danio-${orden.id}`} className="mb-5 rounded-panel border border-borde-suave bg-superficie-2 p-4">
        <h3 id={`danio-${orden.id}`} className="text-h3 font-semibold text-titulo">
          Daño del equipo
        </h3>
        <p className="mt-1 text-base text-suave">
          Reportado al ingreso: <span className="font-medium text-titulo">{orden.danio_reportado ?? "No se registró al ingreso"}</span>
        </p>
        <fieldset className="mt-3 flex flex-col gap-2 sm:flex-row sm:gap-6">
          <legend className="sr-only">Resultado de la revisión</legend>
          <label className="inline-flex items-center gap-2 text-base text-titulo">
            <input type="radio" name={`danio-${orden.id}`} className="size-4 accent-acento" checked={!otroDanio} onChange={() => setOtroDanio(false)} />
            Se confirmó el daño reportado
          </label>
          <label className="inline-flex items-center gap-2 text-base text-titulo">
            <input type="radio" name={`danio-${orden.id}`} className="size-4 accent-acento" checked={otroDanio} onChange={() => setOtroDanio(true)} />
            Se encontró otro daño
          </label>
        </fieldset>
        {otroDanio && (
          <div className="mt-3 flex flex-col gap-2">
            <Campo
              etiqueta="Daño encontrado"
              ayuda="El cliente lo verá en la orden de trabajo, junto al daño que reportó."
              error={danioPendiente ? "Describe el daño que encontraste." : undefined}
            >
              <AreaTexto rows={2} maxLength={2000} value={textoDanio} placeholder="Ej.: Placa madre en corto por humedad" onChange={(e) => setTextoDanio(e.target.value)} />
            </Campo>
            {final.data?.danio && textoDanio.trim() !== final.data.danio && (
              <div>
                <Boton variante="texto" tamano="sm" icono={Copy} onClick={() => setTextoDanio(final.data?.danio ?? "")}>
                  Usar el daño del diagnóstico final
                </Boton>
              </div>
            )}
          </div>
        )}
        <p className="mt-2 text-sm text-suave" aria-live="polite">
          {guardarDanio.isPending ? "Guardando el daño…" : guardarDanio.error ? guardarDanio.error.message : ""}
        </p>
      </section>
      <div className="flex flex-col gap-3">
        {lineas.map((l, i) => {
          const v = validez[i];
          const subtotal = v.cantidad && v.precio ? Number(aDecimal(l.cantidad)) * Number(aDecimal(l.precio_unitario)) : 0;
          return (
            <fieldset key={i} className="grid gap-2 rounded-boton border border-borde-suave p-3 md:grid-cols-[150px_1fr_90px_130px_110px_40px] md:items-start md:border-0 md:p-0">
              <legend className="sr-only">Línea {i + 1}</legend>
              <Campo etiqueta="Tipo">
                <Selector value={l.tipo} onChange={(e) => cambiar(i, { tipo: e.target.value as TipoItem })}>
                  {(Object.keys(NOMBRE_ITEM) as TipoItem[]).map((k) => (
                    <option key={k} value={k}>
                      {NOMBRE_ITEM[k]}
                    </option>
                  ))}
                </Selector>
              </Campo>
              <Campo etiqueta="Descripción" error={!v.descripcion && l.descripcion !== "" ? "Describe la pieza o el servicio con palabras." : undefined}>
                <Entrada value={l.descripcion} maxLength={255} onChange={(e) => cambiar(i, { descripcion: e.target.value })} />
              </Campo>
              <Campo etiqueta="Cantidad" error={!v.cantidad ? "Mayor a 0" : undefined}>
                <Entrada inputMode="decimal" className="text-right tabular" value={l.cantidad} onChange={(e) => cambiar(i, { cantidad: e.target.value })} />
              </Campo>
              <Campo etiqueta="Precio unitario" error={!v.precio && l.precio_unitario !== "" ? MENSAJE_PRECIO : undefined}>
                <EntradaDinero value={l.precio_unitario} onChange={(e) => cambiar(i, { precio_unitario: e.target.value })} />
              </Campo>
              <div className="flex flex-col gap-1.5">
                <span className="text-sm font-medium text-titulo">Total de línea</span>
                <span className="flex h-10 items-center justify-end tabular">{dinero(subtotal)}</span>
              </div>
              <div className="flex items-end md:pt-7">
                <BotonIcono icono={Trash2} etiqueta={`Quitar línea ${i + 1}`} tono="peligro" disabled={lineas.length === 1} onClick={() => (setLineas((ls) => ls.filter((_, j) => j !== i)), setSucio(true))} />
              </div>
            </fieldset>
          );
        })}
        <div>
          <Boton variante="texto" icono={Plus} onClick={() => setLineas((ls) => [...ls, { ...LINEA_VACIA, tipo: "REPUESTO" }])}>
            Agregar línea
          </Boton>
        </div>
      </div>

      <div className="mt-6 flex flex-col items-end gap-1 border-t border-borde-suave pt-4">
        <p className="text-sm text-suave">Total de la orden</p>
        <p className="text-kpi font-semibold tabular text-titulo" aria-live="polite">
          {dinero(total)}
        </p>
        <p className="text-sm text-suave">Si el cliente rechaza esta orden, se cobrará {dinero(orden.costo_revision)} por la revisión y el diagnóstico.</p>
      </div>
      {guardar.error && (
        <div className="mt-3">
          <Alerta tono="peligro">{guardar.error.message}</Alerta>
        </div>
      )}
      <div className="mt-4 flex flex-col items-end gap-2">
        <div className="flex flex-wrap justify-end gap-2">
          <Boton variante="secundario" icono={Save} disabled={!todasValidas} cargando={guardar.isPending} onClick={() => guardar.mutate({ id: orden.id, lineas: normalizadas() }, { onSuccess: () => (setSucio(false), avisos.mostrar("Borrador guardado")) })}>
            Guardar borrador
          </Boton>
          <Boton icono={Send} disabled={Boolean(motivoEnvio)} onClick={() => setEnviar(true)}>
            Enviar orden de trabajo
          </Boton>
        </div>
        {motivoEnvio && <p className="text-sm text-suave">{motivoEnvio}</p>}
      </div>

      <DialogoConfirmar
        abierto={enviar}
        alCerrar={() => setEnviar(false)}
        titulo="Enviar orden de trabajo"
        textoConfirmar="Confirmar envío"
        cargando={envio.isPending || guardar.isPending || guardarDanio.isPending}
        alConfirmar={() => void confirmarEnvio()}
      >
        Se enviará la versión {orden.version}. Quedará bloqueada y el cliente recibirá por WhatsApp y correo un aviso con el enlace para revisarla y aceptarla o rechazarla.
      </DialogoConfirmar>
    </Panel>
  );
}

// ---------------- Notificaciones e historial ----------------

export function PestanaAvisos({ t }: { t: TicketDetalle }) {
  const avisos = useAvisosTicket(t.codigo);
  const reintentar = useReintentarAviso(t.codigo);
  const toast = useAvisos();
  if (avisos.isLoading) return <Cargando />;
  if (avisos.error) return <EstadoError error={avisos.error} alReintentar={() => void avisos.refetch()} />;
  return (
    <RegistroAvisos
      avisos={avisos.data ?? []}
      reintentando={reintentar.isPending ? (reintentar.variables ?? null) : null}
      alReintentar={(id) => reintentar.mutate(id, { onSuccess: (a) => toast.mostrar(a.estado === "ENVIADO" ? "Aviso enviado" : "El aviso volvió a fallar", a.estado === "ENVIADO" ? "exito" : "peligro") })}
    />
  );
}

export function PestanaHistorial({ t }: { t: TicketDetalle }) {
  const h = useHistorial(t.codigo);
  if (h.isLoading) return <Cargando />;
  if (h.error || !h.data) return <EstadoError error={h.error} alReintentar={() => void h.refetch()} />;
  return <VistaHistorial h={h.data} base="/tecnico/tickets" />;
}
