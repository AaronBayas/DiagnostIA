/**
 * Captura con la camara del equipo (PC o tablet) mediante getUserMedia.
 * En celulares se usa la camara nativa con <input capture>; ver `usaCamaraNativa`.
 * El navegador solo permite la camara en contextos seguros: localhost o HTTPS.
 */

import { Camera, RefreshCw, SwitchCamera } from "lucide-react";
import { useEffect, useRef, useState } from "react";

import { Alerta, Boton, Modal } from "@/design-system";

/** Pantallas tactiles (celular o tableta): la camara nativa del sistema da mejor resultado. */
/** Celular o tableta: la camara nativa del sistema (input con capture) abre la camara trasera y no exige HTTPS.
 *  Ademas de la pantalla tactil se mira el navegador: un telefono en "modo escritorio" o un iPad (que se
 *  presenta como Mac) pueden informar un puntero fino y aun asi deben usar la camara del dispositivo. */
export function usaCamaraNativa(): boolean {
  if (typeof window === "undefined") return false;
  const tactil = window.matchMedia?.("(pointer: coarse)").matches === true;
  const agente = navigator.userAgent;
  const movil =
    /Android|iPhone|iPad|iPod|Mobile/i.test(agente) ||
    (/Macintosh/.test(agente) && navigator.maxTouchPoints > 1);
  return tactil || movil;
}

export function camaraDisponible(): boolean {
  return typeof navigator !== "undefined" && !!navigator.mediaDevices?.getUserMedia && window.isSecureContext;
}

type Props = { abierto: boolean; zona: string; alCerrar: () => void; alCapturar: (archivo: File) => void };

export function CamaraFoto({ abierto, zona, alCerrar, alCapturar }: Props) {
  const video = useRef<HTMLVideoElement | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [listo, setListo] = useState(false);
  const [frontal, setFrontal] = useState(false);

  useEffect(() => {
    if (!abierto) return;
    let flujo: MediaStream | null = null;
    let cancelado = false;
    setError(null);
    setListo(false);
    navigator.mediaDevices
      .getUserMedia({
        video: {
          facingMode: frontal ? "user" : "environment",
          width: { ideal: 1920 },
          height: { ideal: 1080 },
        },
        audio: false,
      })
      .then((s) => {
        if (cancelado) return s.getTracks().forEach((t) => t.stop());
        flujo = s;
        if (video.current) {
          video.current.srcObject = s;
          void video.current.play().then(() => setListo(true));
        }
      })
      .catch((e: unknown) => {
        const nombre = e instanceof DOMException ? e.name : "";
        setError(
          nombre === "NotAllowedError"
            ? "No diste permiso para usar la cámara. Actívalo en el candado de la barra de direcciones."
            : nombre === "NotFoundError"
              ? "No encontramos una cámara en este equipo. Usa “Subir archivo”."
              : "No pudimos abrir la cámara. Usa “Subir archivo”.",
        );
      });
    return () => {
      cancelado = true;
      flujo?.getTracks().forEach((t) => t.stop());
    };
  }, [abierto, frontal]);

  const capturar = () => {
    const v = video.current;
    if (!v || !v.videoWidth) return;
    const lienzo = document.createElement("canvas");
    lienzo.width = v.videoWidth;
    lienzo.height = v.videoHeight;
    lienzo.getContext("2d")?.drawImage(v, 0, 0);
    lienzo.toBlob(
      (blob) => {
        if (!blob) return setError("No pudimos tomar la foto. Intenta de nuevo.");
        alCapturar(new File([blob], `foto-${Date.now()}.jpg`, { type: "image/jpeg" }));
      },
      "image/jpeg",
      0.9,
    );
  };

  return (
    <Modal
      abierto={abierto}
      alCerrar={alCerrar}
      titulo={`Tomar foto: ${zona}`}
      descripcion="Encuadra la zona con buena luz y sin reflejos."
      ancho="lg"
      pie={
        <>
          <Boton
            variante="texto"
            icono={SwitchCamera}
            onClick={() => setFrontal((f) => !f)}
            disabled={!!error}
          >
            Cambiar cámara
          </Boton>
          <Boton variante="secundario" onClick={alCerrar}>
            Cancelar
          </Boton>
          <Boton icono={Camera} onClick={capturar} disabled={!listo || !!error}>
            Capturar
          </Boton>
        </>
      }
    >
      {error ? (
        <Alerta tono="advertencia">{error}</Alerta>
      ) : (
        <div className="relative overflow-hidden rounded-boton bg-black">
          {/* La vista previa es un video en vivo de la camara: no lleva subtitulos */}
          <video
            ref={video}
            playsInline
            muted
            aria-label={`Vista previa de la cámara: ${zona}`}
            className="aspect-video w-full object-contain"
          />
          {!listo && (
            <div className="absolute inset-0 flex items-center justify-center gap-2 text-white" role="status">
              <RefreshCw size={18} className="animate-spin" aria-hidden /> Abriendo la cámara…
            </div>
          )}
        </div>
      )}
    </Modal>
  );
}
