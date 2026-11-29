import { Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import RutaProtegida from "./components/RutaProtegida";
import AuditoriaDetallePage from "./pages/AuditoriaDetallePage";
import AuditoriasPage from "./pages/AuditoriasPage";
import LoginPage from "./pages/LoginPage";
import NoEncontradaPage from "./pages/NoEncontradaPage";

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
        <Route path="/auditorias/:id" element={<AuditoriaDetallePage />} />
      </Route>
      <Route path="*" element={<NoEncontradaPage />} />
    </Routes>
  );
}
