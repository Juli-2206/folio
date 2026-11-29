import ImagenPapel from "./ImagenPapel";

const MARCAS = { vinetas: "•", flechas: "➢" };

/** Muestra (solo lectura) los bloques de una sección del papel de trabajo. */
export default function BloquesVista({ bloques }) {
  if (!bloques?.length) return <p className="sutil sin-margen">Sin información registrada.</p>;
  return (
    <div className="bloques-vista">
      {bloques.map((b, i) => (
        <Bloque key={i} bloque={b} />
      ))}
    </div>
  );
}

export function Bloque({ bloque }) {
  switch (bloque.tipo) {
    case "parrafo":
      return <p className="bloque-parrafo">{bloque.texto}</p>;
    case "subtitulo":
      return <p className="bloque-subtitulo">{bloque.texto}</p>;
    case "lista":
      return bloque.estilo === "numeros" ? (
        <ol className="bloque-lista">
          {bloque.items.map((item, j) => (
            <li key={j}>{item}</li>
          ))}
        </ol>
      ) : (
        <ul className="bloque-lista" data-marca={MARCAS[bloque.estilo]}>
          {bloque.items.map((item, j) => (
            <li key={j}>{item}</li>
          ))}
        </ul>
      );
    case "tabla":
      return (
        <div className="bloque-tabla">
          <table>
            <thead>
              <tr>
                {bloque.numerar && <th>#</th>}
                {bloque.encabezados.map((e, j) => (
                  <th key={j}>{e}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {bloque.filas.map((fila, j) => (
                <tr key={j}>
                  {bloque.numerar && <td className="numero">{j + 1}</td>}
                  {fila.map((celda, k) => (
                    <td key={k}>{celda}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      );
    case "imagen":
      return (
        <figure className={`bloque-imagen ${bloque.ancho}`}>
          <ImagenPapel imagenId={bloque.imagen_id} alt={bloque.pie} />
          {bloque.pie && <figcaption>{bloque.pie}</figcaption>}
        </figure>
      );
    default:
      return null;
  }
}
