import { useRef, useState } from "react";
import { mensajeError } from "../api/client";
import FotoUsuario, { invalidarFoto } from "./FotoUsuario";

const MAX_BYTES = 2 * 1024 * 1024;

/**
 * Subir, cambiar o quitar la foto de perfil (opcional).
 * `subir(archivo)` y `quitar()` llaman a la API y devuelven el usuario actualizado.
 */
export default function FotoEditor({ usuario, subir, quitar, alCambiar }) {
  const entrada = useRef(null);
  const [version, setVersion] = useState(0);
  const [error, setError] = useState("");
  const [trabajando, setTrabajando] = useState(false);

  async function ejecutar(promesa) {
    setError("");
    setTrabajando(true);
    try {
      const actualizado = await promesa;
      invalidarFoto(usuario.id);
      setVersion((v) => v + 1);
      alCambiar?.(actualizado);
    } catch (err) {
      setError(mensajeError(err));
    } finally {
      setTrabajando(false);
    }
  }

  function elegir(e) {
    const archivo = e.target.files?.[0];
    e.target.value = "";
    if (!archivo) return;
    if (archivo.size > MAX_BYTES) return setError("La foto supera el tamaño máximo de 2 MB");
    ejecutar(subir(archivo));
  }

  return (
    <div className="foto-editor">
      <FotoUsuario usuario={usuario} tamano={104} version={version} />
      <div className="foto-editor-acciones">
        <p className="sin-margen">
          <strong>Foto</strong> <span className="sutil">(opcional)</span>
        </p>
        <div className="acciones">
          <button type="button" disabled={trabajando} onClick={() => entrada.current?.click()}>
            {usuario.tiene_foto ? "Cambiar foto" : "Subir foto"}
          </button>
          {usuario.tiene_foto && (
            <button type="button" className="secundario" disabled={trabajando} onClick={() => ejecutar(quitar())}>
              Quitar
            </button>
          )}
        </div>
        <p className="sutil pequeno sin-margen">
          JPG, PNG o WEBP, máximo 2 MB. Se recorta en cuadrado. Sin foto, se muestran las iniciales.
        </p>
        {error && <p className="error sin-margen">{error}</p>}
        <input ref={entrada} type="file" accept="image/jpeg,image/png,image/webp" hidden onChange={elegir} />
      </div>
    </div>
  );
}
