import { createContext, useCallback, useContext, useEffect, useMemo, useReducer } from "react";
import { configurarSesion } from "../api/client";
import * as folio from "../api/folio";

// Context API: comparte la sesión con cualquier componente sin pasar props.
const AuthContext = createContext(null);

const estadoInicial = { usuario: null, token: null, cargando: true };

// useReducer: todas las transiciones de la sesión en un solo lugar.
function authReducer(estado, accion) {
  switch (accion.type) {
    case "INICIO_OK":
      return { usuario: accion.usuario, token: accion.token, cargando: false };
    case "SIN_SESION":
    case "CERRAR":
      return { usuario: null, token: null, cargando: false };
    default:
      throw new Error(`Acción desconocida: ${accion.type}`);
  }
}

const CLAVE = "folio_token";

export function AuthProvider({ children }) {
  const [estado, dispatch] = useReducer(authReducer, estadoInicial);

  const cerrar = useCallback(() => {
    sessionStorage.removeItem(CLAVE);
    configurarSesion(null);
    dispatch({ type: "CERRAR" });
  }, []);

  // useEffect: al cargar la app, recupera la sesión de esta pestaña si existe.
  useEffect(() => {
    const token = sessionStorage.getItem(CLAVE);
    if (!token) {
      dispatch({ type: "SIN_SESION" });
      return;
    }
    configurarSesion(token, cerrar);
    folio
      .obtenerUsuario()
      .then((usuario) => dispatch({ type: "INICIO_OK", usuario, token }))
      .catch(cerrar);
  }, [cerrar]);

  const iniciarSesion = useCallback(
    async (email, password) => {
      const token = await folio.login(email, password);
      configurarSesion(token, cerrar);
      const usuario = await folio.obtenerUsuario();
      sessionStorage.setItem(CLAVE, token);
      dispatch({ type: "INICIO_OK", usuario, token });
    },
    [cerrar]
  );

  const salir = useCallback(async () => {
    try {
      await folio.cerrarSesion();
    } finally {
      cerrar();
    }
  }, [cerrar]);

  // Vuelve a consultar el usuario (por ejemplo, después de cambiar la contraseña)
  const refrescar = useCallback(async () => {
    const usuario = await folio.obtenerUsuario();
    dispatch({ type: "INICIO_OK", usuario, token: estado.token });
  }, [estado.token]);

  const valor = useMemo(
    () => ({ ...estado, iniciarSesion, salir, refrescar, puede: (permiso) => tiene(estado.usuario, permiso) }),
    [estado, iniciarSesion, salir, refrescar]
  );
  return <AuthContext.Provider value={valor}>{children}</AuthContext.Provider>;
}

// Hook personalizado que encapsula useContext.
export function useAuth() {
  const contexto = useContext(AuthContext);
  if (!contexto) throw new Error("useAuth debe usarse dentro de <AuthProvider>");
  return contexto;
}

// Permisos del rol del usuario (vienen de /api/auth/me y se validan de nuevo en la API).
export function tiene(usuario, permiso) {
  return Boolean(usuario?.rol?.permisos?.includes(permiso));
}

export const PERMISOS_ADMIN = ["usuarios.administrar", "roles.administrar", "perfiles.administrar"];
