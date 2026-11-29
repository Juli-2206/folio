import { diasHabiles, fechaCorta, rango } from "../utils/fechas";

const ESTILO = {
  planeacion: { color: "#2563EB", fondo: "#E3ECFE", tinta: "#1D4ED8" },
  ejecucion: { color: "#EA580C", fondo: "#FDE6D8", tinta: "#C2410C" },
  reporte: { color: "#16A34A", fondo: "#DDF3E3", tinta: "#15803D" },
  seguimiento: { color: "#F2C94C", fondo: "#FBF0CC", tinta: "#8A6A00" },
};

const ESTADOS = {
  completada: { texto: "✓ Completada", clase: "estado-ok" },
  en_curso: { texto: "En curso", clase: "estado-curso" },
  pendiente: { texto: "Pendiente", clase: "estado-pendiente" },
};

function Icono({ tipo }) {
  const comun = { width: 22, height: 22, viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: 2,
    strokeLinecap: "round", strokeLinejoin: "round", "aria-hidden": true };
  if (tipo === "planeacion")
    return (<svg {...comun}><rect x="5" y="4" width="14" height="17" rx="2" /><path d="M9 4V3h6v1M9 10h6M9 14h6M9 18h3" /></svg>);
  if (tipo === "ejecucion")
    return (<svg {...comun}><circle cx="10.5" cy="10.5" r="6.5" /><path d="M15.5 15.5 21 21M7 10.5h1.5l1-2 2 4 1-2H14" /></svg>);
  if (tipo === "reporte")
    return (<svg {...comun}><rect x="3" y="4" width="18" height="12" rx="2" /><path d="M12 16v4M8 20h8M8 12V9M12 12V7M16 12v-2" /></svg>);
  return (<svg {...comun}><rect x="4" y="3" width="16" height="18" rx="2" /><path d="m8 8 1.5 1.5L12 7M8 14l1.5 1.5L12 13M14 8h3M14 14h3" /></svg>);
}

/** Cronograma de la auditoría (opción A): barra proporcional y una tarjeta por fase. */
export default function Cronograma({ fases, planesTotal, proximoVencimiento, accion }) {
  const conFechas = fases.filter((f) => f.inicio && f.fin);
  const inicio = conFechas[0]?.inicio;
  const fin = conFechas.at(-1)?.fin;
  const total = conFechas.reduce((s, f) => s + (f.dias_habiles ?? 0), 0);

  return (
    <section className="tarjeta seccion">
      <div className="encabezado">
        <div>
          <h2 className="sin-margen">Cronograma de trabajo</h2>
          {inicio && (
            <p className="sutil sin-margen">
              {fechaCorta(inicio)} – {fechaCorta(fin)} · {diasHabiles(inicio, fin)} días hábiles
            </p>
          )}
        </div>
        {accion}
      </div>

      <div className="barra-fases" aria-hidden="true">
        {fases.map((f) => (
          <div
            key={f.tipo}
            className={f.tipo === "seguimiento" ? "segmento abierto" : "segmento"}
            style={{ flex: f.dias_habiles || Math.max(3, Math.round(total * 0.15)), background: f.tipo === "seguimiento" ? undefined : ESTILO[f.tipo].color }}
          />
        ))}
      </div>

      <div className="fases">
        {fases.map((f) => {
          const e = ESTILO[f.tipo];
          const ampliada = f.ampliaciones.length > 0;
          const diasAmpliados = f.ampliaciones.reduce((s, a) => s + a.dias_habiles, 0);
          const ultima = f.ampliaciones.at(-1);
          return (
            <article key={f.tipo} className={`fase ${ampliada ? "ampliada" : ""} ${f.tipo === "seguimiento" ? "abierta" : ""}`}>
              <div className="fase-cabecera">
                <span className="fase-icono" style={{ background: e.fondo, color: e.tinta }}>
                  <Icono tipo={f.tipo} />
                </span>
                <span className="fase-numero" style={{ color: e.tinta }}>
                  {String(f.orden).padStart(2, "0")}
                </span>
              </div>
              <h3>{f.nombre}</h3>
              {f.inicio ? (
                <>
                  <p className="fase-fechas">{rango(f.inicio, f.fin)}</p>
                  <p className="sutil pequeno">{f.dias_habiles} días hábiles</p>
                  {ampliada && (
                    <p className="sutil pequeno">
                      <s>Fin original: {fechaCorta(f.fin_original)}</s>
                    </p>
                  )}
                </>
              ) : (
                <>
                  <p className="fase-fechas">Según planes de acción</p>
                  <p className="sutil pequeno">
                    {planesTotal} {planesTotal === 1 ? "plan" : "planes"}
                    {proximoVencimiento && ` · próximo vence ${fechaCorta(proximoVencimiento)}`}
                  </p>
                </>
              )}
              {ampliada ? (
                <span className="chip-estado estado-ampliada" title={ultima.motivo}>
                  Ampliada +{diasAmpliados} {diasAmpliados === 1 ? "día" : "días"} · {ultima.usuario.nombre}
                </span>
              ) : (
                <span className={`chip-estado ${ESTADOS[f.estado].clase}`}>{ESTADOS[f.estado].texto}</span>
              )}
            </article>
          );
        })}
      </div>
    </section>
  );
}
