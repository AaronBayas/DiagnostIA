import { Check, CheckCircle2, Copy, Eye, Mail, MessageCircle, PlusCircle } from "lucide-react";
import { useState } from "react";
import { useNavigate, useParams } from "react-router";

import { useAvisosTicket } from "@/api/hooks";
import { Boton, Insignia, Panel } from "@/design-system";
import { NOMBRE_ENVIO } from "@/lib/estados";

export default function IngresoCreado() {
  const { codigo = "" } = useParams();
  const navegar = useNavigate();
  const avisos = useAvisosTicket(codigo);
  const [copiado, setCopiado] = useState(false);
  const enlace = `${window.location.origin}/seguimiento?codigo=${codigo}`;
  return (
    <div className="mx-auto max-w-xl">
      <Panel>
        <div className="flex flex-col items-center text-center">
          <span className="flex size-14 items-center justify-center rounded-full bg-exito-fondo text-exito">
            <CheckCircle2 size={28} aria-hidden />
          </span>
          <p className="eyebrow mt-4 text-suave">Ingreso registrado</p>
          <h1 className="mt-1 text-h1">Ticket creado correctamente</h1>
          <p className="mt-2 text-base text-suave">El equipo quedó en estado Recibido. Avisamos al cliente con su código de seguimiento.</p>
          <p className="codigo-grande mt-6 text-[2rem] text-titulo">{codigo}</p>
          <Boton
            variante="secundario"
            tamano="sm"
            className="mt-2"
            icono={copiado ? Check : Copy}
            onClick={() => void navigator.clipboard?.writeText(codigo).then(() => setCopiado(true))}
          >
            {copiado ? "Copiado" : "Copiar"}
          </Boton>
        </div>
        <div className="mt-6 border-t border-borde-suave pt-4">
          <p className="text-sm font-semibold text-titulo">Avisos al cliente</p>
          <ul className="mt-2 flex flex-col gap-2">
            {avisos.data
              ?.filter((a) => a.tipo === "ORDEN_SERVICIO")
              .map((a) => (
                <li key={a.id} className="flex items-center gap-2">
                  {a.canal === "WHATSAPP" ? <MessageCircle size={16} aria-hidden /> : <Mail size={16} aria-hidden />}
                  <span className="flex-1 text-base">{a.canal === "WHATSAPP" ? "WhatsApp" : "Correo"}</span>
                  <Insignia tono={a.estado === "FALLIDO" ? "peligro" : a.estado === "PENDIENTE" ? "info" : "exito"}>
                    {a.estado === "PENDIENTE" ? "En cola" : NOMBRE_ENVIO[a.estado]}
                  </Insignia>
                </li>
              ))}
          </ul>
          <p className="mt-3 text-sm break-all text-suave">
            Enlace de seguimiento: <a className="text-acento-texto hover:underline" href={enlace}>{enlace}</a>
          </p>
        </div>
        <div className="mt-6 flex flex-wrap justify-center gap-2">
          <Boton variante="secundario" icono={PlusCircle} onClick={() => navegar("/tecnico/nuevo-ingreso", { replace: true })}>
            Nuevo ingreso
          </Boton>
          <Boton icono={Eye} onClick={() => navegar(`/tecnico/tickets/${codigo}`)}>
            Ver ticket
          </Boton>
        </div>
      </Panel>
    </div>
  );
}
