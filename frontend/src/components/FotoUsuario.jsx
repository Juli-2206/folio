import { useEffect, useState } from "react";
import { obtenerFoto } from "../api/folio";

// Caché de fotos ya descargadas: { usuarioId: objectURL }
const cache = new Map();

// Borra la foto en caché (después de subir o quitar una foto)
export function invalidarFoto(usuarioId) {
  const url = cache.get(usuarioId);
  if (url) URL.revokeObjectURL(url);
  cache.delete(usuarioId);
}

const FONDOS = ["#C7D5E8", "#D9E7D4", "#EADCF2", "#F6DCCB", "#D6E9EE", "#EFE6C8"];
const TEXTOS = ["#1F3A5F", "#24502C", "#4B2A63", "#7A3510", "#1D5360", "#5C4A0E"];

function iniciales(nombre = "") {
  return nombre
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0].toUpperCase())
    .join("");
}

/**
 * Foto de perfil del usuario. La imagen se pide a la API con el token
 * (no es pública), por eso se descarga como blob. Sin foto, muestra iniciales.
 */
export default function FotoUsuario({ usuario, tamano = 48, version = 0, className = "" }) {
  const [url, setUrl] = useState(usuario?.tiene_foto ? cache.get(usuario.id) : null);

  useEffect(() => {
    let activo = true;
    if (!usuario?.tiene_foto) {
      setUrl(null);
      return undefined;
    }
    if (cache.has(usuario.id)) {
      setUrl(cache.get(usuario.id));
      return undefined;
    }
    obtenerFoto(usuario.id)
      .then((blob) => {
        const nueva = URL.createObjectURL(blob);
        cache.set(usuario.id, nueva);
        if (activo) setUrl(nueva);
      })
      .catch(() => activo && setUrl(null));
    return () => {
      activo = false;
    };
  }, [usuario?.id, usuario?.tiene_foto, version]);

  const estilo = { width: tamano, height: tamano, fontSize: tamano * 0.34 };
  if (url) return <img src={url} alt={`Foto de ${usuario.nombre}`} className={`foto ${className}`} style={estilo} />;
  const i = (usuario?.id ?? 0) % FONDOS.length;
  return (
    <div
      role="img"
      aria-label={`Iniciales de ${usuario?.nombre ?? ""}`}
      className={`foto iniciales ${className}`}
      style={{ ...estilo, background: FONDOS[i], color: TEXTOS[i] }}
    >
      {iniciales(usuario?.nombre)}
    </div>
  );
}
