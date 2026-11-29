// Cargos del equipo auditor (los mismos del back-end, en backend/app/permisos.py)
export const CARGOS = ["Auditor Junior", "Auditor Senior", "Auditor General", "Jefe de Auditoría"];
const CON_PERFIL = new Set(["Auditor Junior", "Auditor Senior"]);

// "Auditor Senior" + "TI & SI" -> "Auditor Senior de TI & SI"
export const cargoTexto = (cargo, perfil) => (CON_PERFIL.has(cargo) && perfil ? `${cargo} de ${perfil}` : cargo);

// Cargo sugerido para un usuario: su cargo registrado o, si no tiene, el nombre de su rol
export function cargoSugerido(usuario) {
  if (CARGOS.includes(usuario.cargo)) return usuario.cargo;
  if (CARGOS.includes(usuario.rol?.nombre)) return usuario.rol.nombre;
  return "Auditor Junior";
}
