import { useReducer, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { mensajeError } from "../api/client";
import { crearAuditoria, perfilesActivos } from "../api/folio";
import EquipoSelector from "../components/EquipoSelector";
import { useAuth } from "../context/AuthContext";
import { useApi } from "../hooks/useApi";
import { diasHabiles, fechaCorta } from "../utils/fechas";

const FASES = [
  { tipo: "planeacion", nombre: "Planeación", color: "#2563EB" },
  { tipo: "ejecucion", nombre: "Ejecución", color: "#EA580C" },
  { tipo: "reporte", nombre: "Reporte", color: "#16A34A" },
];

const inicial = {
  codigo: "",
  nombre: "",
  objetivo: "",
  perfil_id: "",
  periodo_desde: "",
  periodo_hasta: "",
  fases: { planeacion: { inicio: "", fin: "" }, ejecucion: { inicio: "", fin: "" }, reporte: { inicio: "", fin: "" } },
  equipo: [],
};

function reducer(estado, accion) {
  switch (accion.type) {
    case "CAMPO":
      return { ...estado, [accion.campo]: accion.valor, ...(accion.campo === "perfil_id" ? { equipo: [] } : {}) };
    case "FASE":
      return {
        ...estado,
        fases: { ...estado.fases, [accion.tipo]: { ...estado.fases[accion.tipo], [accion.campo]: accion.valor } },
      };
    case "EQUIPO":
      return { ...estado, equipo: accion.equipo };
    default:
      return estado;
  }
}

// Revisa las fechas en la interfaz (la API vuelve a validarlas)
function erroresFases(fases) {
  const errores = [];
  FASES.forEach(({ tipo, nombre }, i) => {
    const { inicio, fin } = fases[tipo];
    if (inicio && fin && fin < inicio) errores.push(`${nombre}: el fin es anterior al inicio.`);
    const anterior = FASES[i - 1] && fases[FASES[i - 1].tipo];
    if (anterior?.fin && inicio && inicio <= anterior.fin) errores.push(`${nombre} debe empezar después de ${FASES[i - 1].nombre}.`);
  });
  return errores;
}

export default function NuevaAuditoriaPage() {
  const { usuario, puede } = useAuth();
  const navegar = useNavigate();
  const [estado, dispatch] = useReducer(reducer, inicial);
  const [error, setError] = useState("");
  const [enviando, setEnviando] = useState(false);
  const { datos: todos } = useApi(perfilesActivos);

  const perfiles = puede("perfiles.todos")
    ? todos ?? []
    : usuario.asignaciones.filter((a) => a.nivel === "editar").map((a) => a.perfil);
  const campo = (e) => dispatch({ type: "CAMPO", campo: e.target.name, valor: e.target.value });
  const errores = erroresFases(estado.fases);
  const primera = estado.fases.planeacion.inicio;
  const ultima = estado.fases.reporte.fin;

  async function guardar(e) {
    e.preventDefault();
    setError("");
    if (estado.equipo.length === 0) return setError("Agregue al menos un integrante al equipo auditor.");
    setEnviando(true);
    try {
      const nueva = await crearAuditoria({
        codigo: estado.codigo,
        nombre: estado.nombre,
        objetivo: estado.objetivo,
        perfil_id: Number(estado.perfil_id),
        periodo_desde: estado.periodo_desde,
        periodo_hasta: estado.periodo_hasta,
        fases: FASES.map(({ tipo }) => ({ tipo, ...estado.fases[tipo] })),
        equipo: estado.equipo.map((m) => ({ usuario_id: m.usuario.id, funcion: m.funcion })),
      });
      navegar(`/auditorias/${nueva.id}`, { replace: true });
    } catch (err) {
      setError(mensajeError(err));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <form className="pagina-formulario" onSubmit={guardar}>
      <p>
        <Link to="/auditorias">← Auditorías</Link>
      </p>
      <h1>Nueva auditoría</h1>
      <p className="sutil">Los datos, las fases y el equipo se registran una vez y aparecen en el informe.</p>

      <section className="tarjeta seccion formulario">
        <h2 className="sin-margen"><span className="paso">1</span> Datos generales</h2>
        <div className="rejilla-4">
          <label>
            Código
            <input name="codigo" value={estado.codigo} onChange={campo} placeholder="AI_TI_1_2027" required />
          </label>
          <label className="span-2">
            Nombre
            <input name="nombre" value={estado.nombre} onChange={campo} required />
          </label>
          <label>
            Perfil
            <select name="perfil_id" value={estado.perfil_id} onChange={campo} required>
              <option value="">Seleccione…</option>
              {perfiles.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.nombre}
                </option>
              ))}
            </select>
          </label>
          <label className="span-2">
            Objetivo
            <textarea name="objetivo" value={estado.objetivo} onChange={campo} rows={2} required />
          </label>
          <label>
            Periodo evaluado desde
            <input type="date" name="periodo_desde" value={estado.periodo_desde} onChange={campo} required />
          </label>
          <label>
            Periodo evaluado hasta
            <input type="date" name="periodo_hasta" value={estado.periodo_hasta} onChange={campo} required />
          </label>
        </div>
      </section>

      <section className="tarjeta seccion formulario">
        <div className="encabezado">
          <h2 className="sin-margen"><span className="paso">2</span> Fases y tiempos</h2>
          {primera && ultima && (
            <p className="sutil sin-margen">
              Total: {fechaCorta(primera)} – {fechaCorta(ultima)} · {diasHabiles(primera, ultima)} días hábiles
            </p>
          )}
        </div>
        <div className="tabla-fases">
          <span className="etiqueta">Fase</span>
          <span className="etiqueta">Inicio</span>
          <span className="etiqueta">Fin</span>
          <span className="etiqueta">Duración</span>
          {FASES.map(({ tipo, nombre, color }) => (
            <div key={tipo} className="fila-fase">
              <span className="nombre-fase">
                <span className="punto" style={{ background: color }} />
                {nombre}
              </span>
              <input
                type="date"
                aria-label={`Inicio de ${nombre}`}
                value={estado.fases[tipo].inicio}
                onChange={(e) => dispatch({ type: "FASE", tipo, campo: "inicio", valor: e.target.value })}
                required
              />
              <input
                type="date"
                aria-label={`Fin de ${nombre}`}
                value={estado.fases[tipo].fin}
                min={estado.fases[tipo].inicio || undefined}
                onChange={(e) => dispatch({ type: "FASE", tipo, campo: "fin", valor: e.target.value })}
                required
              />
              <span>
                {estado.fases[tipo].inicio && estado.fases[tipo].fin
                  ? `${diasHabiles(estado.fases[tipo].inicio, estado.fases[tipo].fin)} días hábiles`
                  : "—"}
              </span>
            </div>
          ))}
          <div className="fila-fase">
            <span className="nombre-fase">
              <span className="punto" style={{ background: "#F2C94C" }} />
              Seguimiento
            </span>
            <span className="sutil span-3">Según las fechas de los planes de acción de cada hallazgo</span>
          </div>
        </div>
        {errores.map((e) => (
          <p key={e} className="error sin-margen">
            {e}
          </p>
        ))}
        <p className="sutil pequeno sin-margen">
          Después de creada la auditoría, solo el Auditor Senior y el Auditor General pueden ampliar las fases.
        </p>
      </section>

      <section className="tarjeta seccion formulario">
        <h2 className="sin-margen"><span className="paso">3</span> Equipo auditor</h2>
        <EquipoSelector
          perfilId={estado.perfil_id ? Number(estado.perfil_id) : null}
          miembros={estado.equipo}
          alCambiar={(equipo) => dispatch({ type: "EQUIPO", equipo })}
        />
      </section>

      {error && <p className="error">{error}</p>}
      <div className="acciones derecha">
        <Link to="/auditorias" className="boton secundario">
          Cancelar
        </Link>
        <button disabled={enviando || errores.length > 0}>{enviando ? "Creando…" : "Crear auditoría"}</button>
      </div>
    </form>
  );
}
