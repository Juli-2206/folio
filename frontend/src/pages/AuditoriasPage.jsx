import { useState } from "react";
import { Link } from "react-router-dom";
import { listarAuditorias, perfilesActivos } from "../api/folio";
import EstadoBadge from "../components/EstadoBadge";
import { useAuth } from "../context/AuthContext";
import { useApi } from "../hooks/useApi";


export default function AuditoriasPage() {
  const { usuario, puede } = useAuth();
  const [filtro, setFiltro] = useState("");
  const { datos: auditorias, cargando, error } = useApi(() => listarAuditorias(filtro), [filtro]);
  const { datos: todos } = useApi(perfilesActivos);

  // Perfiles que el usuario puede consultar: todos (Auditor General) o los asignados
  const misPerfiles = puede("perfiles.todos") ? todos ?? [] : usuario.perfiles;
  // Solo se crean auditorías en perfiles con nivel "editar"
  const perfilesEdicion = puede("perfiles.todos")
    ? misPerfiles
    : usuario.asignaciones.filter((a) => a.nivel === "editar").map((a) => a.perfil);


  return (
    <section>
      <div className="encabezado">
        <h1>Auditorías</h1>
        {puede("auditorias.crear") && perfilesEdicion.length > 0 && (
          <Link to="/auditorias/nueva" className="boton">
            Nueva auditoría
          </Link>
        )}
      </div>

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
