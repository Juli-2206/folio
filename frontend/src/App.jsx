import { Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import RutaProtegida from "./components/RutaProtegida";
import AdminLayout from "./pages/admin/AdminLayout";
import PerfilesAdminPage from "./pages/admin/PerfilesAdminPage";
import RolesAdminPage from "./pages/admin/RolesAdminPage";
import UsuariosAdminPage from "./pages/admin/UsuariosAdminPage";
import AuditoriaDetallePage from "./pages/AuditoriaDetallePage";
import AuditoriasPage from "./pages/AuditoriasPage";
import LoginPage from "./pages/LoginPage";
import MiCuentaPage from "./pages/MiCuentaPage";
import NuevaAuditoriaPage from "./pages/NuevaAuditoriaPage";
import NoEncontradaPage from "./pages/NoEncontradaPage";
import PapelTrabajoPage from "./pages/PapelTrabajoPage";

// Rutas y navegación de Folio con React Router.
export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route
        element={
          <RutaProtegida>
            <Layout />
          </RutaProtegida>
        }
      >
        <Route index element={<Navigate to="/auditorias" replace />} />
        <Route path="/auditorias" element={<AuditoriasPage />} />
        <Route
          path="/auditorias/nueva"
          element={
            <RutaProtegida permisos={["auditorias.crear"]}>
              <NuevaAuditoriaPage />
            </RutaProtegida>
          }
        />
        <Route path="/auditorias/:id" element={<AuditoriaDetallePage />} />
        <Route path="/auditorias/:id/papeles/:papelId" element={<PapelTrabajoPage />} />
        <Route path="/mi-cuenta" element={<MiCuentaPage />} />
        <Route
          path="/admin"
          element={
            <RutaProtegida permisos={["usuarios.administrar", "roles.administrar", "perfiles.administrar"]}>
              <AdminLayout />
            </RutaProtegida>
          }
        >
          <Route index element={<Navigate to="usuarios" replace />} />
          <Route path="usuarios" element={<UsuariosAdminPage />} />
          <Route path="roles" element={<RolesAdminPage />} />
          <Route path="perfiles" element={<PerfilesAdminPage />} />
        </Route>
      </Route>
      <Route path="*" element={<NoEncontradaPage />} />
    </Routes>
  );
}
