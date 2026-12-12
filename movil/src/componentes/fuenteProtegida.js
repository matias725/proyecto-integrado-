/**
 * Fuente de una imagen protegida por token: en Android e iOS, <Image> envía la cabecera Authorization.
 * (En la web no se puede: ver fuenteProtegida.web.js.)
 */
import { useEffect, useState } from 'react';

import { token } from '../api/cliente';

export function useFuenteProtegida(url) {
  const [t, setT] = useState(null);
  useEffect(() => {
    let activo = true;
    token().then((valor) => activo && setT(valor));
    return () => {
      activo = false;
    };
  }, []);
  return t && url ? { uri: url, headers: { Authorization: `Bearer ${t}` } } : null;
}
