import { Navigate, useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

// Si no hay sesión, redirige al login y recuerda a dónde quería ir el usuario.
export default function RutaProtegida({ children }) {
  const { usuario, cargando } = useAuth();
  const ubicacion = useLocation();

  if (cargando) return <p className="centro">Cargando sesión…</p>;
  if (!usuario) return <Navigate to="/login" replace state={{ desde: ubicacion.pathname }} />;
  return children;
}
