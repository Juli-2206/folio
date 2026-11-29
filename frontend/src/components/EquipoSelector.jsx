import { useMemo, useState } from "react";
import { candidatosEquipo } from "../api/folio";
import { useApi } from "../hooks/useApi";
import { CARGOS, cargoSugerido } from "../utils/cargos";
import FotoUsuario from "./FotoUsuario";

/**
 * Selección del equipo auditor. `miembros` es una lista de { usuario, cargo }.
 * Solo se ofrecen los usuarios con acceso de edición al perfil de la auditoría.
 */
export default function EquipoSelector({ perfilId, miembros, alCambiar }) {
  const { datos: candidatos, cargando } = useApi(
    () => (perfilId ? candidatosEquipo(perfilId) : Promise.resolve([])),
    [perfilId]
  );
  const [busqueda, setBusqueda] = useState("");

  const elegidos = new Set(miembros.map((m) => m.usuario.id));
  const opciones = useMemo(
    () =>
      (candidatos ?? []).filter(
        (c) => !elegidos.has(c.id) && c.nombre.toLowerCase().includes(busqueda.trim().toLowerCase())
      ),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [candidatos, busqueda, miembros]
  );

  const agregar = (usuario) => {
    alCambiar([...miembros, { usuario, cargo: cargoSugerido(usuario) }]);
    setBusqueda("");
  };
  const cambiarCargo = (id, cargo) => alCambiar(miembros.map((m) => (m.usuario.id === id ? { ...m, cargo } : m)));
  const quitar = (id) => alCambiar(miembros.filter((m) => m.usuario.id !== id));

  if (!perfilId) return <p className="sutil">Seleccione primero el perfil de la auditoría.</p>;

  return (
    <div className="selector-equipo">
      <label>
        Agregar integrante
        <input
          type="search"
          value={busqueda}
          onChange={(e) => setBusqueda(e.target.value)}
          placeholder="Buscar por nombre entre los usuarios del perfil"
        />
      </label>
      {busqueda && (
        <ul className="sugerencias">
          {cargando && <li className="sutil">Buscando…</li>}
          {!cargando && opciones.length === 0 && <li className="sutil">Sin resultados</li>}
          {opciones.slice(0, 6).map((c) => (
            <li key={c.id}>
              <button type="button" className="sugerencia" onClick={() => agregar(c)}>
                <FotoUsuario usuario={c} tamano={32} />
                <span>
                  <strong>{c.nombre}</strong> <span className="sutil">· {c.cargo || c.rol.nombre}</span>
                </span>
              </button>
            </li>
          ))}
        </ul>
      )}
      {!busqueda && candidatos && opciones.length > 0 && (
        <div className="chips">
          {opciones.map((c) => (
            <button type="button" key={c.id} className="chip-boton" onClick={() => agregar(c)}>
              + {c.nombre}
            </button>
          ))}
        </div>
      )}

      <div className="integrantes">
        {miembros.map((m) => (
          <div key={m.usuario.id} className="integrante">
            <FotoUsuario usuario={m.usuario} tamano={48} />
            <div className="integrante-datos">
              <strong>{m.usuario.nombre}</strong>
              <span className="sutil">Rol en Folio: {m.usuario.rol.nombre}</span>
            </div>
            <label className="integrante-funcion">
              Cargo en la auditoría
              <select value={m.cargo} onChange={(e) => cambiarCargo(m.usuario.id, e.target.value)}>
                {CARGOS.map((cargo) => (
                  <option key={cargo} value={cargo}>
                    {cargo}
                  </option>
                ))}
              </select>
            </label>
            <button type="button" className="icono-boton" aria-label={`Quitar a ${m.usuario.nombre}`} onClick={() => quitar(m.usuario.id)}>
              ✕
            </button>
          </div>
        ))}
      </div>
      <p className="sutil pequeno">
        Al crear la auditoría, si nadie tiene el cargo Auditor General o Jefe de Auditoría, el Auditor General se
        agrega automáticamente. Al editar el equipo se guarda exactamente como lo deje.
      </p>
    </div>
  );
}
