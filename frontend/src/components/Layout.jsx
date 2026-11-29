import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const ROLES = {
  auditor: "Auditor",
  auditor_senior: "Auditor senior",
  auditor_general: "Auditor general",
  consulta: "Consulta",
  administrador: "Administrador",
  seguridad: "Seguridad",
};

export default function Layout() {
  const { usuario, salir } = useAuth();
  return (
    <div className="app">
      <header className="barra">
        <div className="marca">
          <span className="logo">F</span> Folio
        </div>
        <nav>
          <NavLink to="/auditorias">Auditorías</NavLink>
        </nav>
        <div className="usuario">
          <span>
            {usuario.nombre} · <em>{ROLES[usuario.rol]}</em>
          </span>
          <button className="secundario" onClick={salir}>
            Salir
          </button>
        </div>
      </header>
      <main className="contenido">
        <Outlet />
      </main>
    </div>
  );
}
