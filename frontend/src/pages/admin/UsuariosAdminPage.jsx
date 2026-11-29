import { useState } from "react";
import { mensajeError } from "../../api/client";
import { admin, perfilesActivos } from "../../api/folio";
import { useAuth } from "../../context/AuthContext";
import { useApi } from "../../hooks/useApi";
import { CARGOS } from "../../utils/cargos";
import FotoEditor from "../../components/FotoEditor";
import FotoUsuario from "../../components/FotoUsuario";

const VACIO = {
  nombre: "",
  cargo: "",
  telefono: "",
  email: "",
  rol_id: "",
  perfiles: {}, // { perfil_id: "editar" | "ver" }
  accesos: {}, // { auditoria_id: { nivel, perfil_id } } excepciones por auditoría
  activo: true,
  password_inicial: "",
};

const NIVELES = { editar: "Editar", ver: "Solo ver", ninguno: "Sin acceso" };

// Auditorías de un perfil, cada una con su nivel de acceso para el usuario
function AuditoriasDelPerfil({ perfil, nivelPerfil, accesos, alCambiar }) {
  const { datos: auditorias, cargando } = useApi(() => admin.perfiles.auditorias(perfil.id), [perfil.id]);
  if (cargando) return <p className="sutil">Cargando auditorías…</p>;
  if (!auditorias?.length) return <p className="sutil">Este perfil todavía no tiene auditorías.</p>;
  return (
    <table className="tabla compacta">
      <tbody>
        {auditorias.map((a) => {
          const nivel = accesos[a.id]?.nivel ?? nivelPerfil;
          return (
            <tr key={a.id}>
              <td>{a.codigo}</td>
              <td>{a.nombre}</td>
              <td className="acciones-fila">
                <select value={nivel} onChange={(e) => alCambiar(a.id, perfil.id, e.target.value)}>
                  {Object.entries(NIVELES).map(([valor, texto]) => (
                    <option key={valor} value={valor}>
                      {texto}
                    </option>
                  ))}
                </select>
                {nivel !== nivelPerfil && <span className="chip">excepción</span>}
              </td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}

export default function UsuariosAdminPage() {
  const { usuario: yo } = useAuth();
  const { datos: usuarios, error, recargar } = useApi(admin.usuarios.listar);
  const { datos: roles } = useApi(admin.roles.listar);
  const { datos: perfiles } = useApi(perfilesActivos);

  const [form, setForm] = useState(null);
  const [restablecer, setRestablecer] = useState(null); // { id, nombre, nueva }
  const [aviso, setAviso] = useState({ tipo: "", texto: "" });

  const cambiar = (e) => setForm({ ...form, [e.target.name]: e.target.value });
  // Quita las excepciones de un perfil (al desasignarlo o al cambiar su nivel por defecto)
  const sinExcepciones = (accesos, perfilId) =>
    Object.fromEntries(Object.entries(accesos).filter(([, a]) => a.perfil_id !== perfilId));

  function alternarPerfil(id) {
    const perfiles = { ...form.perfiles };
    if (perfiles[id]) delete perfiles[id];
    else perfiles[id] = "editar";
    setForm({ ...form, perfiles, accesos: sinExcepciones(form.accesos, id) });
  }

  const nivelPerfil = (id, nivel) =>
    setForm({ ...form, perfiles: { ...form.perfiles, [id]: nivel }, accesos: sinExcepciones(form.accesos, id) });

  const nivelAuditoria = (auditoriaId, perfilId, nivel) =>
    setForm({ ...form, accesos: { ...form.accesos, [auditoriaId]: { nivel, perfil_id: perfilId } } });

  function editar(u) {
    setRestablecer(null);
    setForm({
      id: u.id,
      nombre: u.nombre,
      cargo: u.cargo,
      telefono: u.telefono,
      email: u.email,
      tiene_foto: u.tiene_foto,
      rol_id: u.rol.id,
      perfiles: Object.fromEntries(u.asignaciones.map((a) => [a.perfil_id, a.nivel])),
      accesos: Object.fromEntries(u.accesos.map((a) => [a.auditoria_id, { nivel: a.nivel, perfil_id: a.perfil_id }])),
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
    const { id, password_inicial, perfiles, accesos, tiene_foto, ...resto } = form;
    const datos = {
      ...resto,
      rol_id: Number(resto.rol_id),
      perfiles: Object.entries(perfiles).map(([perfil_id, nivel]) => ({ perfil_id: Number(perfil_id), nivel })),
      accesos: Object.entries(accesos).map(([auditoria_id, a]) => ({ auditoria_id: Number(auditoria_id), nivel: a.nivel })),
    };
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
          {form.id ? (
            <FotoEditor
              usuario={{ id: form.id, nombre: form.nombre, tiene_foto: form.tiene_foto }}
              subir={(archivo) => admin.usuarios.subirFoto(form.id, archivo)}
              quitar={() => admin.usuarios.quitarFoto(form.id)}
              alCambiar={(u) => {
                setForm((f) => ({ ...f, tiene_foto: u.tiene_foto }));
                recargar();
              }}
            />
          ) : (
            <p className="sutil pequeno">La foto (opcional) se puede subir después de crear el usuario.</p>
          )}
          <div className="fila">
            <label className="ancho">
              Nombre completo
              <input name="nombre" value={form.nombre} onChange={cambiar} required />
            </label>
            <label>
              Cargo
              <select name="cargo" value={form.cargo} onChange={cambiar}>
                <option value="">Sin cargo</option>
                {CARGOS.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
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

          <h4>Perfiles y acceso a auditorías</h4>
          {veTodos ? (
            <p className="sutil">Este rol ve todos los perfiles; no necesita perfiles asignados.</p>
          ) : (
            <div className="perfiles-acceso">
              <p className="sutil">
                El nivel del perfil aplica a todas sus auditorías, incluidas las que se creen después. Puede cambiar
                cada auditoría por separado.
              </p>
              {perfiles?.map((p) => {
                const nivel = form.perfiles[p.id];
                return (
                  <div key={p.id} className={`perfil-acceso ${nivel ? "activo" : ""}`}>
                    <div className="fila">
                      <label className="check">
                        <input type="checkbox" checked={Boolean(nivel)} onChange={() => alternarPerfil(p.id)} />
                        <strong>{p.nombre}</strong>
                      </label>
                      {nivel && (
                        <label className="check">
                          Nivel por defecto:
                          <select value={nivel} onChange={(e) => nivelPerfil(p.id, e.target.value)}>
                            <option value="editar">Editar</option>
                            <option value="ver">Solo ver</option>
                          </select>
                        </label>
                      )}
                    </div>
                    {nivel && (
                      <AuditoriasDelPerfil
                        perfil={p}
                        nivelPerfil={nivel}
                        accesos={form.accesos}
                        alCambiar={nivelAuditoria}
                      />
                    )}
                  </div>
                );
              })}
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
                  <div className="persona">
                    <FotoUsuario usuario={u} tamano={36} />
                    <div>
                      <strong>{u.nombre}</strong>
                      <div className="sutil">{u.cargo}</div>
                    </div>
                  </div>
                </td>
                <td>{u.email}</td>
                <td>{u.rol.nombre}</td>
                <td>
                  {u.rol.permisos.includes("perfiles.todos") ? (
                    <em className="sutil">Todos</em>
                  ) : (
                    <>
                      {u.asignaciones.map((a) => `${a.perfil.nombre} (${a.nivel === "editar" ? "editar" : "solo ver"})`).join(", ") ||
                        "—"}
                      {u.accesos.length > 0 && (
                        <div className="sutil">
                          + {u.accesos.length} {u.accesos.length === 1 ? "excepción" : "excepciones"} por auditoría
                        </div>
                      )}
                    </>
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
