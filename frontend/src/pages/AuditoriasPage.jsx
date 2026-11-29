import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { mensajeError } from "../api/client";
import { crearAuditoria, listarAuditorias } from "../api/folio";
import EstadoBadge from "../components/EstadoBadge";
import { puede, useAuth } from "../context/AuthContext";
import { useApi } from "../hooks/useApi";

const VACIA = { codigo: "", nombre: "", objetivo: "", periodo_desde: "", periodo_hasta: "" };

export default function AuditoriasPage() {
  const { usuario } = useAuth();
  const navegar = useNavigate();
  const { datos: auditorias, cargando, error } = useApi(listarAuditorias);

  const [mostrarForm, setMostrarForm] = useState(false);
  const [form, setForm] = useState(VACIA);
  const [errorForm, setErrorForm] = useState("");

  const cambiar = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  async function guardar(e) {
    e.preventDefault();
    setErrorForm("");
    try {
      const nueva = await crearAuditoria(form);
      navegar(`/auditorias/${nueva.id}`); // navegación programática al detalle
    } catch (err) {
      setErrorForm(mensajeError(err));
    }
  }

  return (
    <section>
      <div className="encabezado">
        <h1>Auditorías</h1>
        {puede.editar(usuario) && (
          <button onClick={() => setMostrarForm(!mostrarForm)}>{mostrarForm ? "Cancelar" : "Nueva auditoría"}</button>
        )}
      </div>

      {mostrarForm && (
        <form className="tarjeta formulario" onSubmit={guardar}>
          <div className="fila">
            <label>
              Código
              <input name="codigo" value={form.codigo} onChange={cambiar} placeholder="AI_TI_1_2027" required />
            </label>
            <label className="ancho">
              Nombre
              <input name="nombre" value={form.nombre} onChange={cambiar} required />
            </label>
          </div>
          <label>
            Objetivo
            <textarea name="objetivo" value={form.objetivo} onChange={cambiar} rows={3} required />
          </label>
          <div className="fila">
            <label>
              Periodo desde
              <input type="date" name="periodo_desde" value={form.periodo_desde} onChange={cambiar} required />
            </label>
            <label>
              Periodo hasta
              <input type="date" name="periodo_hasta" value={form.periodo_hasta} onChange={cambiar} required />
            </label>
          </div>
          {errorForm && <p className="error">{errorForm}</p>}
          <button>Crear auditoría</button>
        </form>
      )}

      {cargando && <p>Cargando…</p>}
      {error && <p className="error">{error}</p>}
      {auditorias && auditorias.length === 0 && <p className="sutil">Aún no hay auditorías registradas.</p>}
      {auditorias && auditorias.length > 0 && (
        <table className="tabla">
          <thead>
            <tr>
              <th>Código</th>
              <th>Nombre</th>
              <th>Periodo</th>
              <th>Estado</th>
            </tr>
          </thead>
          <tbody>
            {auditorias.map((a) => (
              <tr key={a.id}>
                <td>
                  <Link to={`/auditorias/${a.id}`}>{a.codigo}</Link>
                </td>
                <td>{a.nombre}</td>
                <td>
                  {a.periodo_desde} a {a.periodo_hasta}
                </td>
                <td>
                  <EstadoBadge estado={a.estado} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}
