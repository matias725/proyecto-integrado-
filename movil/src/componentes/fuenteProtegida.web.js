/**
 * Versión web (desarrollo y capturas): el navegador no envía cabeceras en <img>, así que se descarga la
 * imagen con fetch + token y se muestra como blob local.
 */
import { useEffect, useState } from 'react';

import { token } from '../api/cliente';

export function useFuenteProtegida(url) {
  const [fuente, setFuente] = useState(null);
  useEffect(() => {
    let activo = true;
    let objeto = null;
    (async () => {
      const t = await token();
      if (!t || !url) return;
      const r = await fetch(url, { headers: { Authorization: `Bearer ${t}` } });
      if (!r.ok) return;
      objeto = URL.createObjectURL(await r.blob());
      if (activo) setFuente({ uri: objeto });
    })().catch(() => {});
    return () => {
      activo = false;
      if (objeto) URL.revokeObjectURL(objeto);
    };
  }, [url]);
  return fuente;
}
