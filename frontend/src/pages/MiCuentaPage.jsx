import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { mensajeError } from "../api/client";
import { cambiarPassword, quitarMiFoto, subirMiFoto } from "../api/folio";
import FotoEditor from "../components/FotoEditor";
import { useAuth } from "../context/AuthContext";

const REGLAS = [
  [(c) => c.length >= 10, "Al menos 10 caracteres"],
  [(c) => /[A-Z]/.test(c), "Una mayúscula"],
  [(c) => /[a-z]/.test(c), "Una minúscula"],
  [(c) => /\d/.test(c), "Un número"],
  [(c) => /[^A-Za-z0-9]/.test(c), "Un símbolo"],
];

export default function MiCuentaPage() {
  const { usuario, refrescar } = useAuth();
  const navegar = useNavigate();
  const [form, setForm] = useState({ actual: "", nueva: "", confirmar: "" });
  const [mensaje, setMensaje] = useState({ tipo: "", texto: "" });

  const cumple = REGLAS.every(([regla]) => regla(form.nueva));
  const coinciden = form.nueva && form.nueva === form.confirmar;
  const cambiar = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  async function guardar(e) {
    e.preventDefault();
    setMensaje({ tipo: "", texto: "" });
    try {
      const obligatorio = usuario.debe_cambiar_password;
      await cambiarPassword(form.actual, form.nueva);
      setForm({ actual: "", nueva: "", confirmar: "" });
      await refrescar();
      if (obligatorio) navegar("/auditorias", { replace: true });
      else setMensaje({ tipo: "ok", texto: "Contraseña actualizada." });
    } catch (err) {
      setMensaje({ tipo: "error", texto: mensajeError(err) });
    }
  }

  return (
    <section>
      <h1>Mi cuenta</h1>
      {usuario.debe_cambiar_password && (
        <p className="aviso">Por seguridad, debe cambiar la contraseña temporal antes de continuar.</p>
      )}
      <div className="columnas">
        <div className="tarjeta">
          <h3>Mis datos</h3>
          <FotoEditor usuario={usuario} subir={subirMiFoto} quitar={quitarMiFoto} alCambiar={refrescar} />
          <dl className="datos">
            <dt>Nombre</dt>
            <dd>{usuario.nombre}</dd>
            <dt>Cargo</dt>
            <dd>{usuario.cargo || "—"}</dd>
            <dt>Correo</dt>
            <dd>{usuario.email}</dd>
            <dt>Rol</dt>
            <dd>{usuario.rol.nombre}</dd>
            <dt>Perfiles</dt>
            <dd>
              {usuario.rol.permisos.includes("perfiles.todos")
                ? "Todos los perfiles"
                : usuario.asignaciones
                    .map((a) => `${a.perfil.nombre} (${a.nivel === "editar" ? "editar" : "solo ver"})`)
                    .join(", ") || "Ninguno asignado"}
            </dd>
          </dl>
        </div>

        <form className="tarjeta formulario" onSubmit={guardar}>
          <h3>Cambiar contraseña</h3>
          <label>
            Contraseña actual
            <input type="password" name="actual" value={form.actual} onChange={cambiar} required autoComplete="current-password" />
          </label>
          <label>
            Nueva contraseña
            <input type="password" name="nueva" value={form.nueva} onChange={cambiar} required autoComplete="new-password" />
          </label>
          <ul className="reglas">
            {REGLAS.map(([regla, texto]) => (
              <li key={texto} className={regla(form.nueva) ? "ok" : ""}>
                {texto}
              </li>
            ))}
          </ul>
          <label>
            Confirmar nueva contraseña
            <input type="password" name="confirmar" value={form.confirmar} onChange={cambiar} required autoComplete="new-password" />
          </label>
          {form.confirmar && !coinciden && <p className="error">Las contraseñas no coinciden.</p>}
          {mensaje.texto && <p className={mensaje.tipo === "ok" ? "exito" : "error"}>{mensaje.texto}</p>}
          <button disabled={!cumple || !coinciden}>Cambiar contraseña</button>
        </form>
      </div>
    </section>
  );
}
