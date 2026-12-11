/**
 * Pregunta antes de una acción importante, como hace la web (marcar realizado, pasar a vencido, aprobar sin foto).
 * Devuelve una promesa: true si la persona confirmó, false si canceló o cerró el aviso.
 */
import { Alert } from 'react-native';

export function confirmar(titulo, texto, botonSi = 'Sí', { peligro = false } = {}) {
  return new Promise((resolver) => {
    Alert.alert(
      titulo,
      texto,
      [
        { text: 'Cancelar', style: 'cancel', onPress: () => resolver(false) },
        { text: botonSi, style: peligro ? 'destructive' : 'default', onPress: () => resolver(true) },
      ],
      { cancelable: true, onDismiss: () => resolver(false) },
    );
  });
}
