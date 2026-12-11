/**
 * Carga datos de la API con estados de carga, error y «tirar para actualizar».
 * Si el servidor responde 401, la sesión vuelve al inicio de sesión (useSesion().revisarError).
 */
import { useCallback, useEffect, useRef, useState } from 'react';

import { useSesion } from '../sesion/Sesion';

/** `obtener` debe ser estable (una función importada o envuelta en useCallback): al cambiar, se vuelve a cargar. */
export function useCarga(obtener) {
  const { revisarError } = useSesion();
  const [datos, setDatos] = useState(null);
  const [error, setError] = useState(null);
  const [cargando, setCargando] = useState(true);
  const [refrescando, setRefrescando] = useState(false);
  const vigente = useRef(0);

  const cargar = useCallback(
    async (comoRefresco = false) => {
      const numero = ++vigente.current; // descarta respuestas viejas si cambian los filtros mientras carga
      if (comoRefresco) setRefrescando(true);
      else setCargando(true);
      setError(null);
      try {
        const r = await obtener();
        if (numero === vigente.current) setDatos(r);
      } catch (e) {
        if (numero === vigente.current && !(await revisarError(e))) setError(e);
      } finally {
        if (numero === vigente.current) {
          setCargando(false);
          setRefrescando(false);
        }
      }
    },
    [obtener, revisarError],
  );

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    cargar(false);
  }, [cargar]);

  return { datos, setDatos, error, cargando, refrescando, recargar: () => cargar(false), refrescar: () => cargar(true) };
}
