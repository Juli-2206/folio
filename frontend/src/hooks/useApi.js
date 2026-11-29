import { useCallback, useEffect, useReducer } from "react";
import { mensajeError } from "../api/client";

// Estados posibles de una petición: cargando → datos | error
function reducer(estado, accion) {
  switch (accion.type) {
    case "CARGANDO":
      return { ...estado, cargando: true, error: null };
    case "EXITO":
      return { datos: accion.datos, cargando: false, error: null };
    case "ERROR":
      return { ...estado, cargando: false, error: accion.error };
    default:
      return estado;
  }
}

/**
 * Hook personalizado: ejecuta una función de la API al montar el componente
 * (useEffect) y administra su estado con useReducer. Devuelve recargar()
 * para volver a consultar después de crear o modificar datos.
 */
export function useApi(funcion, dependencias = []) {
  const [estado, dispatch] = useReducer(reducer, { datos: null, cargando: true, error: null });
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const ejecutar = useCallback(funcion, dependencias);

  const recargar = useCallback(async () => {
    dispatch({ type: "CARGANDO" });
    try {
      dispatch({ type: "EXITO", datos: await ejecutar() });
    } catch (e) {
      dispatch({ type: "ERROR", error: mensajeError(e) });
    }
  }, [ejecutar]);

  useEffect(() => {
    recargar();
  }, [recargar]);

  return { ...estado, recargar };
}
