import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { mensajeError } from "../api/client";
import { cambiarEstado, descargarInforme, editarEquipo, obtenerAuditoria, registrarAprobacionAuditados } from "../api/folio";
import { numeroHallazgo } from "../utils/papeles";
import AlcanceAuditoria from "../components/AlcanceAuditoria";
import AmpliarFaseModal from "../components/AmpliarFaseModal";
import Cronograma from "../components/Cronograma";
import EquipoAuditor from "../components/EquipoAuditor";
import EquipoSelector from "../components/EquipoSelector";
import EstadoBadge from "../components/EstadoBadge";
import HallazgoCard from "../components/HallazgoCard";
import PapelesTrabajo from "../components/PapelesTrabajo";
import { useAuth } from "../context/AuthContext";
import { useApi } from "../hooks/useApi";

export default function AuditoriaDetallePage() {
  const { id } = useParams(); // parámetro dinámico de la ruta /auditorias/:id
  const { puede } = useAuth();
  const { datos: auditoria, cargando, error, recargar } = useApi(() => obtenerAuditoria(id), [id]);

  const [fechaAprobacion, setFechaAprobacion] = useState("");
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

  async function ejecutar(promesa) {
    setAviso("");
    try {
      await promesa;
      await recargar();
    } catch (err) {
      setAviso(mensajeError(err));
    }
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
              Generar informe final (.docx)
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

      <PapelesTrabajo
        auditoria={auditoria}
        puedeCrear={puede("auditorias.editar") && !lectura && auditoria.estado !== "aprobada"}
      />

      <h2>Hallazgos y planes de acción</h2>
      <p className="sutil pequeno">
        Se registran en las conclusiones de cada papel de trabajo y se pueden corregir hasta que los auditados aprueben el
        informe final.
      </p>
      {auditoria.alcances.map((a) => (
        <div key={a.id} className="tarjeta alcance">
          <div className="encabezado">
            <h3>
              {a.referencia} · {a.nombre}
            </h3>
            <Link to={`/auditorias/${auditoria.id}/papeles/${a.id}`}>Ir al papel de trabajo →</Link>
          </div>
          {a.hallazgos.length === 0 && <p className="sutil">Sin hallazgos en este papel de trabajo.</p>}
          {a.hallazgos.map((h, i) => (
            <HallazgoCard
              key={h.id}
              hallazgo={h}
              numero={numeroHallazgo(a.referencia, i)}
              estadoAuditoria={auditoria.estado}
              soloLectura={lectura}
              editable={auditoria.hallazgos_editables && puede("auditorias.editar") && !lectura}
              alCambiar={recargar}
            />
          ))}
        </div>
      ))}

      <div className="tarjeta seccion">
        <h2 className="sin-margen">Aprobación de los auditados</h2>
        {auditoria.aprobacion_auditados ? (
          <p className="sin-margen">
            Los auditados aprobaron la versión final del informe el <strong>{auditoria.aprobacion_auditados}</strong> (por
            correo). Desde entonces los hallazgos y sus planes de acción no se pueden modificar.
          </p>
        ) : auditoria.estado !== "aprobada" ? (
          <p className="sutil sin-margen">
            Cuando el Auditor General apruebe la versión final y los auditados la aprueben por correo, aquí se registra la fecha.
          </p>
        ) : puede("informe.aprobacion_auditados") && !lectura ? (
          <form
            className="fila"
            onSubmit={async (e) => {
              e.preventDefault();
              if (window.confirm("Al registrar la aprobación, los hallazgos quedan bloqueados. ¿Continuar?")) {
                await ejecutar(registrarAprobacionAuditados(auditoria.id, fechaAprobacion));
              }
            }}
          >
            <label>
              Fecha del correo de aprobación
              <input
                type="date"
                value={fechaAprobacion}
                max={new Date().toISOString().slice(0, 10)}
                onChange={(e) => setFechaAprobacion(e.target.value)}
                required
              />
            </label>
            <button>Registrar aprobación</button>
          </form>
        ) : (
          <p className="sutil sin-margen">Pendiente de registrar la fecha en que los auditados aprobaron el informe final.</p>
        )}
      </div>

    </section>
  );
}
