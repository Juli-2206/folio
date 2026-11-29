import { useState } from "react";
import { mensajeError } from "../api/client";
import { comentar, resolverComentario } from "../api/folio";
import { useAuth } from "../context/AuthContext";
import { NivelBadge } from "./EstadoBadge";

const ETIQUETAS = {
  titulo: "Título",
  antecedente: "Antecedente",
  descripcion: "Descripción",
  causas: "Causas",
  efectos: "Efectos",
  planes: "Planes de acción",
};

export default function HallazgoCard({ hallazgo, numero, estadoAuditoria, soloLectura, alCambiar }) {
  const { puede } = useAuth();
  const [campo, setCampo] = useState("descripcion");
  const [texto, setTexto] = useState("");
  const [error, setError] = useState("");

  const abiertos = hallazgo.comentarios.filter((c) => !c.resuelto);
  const puedeComentar = puede("revision.comentar") && estadoAuditoria !== "aprobada" && !soloLectura;

  async function enviarComentario(e) {
    e.preventDefault();
    setError("");
    try {
      await comentar(hallazgo.id, { campo, texto });
      setTexto("");
      alCambiar();
    } catch (err) {
      setError(mensajeError(err));
    }
  }

  async function resolver(id) {
    await resolverComentario(id);
    alCambiar();
  }

  return (
    <article className="hallazgo">
      <header>
        <h4>
          {numero} {hallazgo.titulo}
        </h4>
        <NivelBadge nivel={hallazgo.nivel_riesgo} />
      </header>
      <dl>
        {["antecedente", "descripcion", "causas", "efectos"].map((c) => (
          <div key={c}>
            <dt>{ETIQUETAS[c]}</dt>
            <dd>{hallazgo[c]}</dd>
          </div>
        ))}
        <div>
          <dt>Planes de acción</dt>
          <dd>
            <ul>
              {hallazgo.planes.map((p) => (
                <li key={p.id}>
                  {p.accion} — <strong>{p.responsable}</strong> ({p.fecha_compromiso})
                </li>
              ))}
            </ul>
          </dd>
        </div>
      </dl>

      {hallazgo.comentarios.length > 0 && (
        <div className="comentarios">
          <h5>Comentarios de revisión ({abiertos.length} abiertos)</h5>
          {hallazgo.comentarios.map((c) => (
            <div key={c.id} className={`comentario ${c.resuelto ? "resuelto" : ""}`}>
              <span className="campo">{ETIQUETAS[c.campo]}</span> {c.texto}
              <small>
                {" "}
                — {c.autor.nombre}
                {c.resuelto ? " · resuelto" : ""}
              </small>
              {!c.resuelto && puede("revision.resolver") && !soloLectura && (
                <button className="enlace" onClick={() => resolver(c.id)}>
                  Marcar resuelto
                </button>
              )}
            </div>
          ))}
        </div>
      )}

      {puedeComentar && (
        <form className="fila comentar" onSubmit={enviarComentario}>
          <select value={campo} onChange={(e) => setCampo(e.target.value)}>
            {Object.entries(ETIQUETAS).map(([valor, etiqueta]) => (
              <option key={valor} value={valor}>
                {etiqueta}
              </option>
            ))}
          </select>
          <input value={texto} onChange={(e) => setTexto(e.target.value)} placeholder="Escriba su comentario" required />
          <button>Comentar</button>
          {error && <p className="error">{error}</p>}
        </form>
      )}
    </article>
  );
}
