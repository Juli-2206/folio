import { useReducer, useState } from "react";
import { mensajeError } from "../api/client";
import { actualizarHallazgo, crearHallazgo } from "../api/folio";

const inicial = {
  titulo: "",
  antecedente: "",
  descripcion: "",
  causas: "",
  efectos: "",
  nivel_riesgo: "medio",
  planes: [{ accion: "", responsable: "", fecha_compromiso: "" }],
};

// useReducer: formulario con una lista dinámica de planes de acción.
function reducer(estado, accion) {
  switch (accion.type) {
    case "CAMPO":
      return { ...estado, [accion.campo]: accion.valor };
    case "PLAN":
      return {
        ...estado,
        planes: estado.planes.map((p, i) => (i === accion.indice ? { ...p, [accion.campo]: accion.valor } : p)),
      };
    case "AGREGAR_PLAN":
      return { ...estado, planes: [...estado.planes, { accion: "", responsable: "", fecha_compromiso: "" }] };
    case "QUITAR_PLAN":
      return { ...estado, planes: estado.planes.filter((_, i) => i !== accion.indice) };
    case "REINICIAR":
      return inicial;
    default:
      return estado;
  }
}

const CAMPOS = [
  ["antecedente", "Antecedente (criterio)"],
  ["descripcion", "Descripción del hallazgo (condición)"],
  ["causas", "Causas"],
  ["efectos", "Efectos"],
];

// Con `hallazgo` el formulario corrige uno existente (incluidos sus planes); sin él, registra uno nuevo.
export default function HallazgoForm({ alcanceId, hallazgo, alGuardar, alCancelar }) {
  const [estado, dispatch] = useReducer(
    reducer,
    hallazgo,
    (h) =>
      h
        ? {
            ...Object.fromEntries(Object.keys(inicial).map((k) => [k, h[k]])),
            planes: h.planes.map(({ accion, responsable, fecha_compromiso }) => ({ accion, responsable, fecha_compromiso })),
          }
        : inicial
  );
  const [error, setError] = useState("");
  const campo = (e) => dispatch({ type: "CAMPO", campo: e.target.name, valor: e.target.value });

  async function guardar(e) {
    e.preventDefault();
    setError("");
    try {
      if (hallazgo) await actualizarHallazgo(hallazgo.id, estado);
      else await crearHallazgo(alcanceId, estado);
      dispatch({ type: "REINICIAR" });
      alGuardar();
    } catch (err) {
      setError(mensajeError(err));
    }
  }

  return (
    <form className="tarjeta formulario" onSubmit={guardar}>
      <h3>{hallazgo ? "Corregir hallazgo" : "Nuevo hallazgo"}</h3>
      <div className="fila">
        <label className="ancho">
          Título
          <input name="titulo" value={estado.titulo} onChange={campo} required />
        </label>
        <label>
          Nivel de riesgo
          <select name="nivel_riesgo" value={estado.nivel_riesgo} onChange={campo}>
            <option value="alto">Alto</option>
            <option value="medio">Medio</option>
            <option value="bajo">Bajo</option>
          </select>
        </label>
      </div>
      {CAMPOS.map(([nombre, etiqueta]) => (
        <label key={nombre}>
          {etiqueta}
          <textarea name={nombre} value={estado[nombre]} onChange={campo} rows={2} required />
        </label>
      ))}

      <h4>Planes de acción</h4>
      {estado.planes.map((plan, i) => (
        <div className="fila plan" key={i}>
          <label className="ancho">
            Acción
            <input
              value={plan.accion}
              onChange={(e) => dispatch({ type: "PLAN", indice: i, campo: "accion", valor: e.target.value })}
              required
            />
          </label>
          <label>
            Responsable
            <input
              value={plan.responsable}
              onChange={(e) => dispatch({ type: "PLAN", indice: i, campo: "responsable", valor: e.target.value })}
              required
            />
          </label>
          <label>
            Fecha compromiso
            <input
              type="date"
              value={plan.fecha_compromiso}
              onChange={(e) => dispatch({ type: "PLAN", indice: i, campo: "fecha_compromiso", valor: e.target.value })}
              required
            />
          </label>
          {estado.planes.length > 1 && (
            <button type="button" className="secundario" onClick={() => dispatch({ type: "QUITAR_PLAN", indice: i })}>
              Quitar
            </button>
          )}
        </div>
      ))}
      <button type="button" className="secundario" onClick={() => dispatch({ type: "AGREGAR_PLAN" })}>
        + Agregar plan
      </button>

      {error && <p className="error">{error}</p>}
      <div className="acciones">
        <button>{hallazgo ? "Guardar cambios" : "Guardar hallazgo"}</button>
        <button type="button" className="secundario" onClick={alCancelar}>
          Cancelar
        </button>
      </div>
    </form>
  );
}
