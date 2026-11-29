import FotoUsuario from "./FotoUsuario";

/** Equipo auditor (opción A): tarjetas con foto, nombre, cargo y función en la auditoría. */
export default function EquipoAuditor({ equipo, accion }) {
  return (
    <section className="tarjeta seccion">
      <div className="encabezado">
        <h2 className="sin-margen">Equipo auditor</h2>
        {accion}
      </div>
      {equipo.length === 0 ? (
        <p className="sutil">Aún no se ha definido el equipo.</p>
      ) : (
        <div className="equipo">
          {equipo.map((m) => (
            <article key={m.usuario.id} className="miembro">
              <div className="miembro-banda" />
              <div className="miembro-cuerpo">
                <FotoUsuario usuario={m.usuario} tamano={88} className="miembro-foto" />
                <h3>{m.usuario.nombre}</h3>
                <span className={`chip-funcion ${m.cargo === "Auditor Senior" ? "lider" : ""}`}>{m.cargo_texto}</span>
              </div>
            </article>
          ))}
        </div>
      )}
      <p className="sutil pequeno">
        La foto y el nombre se toman del perfil de cada usuario; el cargo es el asignado en esta auditoría. Sin foto, se muestran sus iniciales.
      </p>
    </section>
  );
}
