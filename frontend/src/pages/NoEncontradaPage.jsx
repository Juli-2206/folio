import { Link } from "react-router-dom";

export default function NoEncontradaPage() {
  return (
    <div className="centro">
      <h1>404</h1>
      <p>La página que busca no existe.</p>
      <Link to="/auditorias">Volver a las auditorías</Link>
    </div>
  );
}
