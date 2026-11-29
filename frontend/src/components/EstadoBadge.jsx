const TEXTOS = { borrador: "Borrador", en_revision: "En revisión", aprobada: "Aprobada" };

export default function EstadoBadge({ estado }) {
  return <span className={`badge badge-${estado}`}>{TEXTOS[estado] ?? estado}</span>;
}

export function NivelBadge({ nivel }) {
  return <span className={`badge nivel-${nivel}`}>Riesgo {nivel}</span>;
}
