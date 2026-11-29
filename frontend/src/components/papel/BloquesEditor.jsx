import { useRef, useState } from "react";
import { mensajeError } from "../../api/client";
import { subirImagenPapel } from "../../api/folio";
import ImagenPapel from "./ImagenPapel";

const NUEVOS = {
  parrafo: () => ({ tipo: "parrafo", texto: "" }),
  subtitulo: () => ({ tipo: "subtitulo", texto: "" }),
  lista: () => ({ tipo: "lista", estilo: "vinetas", items: [""] }),
  tabla: () => ({ tipo: "tabla", numerar: true, encabezados: ["Columna 1", "Columna 2"], filas: [["", ""]] }),
};
const NOMBRES = { parrafo: "Párrafo", subtitulo: "Subtítulo", lista: "Lista", tabla: "Tabla", imagen: "Imagen" };

// Quita lo vacío antes de guardar (renglones de lista en blanco, párrafos sin texto)
export function limpiarBloques(bloques) {
  return bloques
    .map((b) => (b.tipo === "lista" ? { ...b, items: b.items.map((i) => i.trim()).filter(Boolean) } : b))
    .filter((b) => !(["parrafo", "subtitulo"].includes(b.tipo) && !b.texto.trim()) && !(b.tipo === "lista" && !b.items.length));
}

// Texto pegado desde Excel: filas separadas por salto de línea y columnas por tabulador
const leerTsv = (texto) =>
  texto
    .replace(/\r/g, "")
    .replace(/\n$/, "")
    .split("\n")
    .map((f) => f.split("\t"));

function imagenDelPortapapeles(evento) {
  const item = [...(evento.clipboardData?.items ?? [])].find((i) => i.type.startsWith("image/"));
  return item ? item.getAsFile() : null;
}

/**
 * Editor por bloques de una sección del papel de trabajo.
 * Permite párrafos, subtítulos, listas (viñetas, flechas ➢ o números), tablas e imágenes.
 * Una imagen se puede cargar con el botón o pegar (Ctrl + V) dentro de un párrafo.
 */
export default function BloquesEditor({ bloques, alCambiar, papelId, etiqueta }) {
  const [subiendo, setSubiendo] = useState(false);
  const [error, setError] = useState("");
  const entrada = useRef(null);

  const cambiar = (i, bloque) => alCambiar(bloques.map((b, j) => (j === i ? bloque : b)));
  const insertar = (bloque, despuesDe = bloques.length - 1) =>
    alCambiar([...bloques.slice(0, despuesDe + 1), bloque, ...bloques.slice(despuesDe + 1)]);
  const quitar = (i) => alCambiar(bloques.filter((_, j) => j !== i));
  const mover = (i, d) => {
    const copia = [...bloques];
    [copia[i], copia[i + d]] = [copia[i + d], copia[i]];
    alCambiar(copia);
  };

  async function subir(archivo, despuesDe) {
    setError("");
    setSubiendo(true);
    try {
      const imagen = await subirImagenPapel(papelId, archivo);
      insertar({ tipo: "imagen", imagen_id: imagen.id, pie: "", ancho: "completa" }, despuesDe);
    } catch (err) {
      setError(mensajeError(err));
    } finally {
      setSubiendo(false);
    }
  }

  return (
    <div className="editor-bloques">
      {bloques.length === 0 && <p className="sutil sin-margen pequeno">Agregue contenido con los botones de abajo.</p>}
      {bloques.map((b, i) => (
        <div key={i} className={`bloque-editor tipo-${b.tipo}`}>
          <div className="bloque-barra">
            <span className="etiqueta">{NOMBRES[b.tipo]}</span>
            <div className="acciones">
              <button type="button" className="mini" aria-label="Subir bloque" disabled={i === 0} onClick={() => mover(i, -1)}>
                ↑
              </button>
              <button type="button" className="mini" aria-label="Bajar bloque" disabled={i === bloques.length - 1} onClick={() => mover(i, 1)}>
                ↓
              </button>
              <button type="button" className="mini peligro" aria-label="Quitar bloque" onClick={() => quitar(i)}>
                ✕
              </button>
            </div>
          </div>
          <EditorBloque
            bloque={b}
            alCambiar={(nuevo) => cambiar(i, nuevo)}
            alPegarImagen={(archivo) => subir(archivo, i)}
            etiqueta={`${etiqueta}: ${NOMBRES[b.tipo]} ${i + 1}`}
          />
        </div>
      ))}
      {error && <p className="error sin-margen">{error}</p>}
      <div className="agregar-bloques">
        <span className="sutil pequeno">Agregar:</span>
        {Object.keys(NUEVOS).map((tipo) => (
          <button key={tipo} type="button" className="chip-boton" onClick={() => insertar(NUEVOS[tipo]())}>
            + {NOMBRES[tipo]}
          </button>
        ))}
        <button type="button" className="chip-boton" disabled={subiendo} onClick={() => entrada.current.click()}>
          {subiendo ? "Cargando imagen…" : "+ Imagen"}
        </button>
        <input
          ref={entrada}
          type="file"
          accept="image/png,image/jpeg,image/webp,image/gif"
          hidden
          aria-label={`${etiqueta}: cargar imagen`}
          onChange={(e) => {
            if (e.target.files[0]) subir(e.target.files[0], bloques.length - 1);
            e.target.value = "";
          }}
        />
      </div>
    </div>
  );
}

function EditorBloque({ bloque, alCambiar, alPegarImagen, etiqueta }) {
  switch (bloque.tipo) {
    case "parrafo":
      return (
        <textarea
          aria-label={etiqueta}
          rows={Math.max(3, Math.ceil(bloque.texto.length / 110) + bloque.texto.split("\n").length - 1)}
          value={bloque.texto}
          placeholder="Escriba el texto. Puede pegar aquí una captura de pantalla (Ctrl + V)."
          onChange={(e) => alCambiar({ ...bloque, texto: e.target.value })}
          onPaste={(e) => {
            const archivo = imagenDelPortapapeles(e);
            if (archivo) {
              e.preventDefault();
              alPegarImagen(archivo);
            }
          }}
        />
      );
    case "subtitulo":
      return (
        <input
          className="entrada-subtitulo"
          aria-label={etiqueta}
          value={bloque.texto}
          placeholder="Ej.: 1.1. Se solicitaron las líneas base de seguridad…"
          onChange={(e) => alCambiar({ ...bloque, texto: e.target.value })}
        />
      );
    case "lista":
      return (
        <div className="editor-lista">
          <select aria-label={`${etiqueta}: estilo`} value={bloque.estilo} onChange={(e) => alCambiar({ ...bloque, estilo: e.target.value })}>
            <option value="vinetas">• Viñetas</option>
            <option value="flechas">➢ Flechas</option>
            <option value="numeros">1. Números</option>
          </select>
          <textarea
            aria-label={etiqueta}
            rows={Math.max(3, bloque.items.length + 1)}
            value={bloque.items.join("\n")}
            placeholder="Un elemento por renglón"
            onChange={(e) => alCambiar({ ...bloque, items: e.target.value.split("\n") })}
          />
        </div>
      );
    case "tabla":
      return <EditorTabla tabla={bloque} alCambiar={alCambiar} etiqueta={etiqueta} />;
    case "imagen":
      return (
        <div className="editor-imagen">
          <figure className={`bloque-imagen ${bloque.ancho}`}>
            <ImagenPapel imagenId={bloque.imagen_id} alt={bloque.pie} />
          </figure>
          <div className="fila">
            <label className="ancho">
              Pie de imagen (opcional)
              <input value={bloque.pie} maxLength={300} onChange={(e) => alCambiar({ ...bloque, pie: e.target.value })} />
            </label>
            <label>
              Tamaño en el documento
              <select value={bloque.ancho} onChange={(e) => alCambiar({ ...bloque, ancho: e.target.value })}>
                <option value="completa">Ancho completo</option>
                <option value="media">Mediana</option>
                <option value="pequena">Pequeña</option>
              </select>
            </label>
          </div>
        </div>
      );
    default:
      return null;
  }
}

function EditorTabla({ tabla, alCambiar, etiqueta }) {
  const columnas = tabla.encabezados.length;
  const setCelda = (f, c, valor) =>
    alCambiar({ ...tabla, filas: tabla.filas.map((fila, i) => (i === f ? fila.map((x, j) => (j === c ? valor : x)) : fila)) });
  const agregarColumna = () =>
    columnas < 15 &&
    alCambiar({ ...tabla, encabezados: [...tabla.encabezados, `Columna ${columnas + 1}`], filas: tabla.filas.map((f) => [...f, ""]) });
  const quitarColumna = (c) =>
    columnas > 1 &&
    alCambiar({
      ...tabla,
      encabezados: tabla.encabezados.filter((_, j) => j !== c),
      filas: tabla.filas.map((f) => f.filter((_, j) => j !== c)),
    });

  // Pegar un rango copiado de Excel a partir de la celda seleccionada
  function pegar(e, f, c) {
    const texto = e.clipboardData.getData("text/plain");
    if (!texto.includes("\t") && !texto.includes("\n")) return;
    e.preventDefault();
    const datos = leerTsv(texto);
    const ancho = Math.min(15, Math.max(columnas, c + Math.max(...datos.map((d) => d.length))));
    const encabezados = [...tabla.encabezados, ...Array.from({ length: ancho - columnas }, (_, k) => `Columna ${columnas + k + 1}`)];
    const filas = tabla.filas.map((fila) => [...fila, ...Array(ancho - columnas).fill("")]);
    datos.forEach((d, i) => {
      if (!filas[f + i]) filas[f + i] = Array(ancho).fill("");
      d.forEach((valor, k) => {
        if (c + k < ancho) filas[f + i][c + k] = valor;
      });
    });
    alCambiar({ ...tabla, encabezados, filas: filas.slice(0, 500) });
  }

  return (
    <div className="editor-tabla">
      <div className="bloque-tabla">
        <table>
          <thead>
            <tr>
              {tabla.numerar && <th className="numero">#</th>}
              {tabla.encabezados.map((e, c) => (
                <th key={c}>
                  <div className="celda-encabezado">
                    <input
                      aria-label={`${etiqueta}: encabezado ${c + 1}`}
                      value={e}
                      onChange={(ev) => alCambiar({ ...tabla, encabezados: tabla.encabezados.map((x, j) => (j === c ? ev.target.value : x)) })}
                    />
                    {columnas > 1 && (
                      <button type="button" className="mini" aria-label={`Quitar columna ${c + 1}`} onClick={() => quitarColumna(c)}>
                        ✕
                      </button>
                    )}
                  </div>
                </th>
              ))}
              <th className="numero" />
            </tr>
          </thead>
          <tbody>
            {tabla.filas.map((fila, f) => (
              <tr key={f}>
                {tabla.numerar && <td className="numero">{f + 1}</td>}
                {fila.map((celda, c) => (
                  <td key={c}>
                    <textarea
                      rows={1}
                      aria-label={`${etiqueta}: fila ${f + 1}, columna ${c + 1}`}
                      value={celda}
                      onChange={(e) => setCelda(f, c, e.target.value)}
                      onPaste={(e) => pegar(e, f, c)}
                    />
                  </td>
                ))}
                <td className="numero">
                  <button
                    type="button"
                    className="mini"
                    aria-label={`Quitar fila ${f + 1}`}
                    onClick={() => alCambiar({ ...tabla, filas: tabla.filas.filter((_, i) => i !== f) })}
                  >
                    ✕
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="acciones">
        <button type="button" className="chip-boton" onClick={() => alCambiar({ ...tabla, filas: [...tabla.filas, Array(columnas).fill("")] })}>
          + Fila
        </button>
        <button type="button" className="chip-boton" onClick={agregarColumna} disabled={columnas >= 15}>
          + Columna
        </button>
        <label className="casilla">
          <input type="checkbox" checked={tabla.numerar} onChange={(e) => alCambiar({ ...tabla, numerar: e.target.checked })} />
          Numerar filas (#)
        </label>
        <span className="sutil pequeno">Puede pegar un rango copiado de Excel en cualquier celda.</span>
      </div>
    </div>
  );
}
