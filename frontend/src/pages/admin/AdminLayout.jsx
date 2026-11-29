import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";

export default function AdminLayout() {
  const { puede } = useAuth();
  return (
    <section>
      <h1>Administración</h1>
      <nav className="pestanas">
        {puede("usuarios.administrar") && <NavLink to="usuarios">Usuarios</NavLink>}
        {puede("roles.administrar") && <NavLink to="roles">Roles y permisos</NavLink>}
        {puede("perfiles.administrar") && <NavLink to="perfiles">Perfiles</NavLink>}
      </nav>
      <Outlet />
    </section>
  );
}
