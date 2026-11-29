import api from "./client";

// Cada función corresponde a un recurso REST documentado en Swagger (/docs).

export async function login(email, password) {
  // El endpoint sigue el estándar OAuth2: formulario x-www-form-urlencoded.
  const datos = new URLSearchParams({ username: email, password });
  const { data } = await api.post("/api/auth/login", datos);
  return data.access_token;
}

export const obtenerUsuario = () => api.get("/api/auth/me").then((r) => r.data);
export const cerrarSesion = () => api.post("/api/auth/logout");

export const listarAuditorias = () => api.get("/api/auditorias").then((r) => r.data);
export const obtenerAuditoria = (id) => api.get(`/api/auditorias/${id}`).then((r) => r.data);
export const crearAuditoria = (datos) => api.post("/api/auditorias", datos).then((r) => r.data);

export const crearAlcance = (auditoriaId, datos) =>
  api.post(`/api/auditorias/${auditoriaId}/alcances`, datos).then((r) => r.data);

export const crearHallazgo = (alcanceId, datos) =>
  api.post(`/api/auditorias/alcances/${alcanceId}/hallazgos`, datos).then((r) => r.data);
export const actualizarHallazgo = (id, datos) =>
  api.put(`/api/auditorias/hallazgos/${id}`, datos).then((r) => r.data);

export const comentar = (hallazgoId, datos) =>
  api.post(`/api/auditorias/hallazgos/${hallazgoId}/comentarios`, datos).then((r) => r.data);
export const resolverComentario = (id) =>
  api.patch(`/api/auditorias/comentarios/${id}/resolver`).then((r) => r.data);

export const cambiarEstado = (auditoriaId, accion) =>
  api.post(`/api/auditorias/${auditoriaId}/${accion}`).then((r) => r.data);

// Descarga binaria: responseType "blob" para recibir el .docx
export async function descargarInforme(auditoria) {
  const { data } = await api.get(`/api/auditorias/${auditoria.id}/informe.docx`, { responseType: "blob" });
  const url = URL.createObjectURL(data);
  const enlace = document.createElement("a");
  enlace.href = url;
  enlace.download = `Informe_${auditoria.codigo}.docx`;
  enlace.click();
  URL.revokeObjectURL(url);
}
