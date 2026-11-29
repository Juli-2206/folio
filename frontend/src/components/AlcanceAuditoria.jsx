import { useState } from "react";
import { mensajeError } from "../api/client";
import { crearMacrotema, editarMacrotema, eliminarMacrotema, moverMacrotema } from "../api/folio";

const VACIO = { titulo: "", items: [""] };

/**
 * Alcance de la auditoría: macrotemas (títulos) con sus alcances en viñetas.
 * Al final siempre aparece el macrotema de aspectos generales, con el nombre de la auditoría.
 */
export default function AlcanceAuditoria({ auditoria, editable, alCambiar }) {
  const [form, setForm] = useState(null); // null | { id?, titulo, items[] }
  const [error, setError] = useState("");
  const [guardando, setGuardando] = useState(false);

  async function ejecutar(promesa, cerrar = false) {
    setError("");
    try {
      await promesa;
      if (cerrar) setForm(null);
      await alCambiar();
    } catch (err) {
      setError(mensajeError(err));
    }
  }

  async function guardar(e) {
    e.preventDefault();
    const datos = { titulo: form.titulo.trim(), items: form.items.map((i) => i.trim()).filter(Boolean) };
    setGuardando(true);
    await ejecutar(form.id ? editarMacrotema(form.id, datos) : crearMacrotema(auditoria.id, datos), true);
    setGuardando(false);
  }

  const cambiarItem = (i, valor) => setForm({ ...form, items: form.items.map((x, j) => (j === i ? valor : x)) });
  const quitarItem = (i) => setForm({ ...form, items: form.items.filter((_, j) => j !== i) });
  const fijo = auditoria.aspectos_generales;

  return (
    <section className="tarjeta seccion">
      <div className="encabezado">
        <div>
          <h2 className="sin-margen">Alcance de la auditoría</h2>
          <p className="sutil sin-margen pequeno">Macrotemas y los alcances que cubre cada uno.</p>
        </div>
        {editable && !form && (
          <button className="secundario" onClick={() => setForm({ ...VACIO })}>
            + Agregar macrotema
          </button>
        )}
      </div>
      {error && <p className="error sin-margen">{error}</p>}

      {form && (
        <form className="formulario macrotema-form" onSubmit={guardar}>
          <label>
            Título o macrotema
            <input value={form.titulo} onChange={(e) => setForm({ ...form, titulo: e.target.value })} required autoFocus />
          </label>
          <p className="etiqueta sin-margen">Alcances (una viñeta por línea)</p>
          {form.items.map((item, i) => (
            <div key={i} className="fila vineta">
              <span aria-hidden="true">•</span>
              <input
                aria-label={`Alcance ${i + 1}`}
                value={item}
                onChange={(e) => cambiarItem(i, e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter") {
                    e.preventDefault();
                    setForm({ ...form, items: [...form.items.slice(0, i + 1), "", ...form.items.slice(i + 1)] });
                  }
                }}
                placeholder="Ej.: Verificación de la ejecución de las copias de respaldo"
              />
              {form.items.length > 1 && (
                <button type="button" className="icono-boton" aria-label={`Quitar alcance ${i + 1}`} onClick={() => quitarItem(i)}>
                  ✕
                </button>
              )}
            </div>
          ))}
          <div className="acciones">
            <button type="button" className="secundario" onClick={() => setForm({ ...form, items: [...form.items, ""] })}>
              + Agregar viñeta
            </button>
          </div>
          <div className="acciones derecha">
            <button type="button" className="secundario" onClick={() => setForm(null)}>
              Cancelar
            </button>
            <button disabled={guardando || !form.titulo.trim() || !form.items.some((i) => i.trim())}>
              {guardando ? "Guardando…" : "Guardar macrotema"}
            </button>
          </div>
        </form>
      )}

      <div className="macrotemas">
        {auditoria.macrotemas.length === 0 && !form && (
          <p className="sutil sin-margen">Aún no hay macrotemas. {editable && "Use «Agregar macrotema» para registrarlos."}</p>
        )}
        {auditoria.macrotemas.map((m, i) => (
          <div key={m.id} className="macrotema">
            <div className="macrotema-titulo">
              <h3>
                <span aria-hidden="true">➢</span> {m.titulo}
              </h3>
              {editable && (
                <div className="acciones">
                  <button className="icono-boton" aria-label="Subir" disabled={i === 0} onClick={() => ejecutar(moverMacrotema(m.id, "subir"))}>
                    ↑
                  </button>
                  <button
                    className="icono-boton"
                    aria-label="Bajar"
                    disabled={i === auditoria.macrotemas.length - 1}
                    onClick={() => ejecutar(moverMacrotema(m.id, "bajar"))}
                  >
                    ↓
                  </button>
                  <button className="enlace" onClick={() => setForm({ id: m.id, titulo: m.titulo, items: [...m.items] })}>
                    Editar
                  </button>
                  <button
                    className="enlace peligro"
                    onClick={() => window.confirm(`¿Eliminar el macrotema "${m.titulo}"?`) && ejecutar(eliminarMacrotema(m.id))}
                  >
                    Eliminar
                  </button>
                </div>
              )}
            </div>
            <ul>
              {m.items.map((item, j) => (
                <li key={j}>{item}</li>
              ))}
            </ul>
          </div>
        ))}

        {fijo && (
          <div className="macrotema fijo">
            <div className="macrotema-titulo">
              <h3>
                <span aria-hidden="true">➢</span> {fijo.titulo}
              </h3>
              <span className="chip">Se incluye siempre</span>
            </div>
            <ul>
              {fijo.items.map((item, j) => {
                const partes = item.split(auditoria.nombre);
                return (
                  <li key={j}>
                    {partes.length > 1 ? (
                      <>
                        {partes[0]}
                        <em title="Nombre de la auditoría, se toma automáticamente">{auditoria.nombre}</em>
                        {partes[1]}
                      </>
                    ) : (
                      item
                    )}
                  </li>
                );
              })}
            </ul>
          </div>
        )}
      </div>
    </section>
  );
}
