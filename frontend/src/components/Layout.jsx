import { NavLink, Outlet } from "react-router-dom";
import { PERMISOS_ADMIN, useAuth } from "../context/AuthContext";

export default function Layout() {
  const { usuario, salir, puede } = useAuth();
  const esAdmin = PERMISOS_ADMIN.some(puede);

  return (
    <div className="app">
      <header className="barra">
        <div className="marca">
          <span className="logo">F</span> Folio
        </div>
        {!usuario.debe_cambiar_password && (
          <nav>
            <NavLink to="/auditorias">Auditorías</NavLink>
            {esAdmin && <NavLink to="/admin">Administración</NavLink>}
          </nav>
        )}
        <div className="usuario">
          <NavLink to="/mi-cuenta" className="cuenta">
            {usuario.nombre} · <em>{usuario.rol.nombre}</em>
          </NavLink>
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
