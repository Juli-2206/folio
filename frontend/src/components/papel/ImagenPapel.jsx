import { useEffect, useState } from "react";
import { obtenerImagenPapel } from "../../api/folio";

// Las imágenes no son públicas: se piden con el token y se muestran como objectURL.
const cache = new Map();

export default function ImagenPapel({ imagenId, alt = "" }) {
  const [url, setUrl] = useState(cache.get(imagenId) ?? null);
  const [fallo, setFallo] = useState(false);

  useEffect(() => {
    let activo = true;
    if (cache.has(imagenId)) {
      setUrl(cache.get(imagenId));
      return undefined;
    }
    obtenerImagenPapel(imagenId)
      .then((blob) => {
        const objeto = URL.createObjectURL(blob);
        cache.set(imagenId, objeto);
        if (activo) setUrl(objeto);
      })
      .catch(() => activo && setFallo(true));
    return () => {
      activo = false;
    };
  }, [imagenId]);

  if (fallo) return <p className="sutil">[Imagen no disponible]</p>;
  if (!url) return <div className="imagen-cargando">Cargando imagen…</div>;
  return <img src={url} alt={alt} />;
}
