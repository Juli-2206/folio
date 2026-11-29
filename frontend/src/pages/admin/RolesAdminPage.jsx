import { useMemo, useState } from "react";
import { mensajeError } from "../../api/client";
import { admin } from "../../api/folio";
import { useApi } from "../../hooks/useApi";

const VACIO = { nombre: "", descripcion: "", permisos: [] };

export default function RolesAdminPage() {
  const { datos: roles, error, recargar } = useApi(admin.roles.listar);
  const { datos: catalogo } = useApi(admin.roles.permisos);
  const [editando, setEditando] = useState(null);
  const [aviso, setAviso] = useState("");

  // Agrupa el catálogo de permisos por grupo (Auditorías, Revisión, ...)
  const grupos = useMemo(() => {
    const salida = {};
    (catalogo ?? []).forEach((p) => (salida[p.grupo] ??= []).push(p));
    return salida;
  }, [catalogo]);
  const descripcion = (codigo) => catalogo?.find((p) => p.codigo === codigo)?.descripcion ?? codigo;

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

  function alternar(codigo) {
    const permisos = editando.permisos.includes(codigo)
      ? editando.permisos.filter((p) => p !== codigo)
      : [...editando.permisos, codigo];
    setEditando({ ...editando, permisos });
  }

  function guardar(e) {
    e.preventDefault();
    const datos = { nombre: editando.nombre, descripcion: editando.descripcion, permisos: editando.permisos };
    ejecutar(editando.id ? admin.roles.editar(editando.id, datos) : admin.roles.crear(datos));
  }

  return (
    <div>
      <div className="encabezado">
        <p className="sutil">Cada rol define qué puede hacer el usuario. Marque los permisos de cada rol.</p>
        <button onClick={() => setEditando({ ...VACIO })}>Nuevo rol</button>
      </div>
      {(error || aviso) && <p className="error">{error || aviso}</p>}

      {editando && (
        <form className="tarjeta formulario" onSubmit={guardar}>
          <h3>{editando.id ? `Editar rol: ${editando.nombre}` : "Nuevo rol"}</h3>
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
          </div>
          <div className="permisos">
            {Object.entries(grupos).map(([grupo, lista]) => (
              <fieldset key={grupo}>
                <legend>{grupo}</legend>
                {lista.map((p) => (
                  <label key={p.codigo} className="check">
                    <input type="checkbox" checked={editando.permisos.includes(p.codigo)} onChange={() => alternar(p.codigo)} />
                    {p.descripcion}
                  </label>
                ))}
              </fieldset>
            ))}
          </div>
          <div className="acciones">
            <button>Guardar</button>
            <button type="button" className="secundario" onClick={() => setEditando(null)}>
              Cancelar
            </button>
          </div>
        </form>
      )}

      {roles &&
        roles.map((r) => (
          <div key={r.id} className="tarjeta">
            <div className="encabezado">
              <div>
                <h3>{r.nombre}</h3>
                <p className="sutil">
                  {r.descripcion} · {r.usuarios} {r.usuarios === 1 ? "usuario" : "usuarios"}
                </p>
              </div>
              <div className="acciones">
                <button className="secundario" onClick={() => setEditando({ ...r })}>
                  Editar
                </button>
                {r.usuarios === 0 && (
                  <button
                    className="secundario peligro"
                    onClick={() => window.confirm(`¿Eliminar el rol "${r.nombre}"?`) && ejecutar(admin.roles.eliminar(r.id))}
                  >
                    Eliminar
                  </button>
                )}
              </div>
            </div>
            <div className="chips">
              {r.permisos.map((p) => (
                <span key={p} className="chip">
                  {descripcion(p)}
                </span>
              ))}
            </div>
          </div>
        ))}
    </div>
  );
}
