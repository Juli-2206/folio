import { Navigate, useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

/**
 * Protege rutas: exige sesión, obliga a cambiar la contraseña temporal
 * y, si se indica, exige al menos uno de los permisos recibidos.
 */
export default function RutaProtegida({ children, permisos }) {
  const { usuario, cargando, puede } = useAuth();
  const ubicacion = useLocation();

  if (cargando) return <p className="centro">Cargando sesión…</p>;
  if (!usuario) return <Navigate to="/login" replace state={{ desde: ubicacion.pathname }} />;
  if (usuario.debe_cambiar_password && ubicacion.pathname !== "/mi-cuenta") return <Navigate to="/mi-cuenta" replace />;
  if (permisos && !permisos.some(puede)) return <Navigate to="/auditorias" replace />;
  return children;
}
