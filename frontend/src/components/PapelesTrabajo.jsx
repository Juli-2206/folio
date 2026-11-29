import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { mensajeError } from "../api/client";
import { crearPapel, descargarPapel } from "../api/folio";
import { useAuth } from "../context/AuthContext";

// Siguiente referencia libre: AP.PT.A1, AP.PT.A2...
function siguienteReferencia(papeles) {
  const usados = new Set(papeles.map((p) => p.referencia));
  let n = 1;
  while (usados.has(`AP.PT.A${n}`)) n += 1;
  return `AP.PT.A${n}`;
}

/** Lista de papeles de trabajo de la auditoría y creación de uno nuevo. */
export default function PapelesTrabajo({ auditoria, puedeCrear }) {
  const { puede } = useAuth();
  const navegar = useNavigate();
  const [form, setForm] = useState(null);
  const [error, setError] = useState("");

  async function crear(e) {
    e.preventDefault();
    setError("");
    try {
      const papel = await crearPapel(auditoria.id, form);
      navegar(`/auditorias/${auditoria.id}/papeles/${papel.id}`);
    } catch (err) {
      setError(mensajeError(err));
    }
  }

  return (
    <section className="tarjeta seccion">
      <div className="encabezado">
        <div>
          <h2 className="sin-margen">Papeles de trabajo</h2>
          <p className="sutil sin-margen pequeno">
            Documentos AP.PT.Ax independientes del informe: se alimentan durante la auditoría y se cierran al final.
          </p>
        </div>
        {puedeCrear && !form && (
          <button onClick={() => setForm({ referencia: siguienteReferencia(auditoria.alcances), nombre: "", area_proceso: "" })}>
            + Crear papel de trabajo
          </button>
        )}
      </div>

      {form && (
        <form className="fila macrotema-form" onSubmit={crear}>
          <label>
            Referencia
            <input value={form.referencia} onChange={(e) => setForm({ ...form, referencia: e.target.value })} pattern="AP\.PT\.A\d{1,2}" required />
          </label>
          <label className="ancho">
            Nombre del papel de trabajo
            <input value={form.nombre} onChange={(e) => setForm({ ...form, nombre: e.target.value })} minLength={3} required autoFocus />
          </label>
          <label className="ancho">
            Área/Proceso/Procedimiento
            <input value={form.area_proceso} onChange={(e) => setForm({ ...form, area_proceso: e.target.value })} />
          </label>
          <button type="button" className="secundario" onClick={() => setForm(null)}>
            Cancelar
          </button>
          <button>Crear</button>
        </form>
      )}
      {error && <p className="error sin-margen">{error}</p>}

      {auditoria.alcances.length === 0 && !form && <p className="sutil sin-margen">Aún no hay papeles de trabajo.</p>}
      <div className="lista-papeles">
        {auditoria.alcances.map((p) => (
          <div key={p.id} className="papel-item">
            <div className="papel-icono" aria-hidden="true">
              PT
            </div>
            <div className="papel-datos">
              <Link to={`/auditorias/${auditoria.id}/papeles/${p.id}`} className="papel-titulo">
                {p.referencia} · {p.nombre}
              </Link>
              <span className="sutil pequeno">
                {p.area_proceso || "Sin área"} · Elaboró: {p.elaboro?.nombre ?? "—"}
                {p.actualizado_en && ` · Actualizado ${new Date(p.actualizado_en).toLocaleDateString("es-CO")}`}
              </span>
            </div>
            <span className={`chip-papel ${p.estado}`}>{p.estado === "cerrado" ? "Cerrado" : "Abierto"}</span>
            <div className="acciones">
              {puede("informe.descargar") && (
                <button className="enlace" onClick={() => descargarPapel(p, auditoria.codigo).catch((e) => setError(mensajeError(e)))}>
                  Descargar .docx
                </button>
              )}
              <Link className="boton secundario" to={`/auditorias/${auditoria.id}/papeles/${p.id}`}>
                Abrir
              </Link>
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
