import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { mensajeError } from "../api/client";
import { cerrarPapel, descargarPapel, guardarPapel, obtenerAuditoria, obtenerPapel, reabrirPapel } from "../api/folio";
import BloquesEditor, { limpiarBloques } from "../components/papel/BloquesEditor";
import BloquesVista from "../components/papel/BloquesVista";
import HallazgoCard from "../components/HallazgoCard";
import HallazgoForm from "../components/HallazgoForm";
import { numeroHallazgo } from "../utils/papeles";
import { useAuth } from "../context/AuthContext";
import { useApi } from "../hooks/useApi";

const SECCIONES = ["detalle_prueba", "informacion_utilizada", "trabajo_realizado", "conclusiones"];
const CAMPOS = ["macrotema_id", "area_proceso", "elaboradores", "reviso_id", "riesgos", "objetivos", ...SECCIONES];

// Copia editable del papel: las listas de riesgos/objetivos se editan como texto (un elemento por renglón)
const aBorrador = (p) => ({
  macrotema_id: p.macrotema_id,
  area_proceso: p.area_proceso,
  elaboradores: p.elaboradores.map((u) => u.id),
  reviso_id: p.reviso?.id ?? null,
  riesgos: p.riesgos.join("\n"),
  objetivos: p.objetivos.join("\n"),
  ...Object.fromEntries(SECCIONES.map((s) => [s, p[s]])),
});

const aEnvio = (b) => ({
  ...b,
  riesgos: b.riesgos.split("\n").map((x) => x.trim()).filter(Boolean),
  objetivos: b.objetivos.split("\n").map((x) => x.trim()).filter(Boolean),
  ...Object.fromEntries(SECCIONES.map((s) => [s, limpiarBloques(b[s])])),
});

/**
 * Papel de trabajo AP.PT.Ax: documento independiente del informe final.
 * Se alimenta durante la auditoría y se cierra al final (queda de solo lectura).
 */
export default function PapelTrabajoPage() {
  const { id, papelId } = useParams();
  const { puede } = useAuth();
  const { datos: auditoria } = useApi(() => obtenerAuditoria(id), [id]);
  const [papel, setPapel] = useState(null);
  const [borrador, setBorrador] = useState(null);
  const [errorCarga, setErrorCarga] = useState("");
  const [aviso, setAviso] = useState({ tipo: "", texto: "" });
  const [guardando, setGuardando] = useState(false);
  const [reabriendo, setReabriendo] = useState(null); // texto del motivo
  const [nuevoHallazgo, setNuevoHallazgo] = useState(false);

  const cargar = useCallback(async () => {
    try {
      const datos = await obtenerPapel(papelId);
      setPapel(datos);
      setBorrador(aBorrador(datos));
    } catch (err) {
      setErrorCarga(mensajeError(err));
    }
  }, [papelId]);
  useEffect(() => {
    cargar();
  }, [cargar]);

  // Tras registrar o corregir un hallazgo solo se actualizan los hallazgos: no se pierden cambios sin guardar
  const recargarHallazgos = useCallback(async () => {
    try {
      const datos = await obtenerPapel(papelId);
      setPapel((p) => ({ ...p, hallazgos: datos.hallazgos, pendientes_cierre: datos.pendientes_cierre }));
    } catch (err) {
      setAviso({ tipo: "error", texto: mensajeError(err) });
    }
  }, [papelId]);

  const pendiente = useMemo(
    () => papel && borrador && JSON.stringify(aEnvio(borrador)) !== JSON.stringify(aEnvio(aBorrador(papel))),
    [papel, borrador]
  );

  // Aviso del navegador si se intenta salir con cambios sin guardar
  useEffect(() => {
    if (!pendiente) return undefined;
    const avisar = (e) => e.preventDefault();
    window.addEventListener("beforeunload", avisar);
    return () => window.removeEventListener("beforeunload", avisar);
  }, [pendiente]);

  const guardar = useCallback(async () => {
    if (!pendiente || guardando) return;
    setGuardando(true);
    setAviso({ tipo: "", texto: "" });
    try {
      const envio = aEnvio(borrador);
      const datos = await guardarPapel(papel.id, {
        version: papel.version,
        ...Object.fromEntries(CAMPOS.map((c) => [c, envio[c]])),
      });
      setPapel(datos);
      setBorrador(aBorrador(datos));
      setAviso({ tipo: "ok", texto: "Cambios guardados." });
    } catch (err) {
      setAviso({ tipo: "error", texto: mensajeError(err) });
    } finally {
      setGuardando(false);
    }
  }, [borrador, guardando, papel, pendiente]);

  // Ctrl + S guarda
  useEffect(() => {
    const atajo = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") {
        e.preventDefault();
        guardar();
      }
    };
    window.addEventListener("keydown", atajo);
    return () => window.removeEventListener("keydown", atajo);
  }, [guardar]);

  async function accion(promesa, exito) {
    setAviso({ tipo: "", texto: "" });
    try {
      const datos = await promesa;
      if (datos) {
        setPapel(datos);
        setBorrador(aBorrador(datos));
      }
      if (exito) setAviso({ tipo: "ok", texto: exito });
      return true;
    } catch (err) {
      setAviso({ tipo: "error", texto: mensajeError(err) });
      return false;
    }
  }

  if (errorCarga) return <p className="error">{errorCarga}</p>;
  if (!papel || !borrador || !auditoria) return <p>Cargando…</p>;

  const editable = papel.editable;
  const set = (campo) => (valor) => setBorrador((b) => ({ ...b, [campo]: valor }));
  const equipo = auditoria.equipo.map((m) => m.usuario);
  const nombreDe = (uid) => equipo.find((u) => u.id === uid)?.nombre ?? "—";
  const cerrado = papel.estado === "cerrado";

  return (
    <section className="papel">
      <p>
        <Link to={`/auditorias/${id}`}>← {auditoria.codigo} · {auditoria.nombre}</Link>
      </p>
      <div className="encabezado">
        <div>
          <p className="etiqueta sin-margen">Papel de trabajo</p>
          <h1>
            {papel.referencia} · {papel.nombre}
          </h1>
          <p className="sutil sin-margen">
            <span className={`chip-papel ${papel.estado}`}>{cerrado ? "Cerrado" : "Abierto"}</span>{" "}
            {cerrado
              ? `Cerrado por ${papel.cerrado_por?.nombre} el ${new Date(papel.cerrado_en).toLocaleDateString("es-CO")}`
              : "Se puede ir alimentando durante la auditoría y cerrar al final."}
          </p>
        </div>
        <div className="acciones">
          {puede("informe.descargar") && (
            <button className="secundario" onClick={() => accion(descargarPapel(papel, auditoria.codigo))}>
              Descargar papel de trabajo (.docx)
            </button>
          )}
          {!cerrado && puede("papeles.cerrar") && papel.acceso === "editar" && (
            <button
              disabled={pendiente || papel.pendientes_cierre.length > 0}
              title={pendiente ? "Guarde los cambios antes de cerrar" : ""}
              onClick={() =>
                window.confirm(`¿Cerrar ${papel.referencia}? Quedará de solo lectura.`) &&
                accion(cerrarPapel(papel.id), "Papel de trabajo cerrado.")
              }
            >
              Cerrar papel de trabajo
            </button>
          )}
          {cerrado && puede("papeles.reabrir") && papel.acceso === "editar" && reabriendo === null && (
            <button className="secundario" onClick={() => setReabriendo("")}>
              Reabrir
            </button>
          )}
        </div>
      </div>

      {reabriendo !== null && (
        <form
          className="tarjeta fila"
          onSubmit={async (e) => {
            e.preventDefault();
            if (await accion(reabrirPapel(papel.id, reabriendo), "Papel de trabajo reabierto.")) setReabriendo(null);
          }}
        >
          <label className="ancho">
            Motivo para reabrir (queda en la bitácora)
            <input value={reabriendo} onChange={(e) => setReabriendo(e.target.value)} minLength={10} required autoFocus />
          </label>
          <button type="button" className="secundario" onClick={() => setReabriendo(null)}>
            Cancelar
          </button>
          <button>Reabrir</button>
        </form>
      )}

      {!cerrado && papel.pendientes_cierre.length > 0 && puede("papeles.cerrar") && (
        <p className="aviso pequeno">Para cerrarlo falta: {papel.pendientes_cierre.join(", ")}.</p>
      )}
      {!editable && !cerrado && <p className="aviso">Tiene acceso de solo lectura a este papel de trabajo.</p>}
      {aviso.texto && <p className={aviso.tipo === "ok" ? "exito" : "error"}>{aviso.texto}</p>}

      {/* 1. Identificación de la auditoría */}
      <div className="tarjeta seccion">
        <h2 className="sin-margen">1. Identificación de la auditoría</h2>
        {editable ? (
          <div className="rejilla-papel">
            <label>
              Nombre del papel de trabajo (macrotema)
              <select value={borrador.macrotema_id ?? ""} onChange={(e) => set("macrotema_id")(Number(e.target.value))}>
                {borrador.macrotema_id == null && <option value="">Seleccione…</option>}
                {auditoria.macrotemas.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.titulo}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Área/Proceso/Procedimiento
              <input value={borrador.area_proceso} onChange={(e) => set("area_proceso")(e.target.value)} />
            </label>
            <div className="campo-fijo">
              Nombre del auditor que elaboró (puede elegir varios)
              <div className="elaboradores" role="group" aria-label="Auditores que elaboraron">
                {equipo.map((u) => {
                  const activo = borrador.elaboradores.includes(u.id);
                  return (
                    <label key={u.id} className={`opcion-chip ${activo ? "activa" : ""}`}>
                      <input
                        type="checkbox"
                        checked={activo}
                        onChange={() =>
                          set("elaboradores")(activo ? borrador.elaboradores.filter((x) => x !== u.id) : [...borrador.elaboradores, u.id])
                        }
                      />
                      {u.nombre}
                    </label>
                  );
                })}
              </div>
            </div>
            <label>
              Nombre del auditor que revisó
              <select value={borrador.reviso_id ?? ""} onChange={(e) => set("reviso_id")(e.target.value ? Number(e.target.value) : null)}>
                <option value="">Seleccione…</option>
                {equipo.map((u) => (
                  <option key={u.id} value={u.id}>
                    {u.nombre}
                  </option>
                ))}
              </select>
            </label>
            <div className="campo-fijo">
              Fecha de la auditoría (del cronograma)
              <p className="sin-margen">{papel.fecha_auditoria || "Sin fechas en el cronograma"}</p>
            </div>
            <div className="campo-fijo">
              Referencia papel de trabajo (definida al crearlo)
              <p className="sin-margen">{papel.referencia}</p>
            </div>
          </div>
        ) : (
          <dl className="tabla-datos">
            <dt>Nombre del papel de trabajo</dt>
            <dd>{papel.nombre}</dd>
            <dt>Área/Proceso/Procedimiento</dt>
            <dd>{papel.area_proceso || "—"}</dd>
            <dt>Nombre del auditor que elaboró</dt>
            <dd>{papel.elaboradores.map((u) => u.nombre).join(", ") || "—"}</dd>
            <dt>Nombre del auditor que revisó</dt>
            <dd>{nombreDe(papel.reviso?.id)}</dd>
            <dt>Fecha de la auditoría</dt>
            <dd>{papel.fecha_auditoria}</dd>
            <dt>Referencia papel de trabajo</dt>
            <dd>{papel.referencia}</dd>
          </dl>
        )}
      </div>

      {/* 2. Identificación del control */}
      <div className="tarjeta seccion">
        <h2 className="sin-margen">2. Identificación del control</h2>
        {[
          ["riesgos", "Riesgos"],
          ["objetivos", "Objetivo de la prueba sustantiva"],
        ].map(([campo, titulo]) => (
          <div key={campo}>
            <h3 className="subtitulo-seccion">{titulo}</h3>
            {editable ? (
              <textarea
                aria-label={titulo}
                rows={Math.max(3, borrador[campo].split("\n").length + 1)}
                value={borrador[campo]}
                placeholder="Uno por renglón; en el documento se numeran automáticamente"
                onChange={(e) => set(campo)(e.target.value)}
              />
            ) : papel[campo].length ? (
              <ol className="bloque-lista">
                {papel[campo].map((x, i) => (
                  <li key={i}>{x}</li>
                ))}
              </ol>
            ) : (
              <p className="sutil sin-margen">Sin información registrada.</p>
            )}
          </div>
        ))}
      </div>

      {/* 3. Definición de la prueba */}
      <div className="tarjeta seccion">
        <h2 className="sin-margen">3. Definición de la prueba</h2>
        <Seccion titulo="1. Detalle de la prueba" campo="detalle_prueba" {...{ editable, borrador, set, papel }} />
        <h3 className="subtitulo-seccion grande">2. Trabajo realizado</h3>
        <Seccion titulo="A. Información utilizada" campo="informacion_utilizada" {...{ editable, borrador, set, papel }} />
        <Seccion titulo="B. Trabajo realizado" campo="trabajo_realizado" {...{ editable, borrador, set, papel }} />
      </div>

      <div className="tarjeta seccion">
        <div className="encabezado">
          <div>
            <h2 className="sin-margen">Conclusiones</h2>
            <p className="sutil sin-margen pequeno">
              Los hallazgos nacen aquí y se pueden corregir hasta que los auditados aprueben el informe final.
            </p>
          </div>
          {editable && papel.hallazgos_editables && !nuevoHallazgo && (
            <button className="secundario" onClick={() => setNuevoHallazgo(true)}>
              + Registrar hallazgo
            </button>
          )}
        </div>
        {papel.hallazgos.length === 0 && !nuevoHallazgo && <p className="sutil sin-margen">Este papel aún no tiene hallazgos.</p>}
        {papel.hallazgos.map((h, i) => (
          <HallazgoCard
            key={h.id}
            hallazgo={h}
            numero={numeroHallazgo(papel.referencia, i)}
            estadoAuditoria={auditoria.estado}
            soloLectura={papel.acceso !== "editar"}
            editable={papel.hallazgos_editables}
            alCambiar={recargarHallazgos}
          />
        ))}
        {nuevoHallazgo && (
          <HallazgoForm
            alcanceId={papel.id}
            alGuardar={() => {
              setNuevoHallazgo(false);
              recargarHallazgos();
            }}
            alCancelar={() => setNuevoHallazgo(false)}
          />
        )}
        {!papel.hallazgos_editables && papel.hallazgos.length > 0 && (
          <p className="aviso pequeno">Los auditados aprobaron el informe final: los hallazgos ya no se pueden modificar.</p>
        )}
        <Seccion titulo="Otras conclusiones (opcional)" campo="conclusiones" {...{ editable, borrador, set, papel }} />
      </div>

      {editable && (
        <div className={`barra-guardar ${pendiente ? "activa" : ""}`}>
          <span>{pendiente ? "Tiene cambios sin guardar" : "Todo está guardado"}</span>
          <span className="sutil pequeno">Ctrl + S</span>
          <button disabled={!pendiente || guardando} onClick={guardar}>
            {guardando ? "Guardando…" : "Guardar cambios"}
          </button>
        </div>
      )}
    </section>
  );
}

function Seccion({ titulo, campo, editable, borrador, set, papel }) {
  return (
    <div className="seccion-papel">
      {titulo && <h3 className="subtitulo-seccion">{titulo}</h3>}
      {editable ? (
        <BloquesEditor bloques={borrador[campo]} alCambiar={set(campo)} papelId={papel.id} etiqueta={titulo ?? "Conclusiones"} />
      ) : (
        <BloquesVista bloques={papel[campo]} />
      )}
    </div>
  );
}
