import { useState } from "react";
import { mensajeError } from "../../api/client";
import { admin, perfilesActivos } from "../../api/folio";
import { useAuth } from "../../context/AuthContext";
import { useApi } from "../../hooks/useApi";

const VACIO = {
  nombre: "",
  cargo: "",
  telefono: "",
  email: "",
  rol_id: "",
  perfil_ids: [],
  activo: true,
  password_inicial: "",
};

export default function UsuariosAdminPage() {
  const { usuario: yo } = useAuth();
  const { datos: usuarios, error, recargar } = useApi(admin.usuarios.listar);
  const { datos: roles } = useApi(admin.roles.listar);
  const { datos: perfiles } = useApi(perfilesActivos);

  const [form, setForm] = useState(null);
  const [restablecer, setRestablecer] = useState(null); // { id, nombre, nueva }
  const [aviso, setAviso] = useState({ tipo: "", texto: "" });

  const cambiar = (e) => setForm({ ...form, [e.target.name]: e.target.value });
  const alternarPerfil = (id) =>
    setForm({
      ...form,
      perfil_ids: form.perfil_ids.includes(id) ? form.perfil_ids.filter((p) => p !== id) : [...form.perfil_ids, id],
    });

  function editar(u) {
    setRestablecer(null);
    setForm({
      id: u.id,
      nombre: u.nombre,
      cargo: u.cargo,
      telefono: u.telefono,
      email: u.email,
      rol_id: u.rol.id,
      perfil_ids: u.perfiles.map((p) => p.id),
      activo: u.activo,
    });
  }

  async function ejecutar(promesa, exito) {
    setAviso({ tipo: "", texto: "" });
    try {
      await promesa;
      setForm(null);
      setRestablecer(null);
      setAviso({ tipo: "ok", texto: exito });
      await recargar();
    } catch (err) {
      setAviso({ tipo: "error", texto: mensajeError(err) });
    }
  }

  function guardar(e) {
    e.preventDefault();
    const { id, password_inicial, ...datos } = form;
    datos.rol_id = Number(datos.rol_id);
    if (id) ejecutar(admin.usuarios.editar(id, datos), "Usuario actualizado.");
    else ejecutar(admin.usuarios.crear({ ...datos, password_inicial }), "Usuario creado. Deberá cambiar su contraseña al ingresar.");
  }

  const rolSeleccionado = roles?.find((r) => r.id === Number(form?.rol_id));
  const veTodos = rolSeleccionado?.permisos.includes("perfiles.todos");

  return (
    <div>
      <div className="encabezado">
        <p className="sutil">Datos del auditor, acceso, rol y perfiles asignados.</p>
        <div className="acciones">
          <button className="secundario" onClick={() => admin.usuarios.exportar()}>
            Exportar (CSV)
          </button>
          <button onClick={() => setForm({ ...VACIO })}>Nuevo usuario</button>
        </div>
      </div>
      {error && <p className="error">{error}</p>}
      {aviso.texto && <p className={aviso.tipo === "ok" ? "exito" : "error"}>{aviso.texto}</p>}

      {form && (
        <form className="tarjeta formulario" onSubmit={guardar}>
          <h3>{form.id ? `Editar usuario: ${form.nombre}` : "Nuevo usuario"}</h3>
          <h4>Datos del auditor</h4>
          <div className="fila">
            <label className="ancho">
              Nombre completo
              <input name="nombre" value={form.nombre} onChange={cambiar} required />
            </label>
            <label>
              Cargo
              <input name="cargo" value={form.cargo} onChange={cambiar} />
            </label>
            <label>
              Teléfono
              <input name="telefono" value={form.telefono} onChange={cambiar} />
            </label>
          </div>

          <h4>Datos de acceso</h4>
          <div className="fila">
            <label className="ancho">
              Correo (usuario)
              <input type="email" name="email" value={form.email} onChange={cambiar} required />
            </label>
            {!form.id && (
              <label>
                Contraseña temporal
                <input
                  type="password"
                  name="password_inicial"
                  value={form.password_inicial}
                  onChange={cambiar}
                  required
                  autoComplete="new-password"
                />
              </label>
            )}
            <label>
              Rol
              <select name="rol_id" value={form.rol_id} onChange={cambiar} required>
                <option value="">Seleccione…</option>
                {roles?.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.nombre}
                  </option>
                ))}
              </select>
            </label>
            <label className="check">
              <input
                type="checkbox"
                checked={form.activo}
                disabled={form.id === yo.id}
                onChange={(e) => setForm({ ...form, activo: e.target.checked })}
              />
              Activo
            </label>
          </div>
          {!form.id && (
            <p className="sutil">
              Mínimo 10 caracteres con mayúscula, minúscula, número y símbolo. El usuario la cambiará al ingresar.
            </p>
          )}

          <h4>Perfiles asignados</h4>
          {veTodos ? (
            <p className="sutil">Este rol ve todos los perfiles; no necesita perfiles asignados.</p>
          ) : (
            <div className="fila">
              {perfiles?.map((p) => (
                <label key={p.id} className="check">
                  <input type="checkbox" checked={form.perfil_ids.includes(p.id)} onChange={() => alternarPerfil(p.id)} />
                  {p.nombre}
                </label>
              ))}
            </div>
          )}

          <div className="acciones">
            <button>Guardar</button>
            <button type="button" className="secundario" onClick={() => setForm(null)}>
              Cancelar
            </button>
          </div>
        </form>
      )}

      {restablecer && (
        <form
          className="tarjeta formulario"
          onSubmit={(e) => {
            e.preventDefault();
            ejecutar(admin.usuarios.restablecer(restablecer.id, restablecer.nueva), "Contraseña temporal asignada.");
          }}
        >
          <h3>Restablecer contraseña de {restablecer.nombre}</h3>
          <div className="fila">
            <label className="ancho">
              Contraseña temporal
              <input
                type="password"
                value={restablecer.nueva}
                onChange={(e) => setRestablecer({ ...restablecer, nueva: e.target.value })}
                required
                autoComplete="new-password"
              />
            </label>
            <button>Asignar</button>
            <button type="button" className="secundario" onClick={() => setRestablecer(null)}>
              Cancelar
            </button>
          </div>
          <p className="sutil">El usuario deberá cambiarla en su próximo ingreso. Si estaba bloqueado, se desbloquea.</p>
        </form>
      )}

      {usuarios && (
        <table className="tabla">
          <thead>
            <tr>
              <th>Nombre</th>
              <th>Correo</th>
              <th>Rol</th>
              <th>Perfiles</th>
              <th>Estado</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {usuarios.map((u) => (
              <tr key={u.id}>
                <td>
                  <strong>{u.nombre}</strong>
                  <div className="sutil">{u.cargo}</div>
                </td>
                <td>{u.email}</td>
                <td>{u.rol.nombre}</td>
                <td>
                  {u.rol.permisos.includes("perfiles.todos") ? (
                    <em className="sutil">Todos</em>
                  ) : (
                    u.perfiles.map((p) => p.nombre).join(", ") || "—"
                  )}
                </td>
                <td>
                  <span className={`badge ${u.activo ? "badge-aprobada" : "nivel-alto"}`}>
                    {u.activo ? "Activo" : "Inactivo"}
                  </span>
                  {u.debe_cambiar_password && <div className="sutil">Contraseña temporal</div>}
                </td>
                <td className="acciones-fila">
                  <button className="enlace" onClick={() => editar(u)}>
                    Editar
                  </button>
                  <button
                    className="enlace"
                    onClick={() => {
                      setForm(null);
                      setRestablecer({ id: u.id, nombre: u.nombre, nueva: "" });
                    }}
                  >
                    Restablecer contraseña
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
