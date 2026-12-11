/**
 * Estado de la sesión de la app: quién está conectado y qué puede hacer (`usuario.puede`).
 * Al abrir la app se comprueba el token guardado con GET /yo/: si sigue sirviendo entra directo;
 * si responde 401 vuelve al inicio de sesión.
 */
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { Platform } from 'react-native';

import * as api from '../api/cliente';

const ContextoSesion = createContext(null);

export function nombreDispositivo() {
  const sistema = Platform.OS === 'ios' ? 'iPhone/iPad' : Platform.OS === 'android' ? 'Android' : Platform.OS;
  return `App SGR · ${sistema}`;
}

export function ProveedorSesion({ children }) {
  // estado: 'revisando' | 'sin_sesion' | 'con_sesion' | 'sin_conexion'
  const [estado, setEstado] = useState('revisando');
  const [usuario, setUsuario] = useState(null);
  const [periodo, setPeriodo] = useState(null);
  const [aviso, setAviso] = useState(null);

  const revisar = useCallback(async () => {
    setEstado('revisando');
    try {
      if (!(await api.token())) {
        setEstado('sin_sesion');
        return;
      }
      const datos = await api.yo();
      setUsuario(datos.usuario);
      setPeriodo(datos.periodo || null);
      setEstado('con_sesion');
    } catch (e) {
      if (e.codigo === 'sin_conexion' || e.codigo === 'reiniciando') {
        setAviso(e.message);
        setEstado('sin_conexion');
      } else {
        await api.borrarToken();
        setEstado('sin_sesion');
      }
    }
  }, []);

  useEffect(() => {
    // al abrir la app se consulta al servidor si el token guardado sigue sirviendo
    // eslint-disable-next-line react-hooks/set-state-in-effect
    revisar();
  }, [revisar]);

  const entrar = useCallback(async (nombre, clave) => {
    const u = await api.iniciarSesion(nombre, clave, nombreDispositivo());
    setUsuario(u);
    setAviso(null);
    setEstado('con_sesion');
    try {
      const datos = await api.yo();
      setPeriodo(datos.periodo || null);
    } catch {
      // el período se muestra también desde el resumen: no impide entrar
    }
    return u;
  }, []);

  const salir = useCallback(async (mensaje = null) => {
    await api.cerrarSesion();
    setUsuario(null);
    setPeriodo(null);
    setAviso(mensaje);
    setEstado('sin_sesion');
  }, []);

  /** Si una llamada respondió 401 (token vencido o revocado), vuelve al inicio de sesión. Devuelve true si lo hizo. */
  const revisarError = useCallback(async (e) => {
    if (e && e.http === 401) {
      await api.borrarToken();
      setUsuario(null);
      setAviso('Tu sesión venció o se cerró desde otro lugar. Vuelve a iniciar sesión.');
      setEstado('sin_sesion');
      return true;
    }
    return false;
  }, []);

  const valor = useMemo(
    () => ({ estado, usuario, periodo, aviso, setAviso, setPeriodo, entrar, salir, revisar, revisarError }),
    [estado, usuario, periodo, aviso, entrar, salir, revisar, revisarError],
  );
  return <ContextoSesion.Provider value={valor}>{children}</ContextoSesion.Provider>;
}

export function useSesion() {
  const ctx = useContext(ContextoSesion);
  if (!ctx) throw new Error('useSesion debe usarse dentro de <ProveedorSesion>');
  return ctx;
}

/** Quien aprueba (coordinación o delegado) ve la pestaña «Por aprobar». */
export const apruebaEvidencias = (usuario) => Boolean(usuario && usuario.puede && usuario.puede.aprobar);
export const veCompromisos = (usuario) => Boolean(usuario && usuario.puede && usuario.puede.ver_compromisos);
