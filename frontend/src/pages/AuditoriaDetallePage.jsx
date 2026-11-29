import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { mensajeError } from "../api/client";
import { cambiarEstado, crearAlcance, descargarInforme, editarEquipo, obtenerAuditoria } from "../api/folio";
import AlcanceAuditoria from "../components/AlcanceAuditoria";
import AmpliarFaseModal from "../components/AmpliarFaseModal";
import Cronograma from "../components/Cronograma";
import EquipoAuditor from "../components/EquipoAuditor";
import EquipoSelector from "../components/EquipoSelector";
import EstadoBadge from "../components/EstadoBadge";
import HallazgoCard from "../components/HallazgoCard";
import HallazgoForm from "../components/HallazgoForm";
import { useAuth } from "../context/AuthContext";
import { useApi } from "../hooks/useApi";

export default function AuditoriaDetallePage() {
  const { id } = useParams(); // parámetro dinámico de la ruta /auditorias/:id
  const { puede } = useAuth();
  const { datos: auditoria, cargando, error, recargar } = useApi(() => obtenerAuditoria(id), [id]);

  const [alcance, setAlcance] = useState({ referencia: "", nombre: "" });
  const [formHallazgo, setFormHallazgo] = useState(null); // id del alcance con formulario abierto
  const [aviso, setAviso] = useState("");
  const [ampliando, setAmpliando] = useState(false);
  const [equipo, setEquipo] = useState(null); // edición del equipo: lista de { usuario, cargo }
  const [errorEquipo, setErrorEquipo] = useState("");
  const [guardandoEquipo, setGuardandoEquipo] = useState(false);

  if (cargando && !auditoria) return <p>Cargando…</p>;
  if (error) return <p className="error">{error}</p>;

  const lectura = auditoria.acceso !== "editar"; // acceso "solo ver" a esta auditoría
  const editable = auditoria.estado === "borrador" && puede("auditorias.editar") && !lectura;
  const puedeAmpliar = puede("fases.ampliar") && !lectura && auditoria.estado !== "aprobada";
  let contador = 0;

  async function ejecutar(promesa) {
    setAviso("");
    try {
      await promesa;
      await recargar();
    } catch (err) {
      setAviso(mensajeError(err));
    }
  }

  async function agregarAlcance(e) {
    e.preventDefault();
    await ejecutar(crearAlcance(auditoria.id, alcance));
    setAlcance({ referencia: "", nombre: "" });
  }

  return (
    <section>
      <p>
        <Link to="/auditorias">← Auditorías</Link>
      </p>
      <div className="encabezado">
        <div>
          <h1>{auditoria.nombre}</h1>
          <p className="sutil">
            {auditoria.codigo} · {auditoria.perfil.nombre} · Periodo {auditoria.periodo_desde} a {auditoria.periodo_hasta}{" "}
            <EstadoBadge estado={auditoria.estado} />
          </p>
        </div>
        <div className="acciones">
          {puede("informe.descargar") && (
            <button className="secundario" onClick={() => ejecutar(descargarInforme(auditoria))}>
              Descargar informe (.docx)
            </button>
          )}
          {auditoria.estado === "borrador" && puede("auditorias.enviar_revision") && !lectura && <button onClick={() => ejecutar(cambiarEstado(auditoria.id, "enviar-revision"))}>Enviar a revisión</button>}
          {auditoria.estado === "en_revision" && puede("revision.devolver") && !lectura && (
            <button className="secundario" onClick={() => ejecutar(cambiarEstado(auditoria.id, "devolver"))}>
              Devolver para corrección
            </button>
          )}
          {auditoria.estado === "en_revision" && puede("auditorias.aprobar") && !lectura && (
            <button onClick={() => ejecutar(cambiarEstado(auditoria.id, "aprobar"))}>Aprobar</button>
          )}
        </div>
      </div>
      {lectura && <p className="aviso">Tiene acceso de solo lectura a esta auditoría.</p>}
      {aviso && <p className="error">{aviso}</p>}

      <div className="resumen">
        <div>
          <strong>{auditoria.conteo_por_nivel.alto ?? 0}</strong> riesgo alto
        </div>
        <div>
          <strong>{auditoria.conteo_por_nivel.medio ?? 0}</strong> riesgo medio
        </div>
        <div>
          <strong>{auditoria.conteo_por_nivel.bajo ?? 0}</strong> riesgo bajo
        </div>
        <div>
          <strong>{auditoria.comentarios_abiertos}</strong> comentarios abiertos
        </div>
      </div>

      <div className="secciones">
        <Cronograma
          fases={auditoria.fases}
          planesTotal={auditoria.planes_total}
          proximoVencimiento={auditoria.proximo_vencimiento}
          accion={
            puedeAmpliar && (
              <button className="secundario" onClick={() => setAmpliando(true)}>
                Ampliar fase
              </button>
            )
          }
        />
        <EquipoAuditor
          equipo={auditoria.equipo}
          accion={
            puedeAmpliar && (
              <button
                className="secundario"
                onClick={() => {
                  setErrorEquipo("");
                  setEquipo(auditoria.equipo.map((m) => ({ usuario: m.usuario, cargo: m.cargo })));
                }}
              >
                Editar equipo
              </button>
            )
          }
        />
      </div>

      {ampliando && (
        <AmpliarFaseModal
          auditoria={auditoria}
          alCerrar={() => setAmpliando(false)}
          alGuardar={() => {
            setAmpliando(false);
            recargar();
          }}
        />
      )}

      {equipo && (
        <div className="modal-fondo" onClick={() => setEquipo(null)}>
          <div className="modal modal-ancho formulario" role="dialog" aria-label="Editar equipo" onClick={(e) => e.stopPropagation()}>
            <h2 className="sin-margen">Editar equipo auditor</h2>
            <EquipoSelector perfilId={auditoria.perfil.id} miembros={equipo} alCambiar={setEquipo} />
            {errorEquipo && <p className="error sin-margen">{errorEquipo}</p>}
            <div className="acciones derecha">
              <button type="button" className="secundario" onClick={() => setEquipo(null)}>
                Cancelar
              </button>
              <button
                disabled={equipo.length === 0 || guardandoEquipo}
                onClick={async () => {
                  // Si la API rechaza el cambio, el mensaje se muestra aquí y la ventana sigue abierta
                  setErrorEquipo("");
                  setGuardandoEquipo(true);
                  try {
                    await editarEquipo(auditoria.id, equipo.map((m) => ({ usuario_id: m.usuario.id, cargo: m.cargo })));
                    setEquipo(null);
                    await recargar();
                  } catch (err) {
                    setErrorEquipo(mensajeError(err));
                  } finally {
                    setGuardandoEquipo(false);
                  }
                }}
              >
                {guardandoEquipo ? "Guardando…" : "Guardar equipo"}
              </button>
            </div>
          </div>
        </div>
      )}

      <h2>Objetivo</h2>
      <p>{auditoria.objetivo}</p>

      <AlcanceAuditoria auditoria={auditoria} editable={editable} alCambiar={recargar} />

      <h2>Papeles de trabajo (AP.PT.Ax)</h2>
      {auditoria.alcances.map((a) => (
        <div key={a.id} className="tarjeta alcance">
          <div className="encabezado">
            <h3>
              {a.referencia} · {a.nombre}
            </h3>
            {editable && formHallazgo !== a.id && (
              <button className="secundario" onClick={() => setFormHallazgo(a.id)}>
                + Hallazgo
              </button>
            )}
          </div>
          {a.hallazgos.length === 0 && <p className="sutil">Sin hallazgos en este alcance.</p>}
          {a.hallazgos.map((h) => {
            contador += 1;
            return (
              <HallazgoCard
                key={h.id}
                hallazgo={h}
                numero={`2.${contador}`}
                estadoAuditoria={auditoria.estado}
                soloLectura={lectura}
                alCambiar={recargar}
              />
            );
          })}
          {formHallazgo === a.id && (
            <HallazgoForm
              alcanceId={a.id}
              alGuardar={() => {
                setFormHallazgo(null);
                recargar();
              }}
              alCancelar={() => setFormHallazgo(null)}
            />
          )}
        </div>
      ))}

      {editable && (
        <form className="fila tarjeta" onSubmit={agregarAlcance}>
          <label>
            Referencia
            <input
              value={alcance.referencia}
              onChange={(e) => setAlcance({ ...alcance, referencia: e.target.value })}
              placeholder="AP.PT.A3"
              required
            />
          </label>
          <label className="ancho">
            Nombre del alcance
            <input value={alcance.nombre} onChange={(e) => setAlcance({ ...alcance, nombre: e.target.value })} required />
          </label>
          <button>Agregar alcance</button>
        </form>
      )}
    </section>
  );
}
