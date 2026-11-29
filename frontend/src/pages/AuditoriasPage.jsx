import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { mensajeError } from "../api/client";
import { crearAuditoria, listarAuditorias, perfilesActivos } from "../api/folio";
import EstadoBadge from "../components/EstadoBadge";
import { useAuth } from "../context/AuthContext";
import { useApi } from "../hooks/useApi";

const VACIA = { codigo: "", nombre: "", objetivo: "", periodo_desde: "", periodo_hasta: "", perfil_id: "" };

export default function AuditoriasPage() {
  const { usuario, puede } = useAuth();
  const navegar = useNavigate();
  const [filtro, setFiltro] = useState("");
  const { datos: auditorias, cargando, error } = useApi(() => listarAuditorias(filtro), [filtro]);
  const { datos: todos } = useApi(perfilesActivos);

  // Perfiles que el usuario puede consultar: todos (Auditor General) o los asignados
  const misPerfiles = puede("perfiles.todos") ? todos ?? [] : usuario.perfiles;
  // Solo se crean auditorías en perfiles con nivel "editar"
  const perfilesEdicion = puede("perfiles.todos")
    ? misPerfiles
    : usuario.asignaciones.filter((a) => a.nivel === "editar").map((a) => a.perfil);

  const [mostrarForm, setMostrarForm] = useState(false);
  const [form, setForm] = useState(VACIA);
  const [errorForm, setErrorForm] = useState("");

  const cambiar = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  async function guardar(e) {
    e.preventDefault();
    setErrorForm("");
    try {
      const nueva = await crearAuditoria({ ...form, perfil_id: Number(form.perfil_id) });
      navegar(`/auditorias/${nueva.id}`); // navegación programática al detalle
    } catch (err) {
      setErrorForm(mensajeError(err));
    }
  }

  return (
    <section>
      <div className="encabezado">
        <h1>Auditorías</h1>
        {puede("auditorias.crear") && perfilesEdicion.length > 0 && (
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
            Perfil
            <select name="perfil_id" value={form.perfil_id} onChange={cambiar} required>
              <option value="">Seleccione…</option>
              {perfilesEdicion.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.nombre}
                </option>
              ))}
            </select>
          </label>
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

      <div className="filtros">
        <label>
          Perfil
          <select value={filtro} onChange={(e) => setFiltro(e.target.value)}>
            <option value="">{puede("perfiles.todos") ? "Todos los perfiles" : "Todos mis perfiles"}</option>
            {misPerfiles.map((p) => (
              <option key={p.id} value={p.id}>
                {p.nombre}
              </option>
            ))}
          </select>
        </label>
        {!puede("perfiles.todos") && (
          <p className="sutil">
            Sus perfiles:{" "}
            {usuario.asignaciones.map((a) => `${a.perfil.nombre} (${a.nivel === "editar" ? "editar" : "solo ver"})`).join(", ") ||
              "ninguno asignado"}
          </p>
        )}
      </div>

      {cargando && <p>Cargando…</p>}
      {error && <p className="error">{error}</p>}
      {auditorias && auditorias.length === 0 && <p className="sutil">Aún no hay auditorías registradas.</p>}
      {auditorias && auditorias.length > 0 && (
        <table className="tabla">
          <thead>
            <tr>
              <th>Código</th>
              <th>Nombre</th>
              <th>Perfil</th>
              <th>Periodo</th>
              <th>Estado</th>
              <th>Su acceso</th>
            </tr>
          </thead>
          <tbody>
            {auditorias.map((a) => (
              <tr key={a.id}>
                <td>
                  <Link to={`/auditorias/${a.id}`}>{a.codigo}</Link>
                </td>
                <td>{a.nombre}</td>
                <td>{a.perfil.nombre}</td>
                <td>
                  {a.periodo_desde} a {a.periodo_hasta}
                </td>
                <td>
                  <EstadoBadge estado={a.estado} />
                </td>
                <td>{a.acceso === "editar" ? "Editar" : <span className="badge badge-lectura">Solo ver</span>}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}
