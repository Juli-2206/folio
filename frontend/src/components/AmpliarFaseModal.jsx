import { useState } from "react";
import { mensajeError } from "../api/client";
import { ampliarFase } from "../api/folio";
import { diasHabiles, fechaCorta, rango } from "../utils/fechas";

const diaSiguiente = (iso) => {
  const d = new Date(`${iso}T00:00:00`);
  d.setDate(d.getDate() + 1);
  return d.toISOString().slice(0, 10);
};

/** Ampliar una fase del cronograma (Auditor Senior y Auditor General). */
export default function AmpliarFaseModal({ auditoria, alCerrar, alGuardar }) {
  const ampliables = auditoria.fases.filter((f) => f.fin);
  const [tipo, setTipo] = useState(ampliables.find((f) => f.estado !== "completada")?.tipo ?? ampliables[0].tipo);
  const [nuevoFin, setNuevoFin] = useState("");
  const [motivo, setMotivo] = useState("");
  const [error, setError] = useState("");
  const [enviando, setEnviando] = useState(false);

  const fase = ampliables.find((f) => f.tipo === tipo);
  const dias = nuevoFin && nuevoFin > fase.fin ? diasHabiles(diaSiguiente(fase.fin), nuevoFin) : 0;
  const siguientes = ampliables.filter((f) => f.orden > fase.orden);

  async function guardar(e) {
    e.preventDefault();
    setError("");
    setEnviando(true);
    try {
      const actualizada = await ampliarFase(auditoria.id, tipo, { nuevo_fin: nuevoFin, motivo });
      alGuardar(actualizada);
    } catch (err) {
      setError(mensajeError(err));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <div className="modal-fondo" onClick={alCerrar}>
      <form className="modal formulario" role="dialog" aria-label="Ampliar fase" onSubmit={guardar} onClick={(e) => e.stopPropagation()}>
        <h2 className="sin-margen">Ampliar fase</h2>
        <p className="sutil sin-margen">Disponible para el Auditor Senior y el Auditor General.</p>
        <label>
          Fase
          <select
            value={tipo}
            onChange={(e) => {
              setTipo(e.target.value);
              setNuevoFin("");
            }}
          >
            {ampliables.map((f) => (
              <option key={f.tipo} value={f.tipo}>
                {f.nombre} · {rango(f.inicio, f.fin)}
              </option>
            ))}
          </select>
        </label>
        <div className="fila">
          <label>
            Fin actual
            <input value={fechaCorta(fase.fin)} disabled />
          </label>
          <label>
            Nuevo fin
            <input type="date" min={diaSiguiente(fase.fin)} value={nuevoFin} onChange={(e) => setNuevoFin(e.target.value)} required />
          </label>
        </div>
        {dias > 0 && (
          <p className="aviso-ampliacion">
            +{dias} {dias === 1 ? "día hábil" : "días hábiles"}.
            {siguientes.length > 0 && ` ${siguientes.map((f) => f.nombre).join(" y ")} se corre${siguientes.length > 1 ? "n" : ""} la misma cantidad de días.`}
          </p>
        )}
        <label>
          Motivo de la ampliación
          <textarea value={motivo} onChange={(e) => setMotivo(e.target.value)} rows={3} minLength={10} required />
        </label>
        <div>
          <p className="etiqueta">Historial de ampliaciones</p>
          {fase.ampliaciones.length === 0 ? (
            <p className="sutil sin-margen pequeno">Sin ampliaciones anteriores en esta fase.</p>
          ) : (
            <ul className="historial">
              {fase.ampliaciones.map((a, i) => (
                <li key={i}>
                  {fechaCorta(a.fin_anterior)} → {fechaCorta(a.fin_nuevo)} (+{a.dias_habiles}) · {a.usuario.nombre}
                  <div className="sutil">{a.motivo}</div>
                </li>
              ))}
            </ul>
          )}
        </div>
        {error && <p className="error">{error}</p>}
        <div className="acciones derecha">
          <button type="button" className="secundario" onClick={alCerrar}>
            Cancelar
          </button>
          <button disabled={enviando || dias === 0 || motivo.trim().length < 10}>Ampliar fase</button>
        </div>
      </form>
    </div>
  );
}
