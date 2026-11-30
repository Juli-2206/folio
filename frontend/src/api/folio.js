import api from "./client";

// Cada función corresponde a un recurso REST documentado en Swagger (/docs).

// ---------- Sesión ----------
export async function login(email, password) {
  // El endpoint sigue el estándar OAuth2: formulario x-www-form-urlencoded.
  const datos = new URLSearchParams({ username: email, password });
  const { data } = await api.post("/api/auth/login", datos);
  return data.access_token;
}
export const obtenerUsuario = () => api.get("/api/auth/me").then((r) => r.data);
export const cerrarSesion = () => api.post("/api/auth/logout");
export const cambiarPassword = (actual, nueva) => api.post("/api/auth/cambiar-password", { actual, nueva });

// ---------- Auditorías ----------
export const listarAuditorias = (perfilId) =>
  api.get("/api/auditorias", { params: perfilId ? { perfil_id: perfilId } : {} }).then((r) => r.data);
export const obtenerAuditoria = (id) => api.get(`/api/auditorias/${id}`).then((r) => r.data);
export const crearAuditoria = (datos) => api.post("/api/auditorias", datos).then((r) => r.data);

// ---------- Papeles de trabajo (AP.PT.Ax) ----------
export const crearPapel = (auditoriaId, datos) =>
  api.post(`/api/auditorias/${auditoriaId}/papeles`, datos).then((r) => r.data);
export const obtenerPapel = (id) => api.get(`/api/papeles/${id}`).then((r) => r.data);
export const guardarPapel = (id, datos) => api.put(`/api/papeles/${id}`, datos).then((r) => r.data);
export const eliminarPapel = (id) => api.delete(`/api/papeles/${id}`);
export const cerrarPapel = (id) => api.post(`/api/papeles/${id}/cerrar`).then((r) => r.data);
export const reabrirPapel = (id, motivo) => api.post(`/api/papeles/${id}/reabrir`, { motivo }).then((r) => r.data);
export function subirImagenPapel(papelId, archivo) {
  const datos = new FormData();
  datos.append("archivo", archivo);
  return api.post(`/api/papeles/${papelId}/imagenes`, datos).then((r) => r.data);
}
export const obtenerImagenPapel = (imagenId) =>
  api.get(`/api/papeles/imagenes/${imagenId}`, { responseType: "blob" }).then((r) => r.data);

export const crearHallazgo = (alcanceId, datos) =>
  api.post(`/api/auditorias/alcances/${alcanceId}/hallazgos`, datos).then((r) => r.data);
export const actualizarHallazgo = (id, datos) =>
  api.put(`/api/auditorias/hallazgos/${id}`, datos).then((r) => r.data);
export const eliminarHallazgo = (id) => api.delete(`/api/auditorias/hallazgos/${id}`);
export const registrarAprobacionAuditados = (auditoriaId, fecha) =>
  api.post(`/api/auditorias/${auditoriaId}/aprobacion-auditados`, { fecha }).then((r) => r.data);

export const comentar = (hallazgoId, datos) =>
  api.post(`/api/auditorias/hallazgos/${hallazgoId}/comentarios`, datos).then((r) => r.data);
export const resolverComentario = (id) =>
  api.patch(`/api/auditorias/comentarios/${id}/resolver`).then((r) => r.data);

// ---------- Cronograma y equipo ----------
export const candidatosEquipo = (perfilId) =>
  api.get("/api/auditorias/equipo/candidatos", { params: { perfil_id: perfilId } }).then((r) => r.data);
export const editarEquipo = (auditoriaId, miembros) =>
  api.put(`/api/auditorias/${auditoriaId}/equipo`, { miembros }).then((r) => r.data);
export const ampliarFase = (auditoriaId, tipo, datos) =>
  api.post(`/api/auditorias/${auditoriaId}/fases/${tipo}/ampliar`, datos).then((r) => r.data);

// ---------- Alcance de la auditoría (macrotemas) ----------
export const crearMacrotema = (auditoriaId, datos) =>
  api.post(`/api/auditorias/${auditoriaId}/macrotemas`, datos).then((r) => r.data);
export const editarMacrotema = (id, datos) => api.put(`/api/auditorias/macrotemas/${id}`, datos).then((r) => r.data);
export const moverMacrotema = (id, direccion) =>
  api.post(`/api/auditorias/macrotemas/${id}/mover`, { direccion }).then((r) => r.data);
export const eliminarMacrotema = (id) => api.delete(`/api/auditorias/macrotemas/${id}`);

// ---------- Fotos de perfil ----------
const formFoto = (archivo) => {
  const datos = new FormData();
  datos.append("archivo", archivo);
  return datos;
};
export const obtenerFoto = (usuarioId) =>
  api.get(`/api/usuarios/${usuarioId}/foto`, { responseType: "blob" }).then((r) => r.data);
export const subirMiFoto = (archivo) => api.put("/api/auth/foto", formFoto(archivo)).then((r) => r.data);
export const quitarMiFoto = () => api.delete("/api/auth/foto").then((r) => r.data);

export const cambiarEstado = (auditoriaId, accion) =>
  api.post(`/api/auditorias/${auditoriaId}/${accion}`).then((r) => r.data);

// Descarga binaria: responseType "blob" para recibir el archivo
async function descargar(url, nombre) {
  const { data } = await api.get(url, { responseType: "blob" });
  const enlace = document.createElement("a");
  enlace.href = URL.createObjectURL(data);
  enlace.download = nombre;
  enlace.click();
  URL.revokeObjectURL(enlace.href);
}
export const descargarPapel = (papel, codigoAuditoria) =>
  descargar(`/api/papeles/${papel.id}/documento.docx`, `${papel.referencia}_${codigoAuditoria}.docx`);
export const descargarInforme = (auditoria) =>
  descargar(`/api/auditorias/${auditoria.id}/informe.docx`, `Informe_${auditoria.codigo}.docx`);

// ---------- Administración ----------
export const perfilesActivos = () => api.get("/api/admin/perfiles/activos").then((r) => r.data);

export const admin = {
  perfiles: {
    listar: () => api.get("/api/admin/perfiles").then((r) => r.data),
    auditorias: (id) => api.get(`/api/admin/perfiles/${id}/auditorias`).then((r) => r.data),
    crear: (d) => api.post("/api/admin/perfiles", d).then((r) => r.data),
    editar: (id, d) => api.put(`/api/admin/perfiles/${id}`, d).then((r) => r.data),
    eliminar: (id) => api.delete(`/api/admin/perfiles/${id}`),
  },
  roles: {
    listar: () => api.get("/api/admin/roles").then((r) => r.data),
    permisos: () => api.get("/api/admin/permisos").then((r) => r.data),
    crear: (d) => api.post("/api/admin/roles", d).then((r) => r.data),
    editar: (id, d) => api.put(`/api/admin/roles/${id}`, d).then((r) => r.data),
    eliminar: (id) => api.delete(`/api/admin/roles/${id}`),
  },
  usuarios: {
    listar: () => api.get("/api/admin/usuarios").then((r) => r.data),
    crear: (d) => api.post("/api/admin/usuarios", d).then((r) => r.data),
    editar: (id, d) => api.put(`/api/admin/usuarios/${id}`, d).then((r) => r.data),
    restablecer: (id, nueva) => api.post(`/api/admin/usuarios/${id}/restablecer-password`, { nueva }),
    subirFoto: (id, archivo) => api.put(`/api/admin/usuarios/${id}/foto`, formFoto(archivo)).then((r) => r.data),
    quitarFoto: (id) => api.delete(`/api/admin/usuarios/${id}/foto`).then((r) => r.data),
    exportar: () => descargar("/api/admin/usuarios/exportar", "usuarios_roles_permisos.csv"),
  },
};
