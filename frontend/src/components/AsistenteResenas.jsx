import { useState } from "react";
import { enviarMensajeAgente, decidirRespuestaAgente } from "../services/api.js";

const EJEMPLOS = [
  {
    etiqueta: "Reseña positiva",
    texto: "Analiza esta reseña: La comida estuvo riquísima y el servicio excelente, 10/10",
  },
  {
    etiqueta: "Reseña negativa",
    texto: "Analiza esta reseña: No volveré, el servicio fue pésimo y la comida llegó fría",
  },
  { etiqueta: "Pregunta sobre el modelo", texto: "¿Qué tan bueno es el modelo del sistema?" },
  { etiqueta: "Falta la reseña", texto: "Quiero analizar una reseña de un cliente" },
  { etiqueta: "Fuera de alcance", texto: "Dame una receta de pizza" },
];

const ESTADOS_AVISO = ["necesita_informacion", "fuera_de_alcance", "entrada_invalida"];
const ESTADOS_ERROR = ["error", "error_servicio"];
const ESTADOS_DECISION = ["aprobada", "editada_y_aprobada", "rechazada"];

function porcentaje(valor) {
  return `${(valor * 100).toFixed(1)}%`;
}

export default function AsistenteResenas() {
  const [mensaje, setMensaje] = useState("");
  const [cargando, setCargando] = useState(false);
  const [error, setError] = useState(null);
  const [respuesta, setRespuesta] = useState(null);
  const [textoRespuesta, setTextoRespuesta] = useState("");
  const [decision, setDecision] = useState(null);

  const esValido = mensaje.trim().length > 0;
  const pendiente = respuesta?.estado === "pendiente_aprobacion" && !decision;
  const fueEditado =
    respuesta?.estado === "pendiente_aprobacion" &&
    textoRespuesta.trim() !== (respuesta.respuesta_sugerida || "").trim();

  const reiniciar = () => {
    setRespuesta(null);
    setDecision(null);
    setError(null);
  };

  const enviar = async (e) => {
    e?.preventDefault();
    if (!esValido || cargando) return;
    setCargando(true);
    reiniciar();
    try {
      const data = await enviarMensajeAgente(mensaje.trim());
      setRespuesta(data);
      setTextoRespuesta(data.respuesta_sugerida || "");
    } catch (err) {
      setError(err.message || "No se pudo conectar con el asistente.");
    } finally {
      setCargando(false);
    }
  };

  const decidir = async (tipo) => {
    if (!pendiente || cargando) return;
    setCargando(true);
    setError(null);
    try {
      const data = await decidirRespuestaAgente(
        respuesta.solicitud_id,
        tipo,
        tipo === "editar" ? textoRespuesta.trim() : null
      );
      if (ESTADOS_DECISION.includes(data.estado)) {
        setDecision(data);
      } else {
        setError(data.mensaje);
      }
    } catch (err) {
      setError(err.message || "No se pudo enviar la decisión.");
    } finally {
      setCargando(false);
    }
  };

  const clasificacion = respuesta?.clasificacion;
  const esPositivo = clasificacion?.sentimiento === "positivo";

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <section className="rounded-2xl border border-stone-200 bg-white p-5 shadow-sm sm:p-7">
        <div className="flex flex-col gap-1 border-b border-stone-100 pb-4">
          <h2 className="text-xl font-bold tracking-tight text-stone-900">
            Asistente de respuesta a reseñas
          </h2>
          <p className="text-sm text-stone-500">
            Pega la reseña de un cliente. El asistente la clasifica con el modelo del sistema y te
            propone una respuesta para que la apruebes, la edites o la rechaces.
          </p>
        </div>

        <div className="mt-4 flex flex-wrap items-center gap-2">
          <span className="text-xs font-semibold uppercase tracking-wider text-stone-400">
            Probar ejemplo:
          </span>
          {EJEMPLOS.map((ej) => (
            <button
              key={ej.etiqueta}
              type="button"
              onClick={() => {
                setMensaje(ej.texto);
                reiniciar();
              }}
              className="rounded-lg border border-stone-200 bg-stone-50 px-3 py-1 text-xs font-medium text-stone-700 transition hover:border-stone-300 hover:bg-stone-100 active:scale-95"
            >
              {ej.etiqueta}
            </button>
          ))}
        </div>

        <form onSubmit={enviar} className="mt-4 space-y-4">
          <textarea
            rows={4}
            value={mensaje}
            onChange={(e) => setMensaje(e.target.value)}
            placeholder="Escribe tu mensaje, por ejemplo: Analiza esta reseña: la comida estuvo rica pero tardaron mucho..."
            disabled={cargando}
            className="w-full resize-y rounded-xl border border-stone-300 p-4 text-sm leading-relaxed text-stone-800 placeholder-stone-400 shadow-inner transition focus:border-stone-900 focus:outline-none focus:ring-1 focus:ring-stone-900 disabled:bg-stone-50"
          />
          <button
            type="submit"
            disabled={cargando || !esValido}
            className="rounded-xl bg-stone-900 px-6 py-2.5 text-sm font-semibold text-white shadow transition hover:bg-stone-800 active:scale-95 disabled:cursor-not-allowed disabled:opacity-40"
          >
            {cargando ? "Procesando..." : "Enviar al asistente"}
          </button>
        </form>
      </section>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
          {error}
        </div>
      )}

      {respuesta && ESTADOS_AVISO.includes(respuesta.estado) && (
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
          {respuesta.mensaje}
        </div>
      )}

      {respuesta && ESTADOS_ERROR.includes(respuesta.estado) && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
          {respuesta.mensaje}
        </div>
      )}

      {respuesta?.estado === "completado" && (
        <section className="space-y-4 rounded-2xl border border-stone-200 bg-white p-5 shadow-sm sm:p-7">
          <p className="text-sm leading-relaxed text-stone-800">{respuesta.mensaje}</p>
          {respuesta.metricas && (
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              {[
                ["Accuracy", respuesta.metricas.accuracy],
                ["F1 macro", respuesta.metricas.f1_macro],
                ["Precisión", respuesta.metricas.precision],
                ["Recall", respuesta.metricas.recall],
              ].map(([nombre, valor]) => (
                <div key={nombre} className="rounded-xl border border-stone-200 bg-stone-50 p-3">
                  <p className="text-xs text-stone-500">{nombre}</p>
                  <p className="text-lg font-semibold text-stone-900">{porcentaje(valor)}</p>
                </div>
              ))}
            </div>
          )}
        </section>
      )}

      {respuesta?.estado === "pendiente_aprobacion" && (
        <section className="space-y-4 rounded-2xl border border-stone-200 bg-white p-5 shadow-sm sm:p-7">
          <div className="flex flex-wrap items-center gap-3">
            <span
              className={`rounded-full px-3 py-1 text-xs font-semibold uppercase tracking-wide ${
                esPositivo ? "bg-emerald-100 text-emerald-800" : "bg-rose-100 text-rose-800"
              }`}
            >
              {clasificacion.sentimiento}
            </span>
            <span className="text-sm text-stone-600">
              Certeza del modelo: {clasificacion.certeza_porcentaje}%
            </span>
            <span className="text-xs text-stone-400">{clasificacion.modelo}</span>
          </div>

          <div>
            <label className="text-sm font-semibold text-stone-800">
              Respuesta sugerida para el cliente
            </label>
            <p className="text-xs text-stone-500">
              Revísala. Puedes editarla antes de aprobarla. No se guarda hasta que decidas.
            </p>
            <textarea
              rows={4}
              value={textoRespuesta}
              onChange={(e) => setTextoRespuesta(e.target.value)}
              disabled={!pendiente || cargando}
              className="mt-2 w-full resize-y rounded-xl border border-stone-300 p-4 text-sm leading-relaxed text-stone-800 focus:border-stone-900 focus:outline-none focus:ring-1 focus:ring-stone-900 disabled:bg-stone-50"
            />
          </div>

          {pendiente ? (
            <div className="flex flex-wrap gap-3">
              <button
                type="button"
                onClick={() => decidir(fueEditado ? "editar" : "aprobar")}
                disabled={cargando}
                className="rounded-xl bg-emerald-700 px-5 py-2.5 text-sm font-semibold text-white shadow transition hover:bg-emerald-800 active:scale-95 disabled:opacity-40"
              >
                {fueEditado ? "Guardar mi versión editada" : "Aprobar y guardar"}
              </button>
              <button
                type="button"
                onClick={() => decidir("rechazar")}
                disabled={cargando}
                className="rounded-xl border border-stone-300 bg-white px-5 py-2.5 text-sm font-medium text-stone-700 transition hover:bg-stone-50 active:scale-95 disabled:opacity-40"
              >
                Rechazar
              </button>
            </div>
          ) : (
            decision && (
              <div className="rounded-xl border border-stone-200 bg-stone-50 p-4 text-sm text-stone-800">
                <p className="font-semibold">{decision.mensaje}</p>
                <p className="mt-1 text-xs text-stone-500">Estado: {decision.estado}</p>
              </div>
            )
          )}
        </section>
      )}
    </div>
  );
}