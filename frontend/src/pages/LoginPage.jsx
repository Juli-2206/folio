import { useState } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { mensajeError } from "../api/client";
import { useAuth } from "../context/AuthContext";

export default function LoginPage() {
  const { usuario, iniciarSesion } = useAuth();
  const navegar = useNavigate();
  const ubicacion = useLocation();

  // useState: valores del formulario y estado de envío
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [enviando, setEnviando] = useState(false);

  if (usuario) return <Navigate to="/auditorias" replace />;

  async function enviar(e) {
    e.preventDefault();
    setError("");
    setEnviando(true);
    try {
      await iniciarSesion(email, password);
      navegar(ubicacion.state?.desde || "/auditorias", { replace: true });
    } catch (err) {
      setError(mensajeError(err));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <div className="login">
      <form className="tarjeta" onSubmit={enviar}>
        <div className="marca grande">
          <span className="logo">F</span> Folio
        </div>
        <p className="sutil">Documentación de auditoría interna: registre una vez, genere todo.</p>
        <label>
          Correo
          <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="username" />
        </label>
        <label>
          Contraseña
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
            autoComplete="current-password"
          />
        </label>
        {error && <p className="error">{error}</p>}
        <button disabled={enviando}>{enviando ? "Ingresando…" : "Ingresar"}</button>
      </form>
    </div>
  );
}
