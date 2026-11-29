// Utilidades de fechas en español (las fechas llegan de la API como "AAAA-MM-DD").

const MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];

const aFecha = (iso) => new Date(`${iso}T00:00:00`);

export function fechaCorta(iso) {
  if (!iso) return "";
  const d = aFecha(iso);
  return `${d.getDate()} ${MESES[d.getMonth()]} ${d.getFullYear()}`;
}

// "6 – 17 jul 2026" o "21 jul – 11 ago 2026"
export function rango(inicio, fin) {
  if (!inicio || !fin) return "";
  const a = aFecha(inicio);
  const b = aFecha(fin);
  if (a.getFullYear() !== b.getFullYear()) return `${fechaCorta(inicio)} – ${fechaCorta(fin)}`;
  if (a.getMonth() === b.getMonth()) return `${a.getDate()} – ${b.getDate()} ${MESES[b.getMonth()]} ${b.getFullYear()}`;
  return `${a.getDate()} ${MESES[a.getMonth()]} – ${b.getDate()} ${MESES[b.getMonth()]} ${b.getFullYear()}`;
}

// Días hábiles (lunes a viernes) entre dos fechas, ambas incluidas. Igual que el back-end.
export function diasHabiles(inicio, fin) {
  if (!inicio || !fin || fin < inicio) return 0;
  let total = 0;
  for (let d = aFecha(inicio); d <= aFecha(fin); d.setDate(d.getDate() + 1)) {
    const dia = d.getDay();
    if (dia !== 0 && dia !== 6) total += 1;
  }
  return total;
}
