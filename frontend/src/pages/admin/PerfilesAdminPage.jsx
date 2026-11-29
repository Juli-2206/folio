import { useState } from "react";
import { mensajeError } from "../../api/client";
import { admin } from "../../api/folio";
import { useApi } from "../../hooks/useApi";

const VACIO = { nombre: "", descripcion: "", activo: true };

export default function PerfilesAdminPage() {
  const { datos: perfiles, error, recargar } = useApi(admin.perfiles.listar);
  const [editando, setEditando] = useState(null); // null = cerrado, {} = nuevo, {id..} = edición
  const [aviso, setAviso] = useState("");

  async function ejecutar(promesa) {
    setAviso("");
    try {
      await promesa;
      setEditando(null);
      await recargar();
    } catch (err) {
      setAviso(mensajeError(err));
    }
  }

  function guardar(e) {
    e.preventDefault();
    const datos = { nombre: editando.nombre, descripcion: editando.descripcion, activo: editando.activo };
    ejecutar(editando.id ? admin.perfiles.editar(editando.id, datos) : admin.perfiles.crear(datos));
  }

  function eliminar(p) {
    if (window.confirm(`¿Eliminar el perfil "${p.nombre}"?`)) ejecutar(admin.perfiles.eliminar(p.id));
  }

  return (
    <div>
      <div className="encabezado">
        <p className="sutil">Cada auditoría pertenece a un perfil. Los usuarios solo ven las auditorías de sus perfiles.</p>
        <button onClick={() => setEditando({ ...VACIO })}>Nuevo perfil</button>
      </div>
      {(error || aviso) && <p className="error">{error || aviso}</p>}

      {editando && (
        <form className="tarjeta formulario" onSubmit={guardar}>
          <h3>{editando.id ? "Editar perfil" : "Nuevo perfil"}</h3>
          <div className="fila">
            <label>
              Nombre
              <input value={editando.nombre} onChange={(e) => setEditando({ ...editando, nombre: e.target.value })} required />
            </label>
            <label className="ancho">
              Descripción
              <input
                value={editando.descripcion}
                onChange={(e) => setEditando({ ...editando, descripcion: e.target.value })}
              />
            </label>
            <label className="check">
              <input
                type="checkbox"
                checked={editando.activo}
                onChange={(e) => setEditando({ ...editando, activo: e.target.checked })}
              />
              Activo
            </label>
          </div>
          <div className="acciones">
            <button>Guardar</button>
            <button type="button" className="secundario" onClick={() => setEditando(null)}>
              Cancelar
            </button>
          </div>
        </form>
      )}

      {perfiles && (
        <table className="tabla">
          <thead>
            <tr>
              <th>Perfil</th>
              <th>Descripción</th>
              <th>Usuarios</th>
              <th>Auditorías</th>
              <th>Estado</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {perfiles.map((p) => (
              <tr key={p.id}>
                <td>
                  <strong>{p.nombre}</strong>
                </td>
                <td>{p.descripcion}</td>
                <td>{p.usuarios}</td>
                <td>{p.auditorias}</td>
                <td>{p.activo ? "Activo" : "Inactivo"}</td>
                <td className="acciones-fila">
                  <button className="enlace" onClick={() => setEditando({ ...p })}>
                    Editar
                  </button>
                  {p.usuarios === 0 && p.auditorias === 0 && (
                    <button className="enlace peligro" onClick={() => eliminar(p)}>
                      Eliminar
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
