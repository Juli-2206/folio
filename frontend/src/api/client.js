import axios from "axios";

// Instancia única de Axios para toda la aplicación.
const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://localhost:8000",
  timeout: 15000,
});

let tokenActual = null;
let alExpirarSesion = () => {};

export function configurarSesion(token, onExpira) {
  tokenActual = token;
  if (onExpira) alExpirarSesion = onExpira;
}

// Interceptor de solicitud: agrega el token JWT a cada petición.
api.interceptors.request.use((config) => {
  if (tokenActual) config.headers.Authorization = `Bearer ${tokenActual}`;
  return config;
});

// Interceptor de respuesta: si la sesión venció (401), se cierra en la interfaz.
api.interceptors.response.use(
  (respuesta) => respuesta,
  (error) => {
    if (error.response?.status === 401 && tokenActual) alExpirarSesion();
    return Promise.reject(error);
  }
);

// Convierte los errores de la API (FastAPI) en un mensaje legible.
export function mensajeError(error) {
  const detalle = error.response?.data?.detail;
  if (Array.isArray(detalle)) return detalle.map((d) => `${d.loc?.at(-1)}: ${d.msg}`).join(" · ");
  return detalle || "No fue posible comunicarse con el servidor";
}

export default api;
