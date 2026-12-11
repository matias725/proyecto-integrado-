/* =====================================================================
   SGR · sgr.js
   Comodidades de interfaz y diálogos SweetAlert2. Toda regla de negocio
   se valida también en el servidor: si este archivo no carga, el sistema
   sigue funcionando con formularios HTML normales.
   ===================================================================== */
(function () {
    'use strict';

    const hayAlerta = typeof window.Swal !== 'undefined';
    const COLOR = '#920000';

    /* ---------- Fábrica de diálogos con estilo institucional ---------- */
    const dialogo = hayAlerta ? Swal.mixin({
        confirmButtonColor: COLOR,
        cancelButtonColor: '#5f6368',
        reverseButtons: true,
        focusCancel: false,
        customClass: { popup: 'sgr-alerta' },
        buttonsStyling: true,
    }) : null;

    const aviso = hayAlerta ? Swal.mixin({
        toast: true, position: 'top-end', showConfirmButton: false,
        timer: 3500, timerProgressBar: true,
        customClass: { popup: 'sgr-aviso' },
    }) : null;

    /** Confirmación genérica. Devuelve una promesa booleana. */
    function confirmar({ titulo, texto, boton = 'Sí, continuar', icono = 'warning', peligro = false }) {
        if (!dialogo) return Promise.resolve(window.confirm(titulo + (texto ? '\n\n' + texto : '')));
        return dialogo.fire({
            title: titulo, text: texto || '', icon: icono,
            showCancelButton: true, confirmButtonText: boton, cancelButtonText: 'Cancelar',
            confirmButtonColor: peligro ? '#B3261E' : COLOR,
        }).then(r => r.isConfirmed);
    }
    window.SGR = { confirmar, dialogo, aviso, escapar };

    document.addEventListener('DOMContentLoaded', () => {

        /* ---------- 1. Mensajes del servidor → SweetAlert2 ---------- */
        const datos = document.getElementById('mensajes-sgr');
        if (datos) {
            let lista = [];
            try { lista = JSON.parse(datos.textContent); } catch (e) { lista = []; }
            const iconos = { success: 'success', error: 'error', warning: 'warning', info: 'info', debug: 'info' };
            const titulos = { success: 'Operación realizada', error: 'No se pudo completar', warning: 'Atención', info: 'Información' };
            if (hayAlerta && lista.length) {
                // Los errores y advertencias se muestran como diálogo (requieren lectura);
                // los éxitos simples como aviso breve, salvo que indiquen un folio.
                const graves = lista.filter(m => m.nivel === 'error' || m.nivel === 'warning');
                const conFolio = lista.find(m => m.nivel === 'success' && /folio/i.test(m.texto));
                if (graves.length) {
                    const nivel = graves.some(m => m.nivel === 'error') ? 'error' : 'warning';
                    dialogo.fire({ icon: iconos[nivel], title: titulos[nivel],
                        html: graves.map(m => escapar(m.texto)).join('<br>'), confirmButtonText: 'Entendido' });
                } else if (conFolio) {
                    const folio = (conFolio.texto.match(/AT-\d{4}-\d+/) || [''])[0];
                    dialogo.fire({ icon: 'success', title: 'Atención registrada',
                        html: folio ? `Identificador asignado<br><b class="folio-alerta">${escapar(folio)}</b>` : escapar(conFolio.texto),
                        confirmButtonText: 'Aceptar' });
                } else {
                    lista.forEach((m, i) => setTimeout(() => aviso.fire({ icon: iconos[m.nivel] || 'info', title: m.texto }), i * 400));
                }
            } else if (lista.length) {
                // Respaldo accesible si SweetAlert2 no cargó
                const zona = document.createElement('div');
                zona.className = 'aviso';
                zona.setAttribute('role', 'status');
                zona.textContent = lista.map(m => m.texto).join(' ');
                (document.querySelector('main') || document.body).prepend(zona);
            }
        }

        /* ---------- 2. Confirmaciones de acciones (eliminar, desactivar…) ---------- */
        document.querySelectorAll('form[data-confirmar]').forEach(form => {
            form.addEventListener('submit', e => {
                if (form.dataset.confirmado === '1') return;
                e.preventDefault();
                const peligro = /eliminar/i.test(form.dataset.confirmar);
                confirmar({
                    titulo: form.dataset.confirmar,
                    texto: form.dataset.confirmarDetalle,
                    boton: form.dataset.confirmarBoton || (peligro ? 'Sí, eliminar' : 'Sí, continuar'),
                    peligro,
                }).then(ok => {
                    if (ok) {
                        form.dataset.confirmado = '1';
                        bloquearEnvio(form);
                        form.submit();
                    } else if (aviso) {
                        aviso.fire({ icon: 'info', title: 'Acción cancelada. No se realizaron cambios.' });
                    }
                });
            });
        });

        /* ---------- 3. Validación en el navegador ---------- */
        const mensajeCampo = (campo) => {
            const v = campo.validity;
            if (v.valueMissing) return 'Este campo es obligatorio.';
            if (v.typeMismatch && campo.type === 'email') return 'Ingrese un correo válido.';
            if (v.tooShort) return `Debe tener al menos ${campo.minLength} caracteres.`;
            if (v.tooLong) return `No puede superar ${campo.maxLength} caracteres.`;
            if (v.patternMismatch) return campo.title || 'El formato no es válido.';
            if (v.rangeUnderflow || v.rangeOverflow) return 'El valor está fuera del rango permitido.';
            return campo.validationMessage;
        };
        const marcar = (campo) => {
            const contenedor = campo.closest('.campo');
            if (!contenedor) return true;
            const valido = campo.checkValidity();
            const error = contenedor.querySelector('[data-error-cliente]');
            contenedor.classList.toggle('invalido', !valido);
            campo.setAttribute('aria-invalid', valido ? 'false' : 'true');
            if (error) {
                error.hidden = valido;
                error.innerHTML = valido ? '' : '<i class="bi bi-exclamation-circle" aria-hidden="true"></i>' + escapar(mensajeCampo(campo));
            }
            return valido;
        };
        document.querySelectorAll('form[data-validar]').forEach(form => {
            const campos = () => form.querySelectorAll('input:not([type=hidden]):not([type=checkbox]), select, textarea');
            campos().forEach(c => {
                c.addEventListener('blur', () => { if (c.value || c.dataset.tocado) marcar(c); c.dataset.tocado = '1'; });
                c.addEventListener('input', () => { if (c.closest('.campo')?.classList.contains('invalido')) marcar(c); });
            });
            form.addEventListener('submit', e => {
                let primero = null;
                campos().forEach(c => { if (!marcar(c) && !primero) primero = c; });
                if (primero) {
                    e.preventDefault();
                    e.stopImmediatePropagation();
                    primero.focus();
                    if (dialogo) dialogo.fire({ icon: 'warning', title: 'Revise el formulario',
                        text: 'Hay campos obligatorios vacíos o con formato no válido.', confirmButtonText: 'Revisar' });
                }
            });
        });

        /* ---------- 4. Prevenir doble envío ---------- */
        function bloquearEnvio(form) {
            form.dataset.enviando = '1';
            form.querySelectorAll('button[type=submit], button:not([type])').forEach(b => {
                b.disabled = true;
                if (b.dataset.textoEnvio) {
                    b.dataset.textoOriginal = b.innerHTML;
                    b.innerHTML = '<span class="girando" aria-hidden="true"></span>' + escapar(b.dataset.textoEnvio);
                }
            });
            form.setAttribute('aria-busy', 'true');
        }
        document.querySelectorAll('form[data-un-envio]').forEach(form => {
            form.addEventListener('submit', e => {
                if (e.defaultPrevented) return;
                if (form.dataset.enviando === '1') { e.preventDefault(); return; }
                limpio = true; // no advertir cambios sin guardar al enviar
                // Se bloquea después de que el navegador tome los valores del formulario
                setTimeout(() => bloquearEnvio(form), 0);
            });
        });
        // Al volver con el botón "atrás" el navegador puede restaurar la página bloqueada
        window.addEventListener('pageshow', ev => {
            if (!ev.persisted) return;
            document.querySelectorAll('form[data-enviando="1"]').forEach(form => {
                delete form.dataset.enviando;
                form.removeAttribute('aria-busy');
                form.querySelectorAll('button').forEach(b => {
                    b.disabled = false;
                    if (b.dataset.textoOriginal) b.innerHTML = b.dataset.textoOriginal;
                });
            });
        });

        /* ---------- 5. Cambios sin guardar ---------- */
        let sucio = false;
        let limpio = false;
        document.querySelectorAll('form[data-vigilar-cambios]').forEach(form => {
            const marcarSucio = () => { sucio = true; };
            form.addEventListener('input', marcarSucio);
            form.addEventListener('change', marcarSucio);
        });
        window.addEventListener('beforeunload', e => {
            if (sucio && !limpio) { e.preventDefault(); e.returnValue = ''; }
        });
        document.querySelectorAll('[data-cancelar]').forEach(enlace => {
            enlace.addEventListener('click', e => {
                if (!sucio) return;
                e.preventDefault();
                confirmar({ titulo: '¿Descartar los cambios?', texto: 'Los datos ingresados no se guardarán.',
                    boton: 'Sí, descartar', icono: 'question' })
                    .then(ok => { if (ok) { limpio = true; window.location.href = enlace.href; } });
            });
        });

        /* ---------- 6. Cambio de delegación activa ---------- */
        const selector = document.querySelector('[data-cambio-contexto]');
        if (selector) {
            const inicial = selector.value;
            selector.addEventListener('change', () => {
                const texto = selector.options[selector.selectedIndex].text;
                const detalle = sucio
                    ? 'Tiene cambios sin guardar en esta pantalla. Si continúa, se perderán. Los listados, filtros y exportaciones pasarán a la nueva delegación.'
                    : 'Los listados, filtros, exportaciones y formularios pasarán a mostrar la información de esta delegación.';
                confirmar({ titulo: `¿Cambiar a ${texto}?`, texto: detalle, boton: 'Sí, cambiar', icono: sucio ? 'warning' : 'question' })
                    .then(ok => {
                        if (ok) { limpio = true; selector.form.submit(); }
                        else selector.value = inicial;
                    });
            });
        }

        /* ---------- 7. Listados: búsqueda, filtros y exportación ---------- */
        document.querySelectorAll('[data-enviar-al-cambiar]').forEach(sel =>
            sel.addEventListener('change', () => sel.form.requestSubmit ? sel.form.requestSubmit() : sel.form.submit()));

        document.querySelectorAll('[data-busqueda-viva]').forEach(campo => {
            let espera;
            const valorInicial = campo.value;
            campo.addEventListener('input', () => {
                clearTimeout(espera);
                espera = setTimeout(() => {
                    const v = campo.value.trim();
                    if (v === valorInicial.trim()) return;
                    if (v.length === 0 || v.length >= 2) campo.form.requestSubmit ? campo.form.requestSubmit() : campo.form.submit();
                }, 550);
            });
            // Mantener el cursor al final tras recargar
            if (campo.hasAttribute('autofocus')) { const n = campo.value.length; campo.setSelectionRange(n, n); }
        });
        // Estado de carga visible al filtrar
        document.querySelectorAll('form.herramientas').forEach(form =>
            form.addEventListener('submit', () => {
                document.querySelector('.panel .tabla')?.closest('.panel')?.classList.add('cargando');
                form.querySelector('[data-texto-envio]')?.setAttribute('disabled', '');
            }));

        document.querySelectorAll('[data-exportar]').forEach(enlace =>
            enlace.addEventListener('click', e => {
                if (enlace.getAttribute('aria-disabled') === 'true') {
                    e.preventDefault();
                    if (dialogo) dialogo.fire({ icon: 'info', title: 'Nada que exportar', text: 'No hay registros que coincidan con los filtros actuales.' });
                    return;
                }
                if (aviso) aviso.fire({ icon: 'info', title: 'Generando Excel con todos los resultados filtrados…' });
            }));

        /* ---------- 8. Contraseñas ---------- */
        document.querySelectorAll('[data-mostrar-clave]').forEach(boton => {
            boton.addEventListener('click', () => {
                const campo = document.getElementById(boton.dataset.mostrarClave);
                if (!campo) return;
                const mostrar = campo.type === 'password';
                campo.type = mostrar ? 'text' : 'password';
                boton.textContent = mostrar ? 'Ocultar' : 'Mostrar';
                boton.setAttribute('aria-pressed', String(mostrar));
                boton.setAttribute('aria-label', mostrar ? 'Ocultar contraseña' : 'Mostrar contraseña');
            });
        });

        document.querySelectorAll('[data-requisitos-de]').forEach(lista => {
            const clave = document.getElementById(lista.dataset.requisitosDe);
            const reglas = [...lista.querySelectorAll('li[data-patron]')];
            const coincide = lista.querySelector('li[data-coincide]');
            const confirmacion = coincide ? document.getElementById(coincide.dataset.coincide) : null;
            const pintar = (li, ok) => {
                li.classList.toggle('cumple', ok);
                const i = li.querySelector('i');
                if (i) i.className = 'bi ' + (ok ? 'bi-check-circle-fill' : 'bi-circle');
            };
            const evaluar = () => {
                const v = clave?.value || '';
                reglas.forEach(li => pintar(li, new RegExp(li.dataset.patron).test(v)));
                if (coincide && confirmacion) pintar(coincide, v.length > 0 && v === confirmacion.value);
            };
            clave?.addEventListener('input', evaluar);
            confirmacion?.addEventListener('input', evaluar);
            evaluar();
        });

        /* ---------- 9. Código de verificación en seis casillas ---------- */
        document.querySelectorAll('[data-casillas-codigo]').forEach(grupo => {
            const oculto = document.getElementById(grupo.dataset.casillasCodigo);
            const casillas = [...grupo.querySelectorAll('input')];
            const sincronizar = () => { if (oculto) oculto.value = casillas.map(c => c.value).join(''); };
            const repartir = (texto, desde) => {
                const digitos = texto.replace(/\D/g, '').slice(0, casillas.length - desde).split('');
                digitos.forEach((d, i) => { casillas[desde + i].value = d; });
                const siguiente = Math.min(desde + digitos.length, casillas.length - 1);
                casillas[siguiente].focus();
                sincronizar();
            };
            if (oculto && oculto.value) repartir(oculto.value, 0);
            casillas.forEach((c, i) => {
                c.addEventListener('input', () => {
                    if (c.value.length > 1) { repartir(c.value, i); return; }
                    c.value = c.value.replace(/\D/g, '');
                    if (c.value && i < casillas.length - 1) casillas[i + 1].focus();
                    sincronizar();
                });
                c.addEventListener('keydown', e => {
                    if (e.key === 'Backspace' && !c.value && i > 0) { casillas[i - 1].focus(); casillas[i - 1].value = ''; sincronizar(); e.preventDefault(); }
                    if (e.key === 'ArrowLeft' && i > 0) { casillas[i - 1].focus(); e.preventDefault(); }
                    if (e.key === 'ArrowRight' && i < casillas.length - 1) { casillas[i + 1].focus(); e.preventDefault(); }
                });
                c.addEventListener('paste', e => {
                    e.preventDefault();
                    repartir((e.clipboardData || window.clipboardData).getData('text'), i);
                });
                c.addEventListener('focus', () => c.select());
            });
            grupo.closest('form')?.addEventListener('submit', e => {
                sincronizar();
                if (!/^\d{6}$/.test(oculto.value)) {
                    e.preventDefault();
                    e.stopImmediatePropagation();
                    casillas.find(c => !c.value)?.focus();
                    if (dialogo) dialogo.fire({ icon: 'warning', title: 'Código incompleto', text: 'Ingrese los 6 dígitos que recibió por correo.' });
                }
            }, true);
        });

        document.querySelectorAll('[data-cuenta-regresiva]').forEach(boton => {
            let restante = parseInt(boton.dataset.cuentaRegresiva, 10) || 0;
            const texto = boton.parentElement.querySelector('[data-texto-espera]');
            const tic = () => {
                if (restante <= 0) {
                    boton.disabled = false;
                    if (texto) texto.textContent = 'Ya puede solicitar un nuevo código.';
                    return;
                }
                boton.disabled = true;
                if (texto) texto.textContent = `Podrá reenviar en ${restante} s.`;
                restante -= 1;
                setTimeout(tic, 1000);
            };
            tic();
        });

        /* ---------- 10. Acceso: cuentas de demostración ---------- */
        document.querySelectorAll('[data-cuenta]').forEach(boton =>
            boton.addEventListener('click', () => {
                const id = document.getElementById('id_identificador');
                const clave = document.getElementById('id_clave');
                if (!id || !clave) return;
                id.value = boton.dataset.cuenta;
                // La contraseña se completa solo si la pantalla la muestra (SGR_CLAVE_DEMO_VISIBLE); si está oculta,
                // la escribe la persona. Nunca va fija en el código: en AWS es otra.
                const caja = boton.closest('[data-clave-demo]');
                clave.value = caja ? caja.dataset.claveDemo : '';
                clave.focus();
            }));

        /* ---------- 11. Ingreso de atención ---------- */
        const formAtencion = document.getElementById('formAtencion');
        if (formAtencion) {
            const tipo = document.getElementById('id_tipo');
            const sub = document.getElementById('id_subatencion');
            const url = formAtencion.dataset.urlSubatenciones;
            const cargarSub = (conservar) => {
                const previo = conservar ? sub.value : '';
                sub.innerHTML = '';
                const opcion = (valor, texto) => { const o = document.createElement('option'); o.value = valor; o.textContent = texto; return o; };
                if (!tipo.value) {
                    sub.appendChild(opcion('', 'Seleccione primero un tipo'));
                    sub.disabled = true;
                    return;
                }
                sub.disabled = true;
                sub.appendChild(opcion('', 'Cargando…'));
                fetch(`${url}?tipo=${encodeURIComponent(tipo.value)}`, { headers: { 'Accept': 'application/json' }, credentials: 'same-origin' })
                    .then(r => { if (!r.ok) throw new Error(r.status); return r.json(); })
                    .then(datos => {
                        sub.innerHTML = '';
                        const items = datos.subatenciones || [];
                        sub.appendChild(opcion('', items.length ? 'Seleccione…' : 'Este tipo no tiene sub atenciones activas'));
                        items.forEach(s => sub.appendChild(opcion(s.id, s.nombre)));
                        sub.disabled = items.length === 0;
                        if (previo && items.some(s => String(s.id) === previo)) sub.value = previo;
                    })
                    .catch(() => {
                        sub.innerHTML = '';
                        sub.appendChild(opcion('', 'No se pudieron cargar'));
                        if (dialogo) dialogo.fire({ icon: 'error', title: 'Error de conexión', text: 'No se pudieron cargar las sub atenciones. Intente nuevamente.' });
                    });
            };
            if (tipo && sub) {
                tipo.addEventListener('change', () => cargarSub(false));
                cargarSub(true);
            }

            // Búsqueda del solicitante por RUT
            const rut = document.getElementById('id_rut');
            const nombre = document.getElementById('id_nombre');
            const telefono = document.getElementById('id_telefono');
            const estado = document.getElementById('estadoSolicitante');
            if (rut) {
                rut.addEventListener('blur', () => {
                    const valor = rut.value.trim();
                    if (valor.length < 7) return;
                    fetch(`${formAtencion.dataset.urlSolicitante}?rut=${encodeURIComponent(valor)}`, { credentials: 'same-origin' })
                        .then(r => r.ok ? r.json() : null)
                        .then(d => {
                            if (!d) return;
                            if (d.rut) rut.value = d.rut;
                            if (d.encontrado) {
                                if (!nombre.value) nombre.value = d.nombre;
                                if (telefono && !telefono.value) telefono.value = d.telefono || '';
                                estado.innerHTML = '<i class="bi bi-person-check" aria-hidden="true"></i> Vecino registrado: se reutilizan sus datos.';
                            } else if (d.valido === false) {
                                estado.textContent = 'El RUT ingresado no es válido.';
                            } else {
                                estado.innerHTML = '<i class="bi bi-person-plus" aria-hidden="true"></i> RUT nuevo: se registrará al guardar.';
                            }
                        })
                        .catch(() => {});
                });
            }
        }

        /* ---------- 12. Menú lateral en pantallas pequeñas ---------- */
        const alternar = document.querySelector('[data-alternar-menu]');
        const lateral = document.getElementById('menuLateral');
        if (alternar && lateral) {
            const fijar = (abierto) => {
                document.body.classList.toggle('menu-abierto', abierto);
                alternar.setAttribute('aria-expanded', String(abierto));
            };
            alternar.addEventListener('click', () => fijar(!document.body.classList.contains('menu-abierto')));
            document.addEventListener('keydown', e => { if (e.key === 'Escape') fijar(false); });
            lateral.addEventListener('click', e => { if (e.target.closest('a')) fijar(false); });
        }

        /* ---------- 13. Módulos simulados heredados de la EV1 ---------- */
        const abrirModal = (modal) => { modal.classList.add('abierto'); modal.querySelector('input:not([type=hidden]), select, textarea')?.focus(); };
        const cerrarModal = (modal) => modal?.classList.remove('abierto');
        document.querySelectorAll('[data-abrir]').forEach(boton => boton.addEventListener('click', () => {
            const modal = document.getElementById(boton.dataset.abrir);
            if (!modal) return;
            if (boton.dataset.rellenar) {
                Object.entries(JSON.parse(boton.dataset.rellenar)).forEach(([id, valor]) => {
                    const destino = document.getElementById(id);
                    if (!destino) return;
                    if ('value' in destino && destino.tagName !== 'BUTTON') destino.value = valor; else destino.textContent = valor;
                });
            }
            abrirModal(modal);
        }));
        document.querySelectorAll('[data-cerrar]').forEach(b => b.addEventListener('click', () => cerrarModal(b.closest('.telon'))));
        document.querySelectorAll('.telon').forEach(t => t.addEventListener('click', e => { if (e.target === t) cerrarModal(t); }));
        document.addEventListener('keydown', e => { if (e.key === 'Escape') document.querySelectorAll('.telon.abierto').forEach(cerrarModal); });
        document.querySelector('.telon.abierto .campo.invalido input, .telon.abierto .campo.invalido select, .telon.abierto .campo.invalido textarea')?.focus();

        document.querySelectorAll('[data-ir-a]').forEach(sel => sel.addEventListener('change', () => {
            window.location.href = sel.dataset.irA + encodeURIComponent(sel.value);
        }));

        const filas = document.getElementById('filasMetas');
        const totalizador = document.getElementById('totalizador');
        if (filas && totalizador) {
            const totalForms = document.getElementById('id_metas-TOTAL_FORMS');
            const plantilla = document.getElementById('plantillaMeta');
            const guardar = document.getElementById('guardarMetas');
            const coma = n => n.toLocaleString('es-CL', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
            const totalizar = () => {
                let suma = 0;
                filas.querySelectorAll('.fila-meta').forEach(fila => {
                    const quitar = fila.querySelector('input[type=checkbox]');
                    fila.classList.toggle('fila-eliminada', !!quitar?.checked);
                    if (quitar?.checked) return;
                    suma += parseFloat(fila.querySelector('input[name$="-ponderador"]')?.value) || 0;
                });
                const cuadra = Math.abs(suma - 100) < 0.001;
                totalizador.innerHTML = cuadra
                    ? '<span class="estado ok"><i class="bi bi-check-circle"></i> Suma de ponderadores: 100 %</span>'
                    : `<span class="estado error"><i class="bi bi-exclamation-circle"></i> Suma: ${coma(suma)} % · ${suma < 100 ? 'faltan' : 'sobran'} ${coma(Math.abs(100 - suma))} puntos</span>`;
                if (guardar) guardar.title = cuadra ? '' : 'La suma debe cerrar en 100 % (RN-001)';
            };
            filas.addEventListener('input', totalizar);
            filas.addEventListener('change', totalizar);
            document.getElementById('agregarMeta')?.addEventListener('click', () => {
                const indice = Number(totalForms.value);
                filas.insertAdjacentHTML('beforeend', plantilla.innerHTML.replaceAll('__prefix__', indice));
                totalForms.value = indice + 1;
                filas.lastElementChild.querySelector('select')?.focus();
                totalizar();
            });
            totalizar();
        }
    });

    function escapar(texto) {
        return String(texto).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
    }
})();

/* ---------- Medidores: anchos desde atributos data-* (la CSP no permite estilos en línea) ---------- */
document.addEventListener('DOMContentLoaded', () => {
    const porcentaje = (v) => `${Math.max(0, Math.min(parseFloat(v) || 0, 100))}%`;
    document.querySelectorAll('[data-ancho]').forEach(el => { el.style.width = porcentaje(el.dataset.ancho); });
    document.querySelectorAll('[data-izquierda]').forEach(el => { el.style.left = porcentaje(el.dataset.izquierda); });
});

/* ---------- Listas dependientes sin consultar al servidor: opciones con data-padre (sector o encargados
   según la delegación). data-padre puede traer varios valores separados por espacio. ---------- */
document.addEventListener('DOMContentLoaded', () => {
    document.querySelectorAll('select[data-depende-de]').forEach(hijo => {
        const padre = document.getElementById(hijo.dataset.dependeDe);
        if (!padre) return;
        const vacia = hijo.querySelector('option[value=""]');
        const textoVacio = vacia ? vacia.textContent : '';
        const filtrar = () => {
            let visibles = 0;
            hijo.querySelectorAll('option[data-padre]').forEach(o => {
                const corresponde = padre.value !== '' && o.dataset.padre.split(' ').includes(padre.value);
                o.hidden = !corresponde;
                o.disabled = !corresponde;
                if (corresponde) visibles += 1;
            });
            const elegida = hijo.selectedOptions[0];
            if (elegida && elegida.disabled) hijo.value = '';
            if (vacia) {
                vacia.textContent = !padre.value ? 'Elija primero la delegación'
                    : (visibles ? textoVacio : 'No hay opciones en esta delegación');
            }
        };
        padre.addEventListener('change', filtrar);
        filtrar();
    });
});

/* ---------- TUBO en tarjetas (de trabajo y de cartas): arrastrar una tarjeta a otra columna cambia su estado ----------
   Solo las tarjetas que el usuario puede mover traen data-mover. El servidor vuelve a revisar permisos,
   período y estado; si rechaza el cambio, la tarjeta regresa a su columna. «Mover a…» hace lo mismo
   sin mouse (teclado o celular). Lo propio de cada tablero se declara en el HTML:
     raíz      data-tubo-arrastrable data-csrf data-cierres="REALIZADO" data-elemento="solicitud"
     columna   ul[data-columna][data-nombre] y, si pide confirmación, data-confirmar="¿… {folio}…?"
               data-confirmar-texto data-confirmar-etiqueta data-confirmar-boton; data-solo-vencidas="motivo"
               si la columna solo acepta tarjetas vencidas (columna «Vencido»; su opción del menú lleva lo mismo)
     resumen   [data-suma="A B"] cantidad · [data-tasa="A B|C D"] porcentaje (data-verde/data-ambar colorean
               la tarjeta) · [data-vencidas] tarjeta de vencidas
     tarjeta   .tarjeta-tubo[data-mover][data-estado][data-folio][data-vencida] con su .marca-plazo */
document.addEventListener('DOMContentLoaded', () => {
    const tablero = document.querySelector('[data-tubo-arrastrable]');
    if (!tablero) return;
    const { confirmar, dialogo, aviso, escapar } = window.SGR || {};
    const cierres = (tablero.dataset.cierres || 'REALIZADO').split(/\s+/).filter(Boolean);
    const elemento = tablero.dataset.elemento || 'solicitud';
    const columna = (estado) => tablero.querySelector(`ul[data-columna="${estado}"]`);
    let arrastrada = null;

    const contador = (estado) => tablero.querySelector(`[data-contador="${estado}"]`);
    const leer = (estado) => parseInt(contador(estado)?.textContent, 10) || 0;
    const sumar = (estado, n) => { const c = contador(estado); if (c) c.textContent = leer(estado) + n; };
    const sumaDe = (lista) => (lista || '').split(/\s+/).filter(Boolean).reduce((t, e) => t + leer(e), 0);
    const cifra = (n) => n.toLocaleString('es-CL', { minimumFractionDigits: 1, maximumFractionDigits: 1 });

    function marcarVacia(ul) {
        const vacio = ul.querySelector('.sin-tarjetas');
        const hay = ul.querySelector('.tarjeta-tubo');
        if (hay && vacio) vacio.remove();
        if (!hay && !vacio) {
            const li = document.createElement('li');
            li.className = 'ruta sin-tarjetas';
            li.textContent = tablero.dataset.vacio || 'Sin solicitudes';
            ul.append(li);
        }
    }

    function actualizarResumen(cambioVencidas) {
        document.querySelectorAll('[data-suma]').forEach(el => { el.textContent = sumaDe(el.dataset.suma); });
        document.querySelectorAll('[data-tasa]').forEach(el => {
            const [num, den] = el.dataset.tasa.split('|');
            const total = sumaDe(den);
            const tasa = total ? sumaDe(num) / total * 100 : 0;
            el.textContent = cifra(tasa);
            const dato = el.closest('.dato');
            if (dato && el.dataset.verde) {
                dato.classList.remove('verde', 'ambar', 'rojo');
                dato.classList.add(tasa >= +el.dataset.verde ? 'verde' : tasa >= +el.dataset.ambar ? 'ambar' : 'rojo');
            }
        });
        document.querySelectorAll('[data-vencidas]').forEach(el => {
            const vencidas = Math.max(0, (parseInt(el.dataset.vencidas, 10) || 0) + cambioVencidas);
            el.dataset.vencidas = vencidas;
            el.classList.toggle('rojo', vencidas > 0);
            el.classList.toggle('sin-vencidas', vencidas === 0);
            const valor = el.querySelector('.valor');
            if (valor) valor.textContent = vencidas;
        });
    }

    /** «Mover a…»: deshabilita la columna actual y las que solo aceptan vencidas si la tarjeta no lo está. */
    function actualizarMenu(tarjeta) {
        const vencida = tarjeta.hasAttribute('data-vencida');
        tarjeta.querySelectorAll('[data-mover-a] option[value]').forEach(o => {
            if (!o.value) return;
            o.disabled = o.value === tarjeta.dataset.estado || (o.hasAttribute('data-solo-vencidas') && !vencida);
        });
    }

    /** Marca de plazo de la tarjeta (vencida, vence hoy, vence pronto) según lo que diga el servidor. */
    function marcarPlazo(tarjeta, plazo, vencida) {
        tarjeta.classList.toggle('vencida', !!vencida);
        tarjeta.toggleAttribute('data-vencida', !!vencida);
        actualizarMenu(tarjeta);
        const marca = tarjeta.querySelector('.marca-plazo');
        if (!marca) return;
        marca.textContent = plazo ? plazo.texto : '';
        marca.className = `marca-plazo ${plazo ? plazo.clase : ''}`.trim();
        marca.hidden = !plazo;
    }

    /** Pone la tarjeta en la columna del estado y deja contadores, menú y resumen al día. */
    function ubicar(tarjeta, estado, vencida, plazo) {
        const origen = tarjeta.parentElement;
        const anterior = tarjeta.dataset.estado;
        const antesVencida = tarjeta.hasAttribute('data-vencida');
        const destino = columna(estado);
        destino.prepend(tarjeta);
        tarjeta.dataset.estado = estado;
        tarjeta.classList.toggle('realizada', estado === 'REALIZADO');
        tarjeta.classList.toggle('cerrada', cierres.includes(estado));
        marcarPlazo(tarjeta, plazo, vencida);
        const menu = tarjeta.querySelector('[data-mover-a]');
        if (menu) menu.value = '';
        sumar(anterior, -1);
        sumar(estado, 1);
        marcarVacia(origen);
        marcarVacia(destino);
        actualizarResumen((vencida ? 1 : 0) - (antesVencida ? 1 : 0));
    }

    async function pedirConfirmacion(tarjeta, ul) {
        const folio = tarjeta.dataset.folio;
        const titulo = (ul.dataset.confirmar || '').replace('{folio}', folio);
        if (dialogo) {
            const r = await dialogo.fire({
                icon: 'question', title: titulo, text: ul.dataset.confirmarTexto || '',
                input: 'textarea', inputLabel: ul.dataset.confirmarEtiqueta || 'Observación (opcional)',
                inputAttributes: { maxlength: 500 }, showCancelButton: true,
                confirmButtonText: ul.dataset.confirmarBoton || 'Sí, mover', cancelButtonText: 'Cancelar',
            });
            return r.isConfirmed ? { observacion: (r.value || '').trim() } : null;
        }
        return (await confirmar({ titulo })) ? { observacion: '' } : null;
    }

    async function mover(tarjeta, estado) {
        const anterior = tarjeta.dataset.estado;
        if (!estado || estado === anterior || tarjeta.classList.contains('moviendo')) return;
        const ul = columna(estado);
        const nombre = ul.dataset.nombre;
        const folio = tarjeta.dataset.folio;
        let observacion = '';
        if (ul.dataset.confirmar) {
            const respuesta = await pedirConfirmacion(tarjeta, ul);
            if (!respuesta) {
                const menu = tarjeta.querySelector('[data-mover-a]');
                if (menu) menu.value = '';
                return;
            }
            observacion = respuesta.observacion;
        }
        const marca = tarjeta.querySelector('.marca-plazo');
        const vuelta = { padre: tarjeta.parentElement, siguiente: tarjeta.nextElementSibling,
                         vencida: tarjeta.hasAttribute('data-vencida'),
                         plazo: marca && !marca.hidden ? { texto: marca.textContent, clase: marca.className.replace('marca-plazo', '').trim() } : null };
        // Mientras responde el servidor: al cerrarse deja de estar vencida; si no, conserva su marca
        const cierra = cierres.includes(estado);
        ubicar(tarjeta, estado, vuelta.vencida && !cierra, cierra ? null : vuelta.plazo);
        tarjeta.classList.add('moviendo');
        tarjeta.setAttribute('aria-busy', 'true');
        const datos = new FormData();
        datos.append('estado', estado);
        datos.append('observacion', observacion);
        let respuesta = null;
        try {
            const r = await fetch(tarjeta.dataset.mover, {
                method: 'POST', body: datos, credentials: 'same-origin',
                headers: { 'X-CSRFToken': tablero.dataset.csrf, 'Accept': 'application/json' },
            });
            respuesta = await r.json().catch(() => ({ ok: false, error: 'El servidor no respondió como se esperaba.' }));
            if (!r.ok && respuesta.ok !== false) respuesta = { ok: false, error: 'No se pudo guardar el cambio.' };
        } catch (e) {
            respuesta = { ok: false, error: 'Sin conexión con el servidor. Intente de nuevo.' };
        }
        tarjeta.classList.remove('moviendo');
        tarjeta.removeAttribute('aria-busy');
        if (respuesta.ok) {
            // El servidor confirma si quedó vencida y qué marca de plazo lleva
            const cambio = (respuesta.vencida ? 1 : 0) - (tarjeta.hasAttribute('data-vencida') ? 1 : 0);
            marcarPlazo(tarjeta, respuesta.plazo || null, respuesta.vencida);
            if (cambio) actualizarResumen(cambio);
            if (aviso) aviso.fire({ icon: 'success', title: respuesta.mensaje || `${folio} quedó «${nombre}».` });
            return;
        }
        // Rechazado: la tarjeta vuelve a su lugar
        ubicar(tarjeta, anterior, vuelta.vencida, vuelta.plazo);
        if (vuelta.siguiente && vuelta.siguiente.parentElement === vuelta.padre) {
            vuelta.padre.insertBefore(tarjeta, vuelta.siguiente);
        }
        const motivo = respuesta.error || 'No se pudo guardar el cambio.';
        if (dialogo) {
            dialogo.fire({ icon: 'error', title: `No se movió la ${elemento}`, html: escapar(motivo),
                           confirmButtonText: 'Entendido' });
        } else {
            window.alert(motivo);
        }
    }

    tablero.addEventListener('dragstart', (e) => {
        const tarjeta = e.target.closest && e.target.closest('.tarjeta-tubo[data-mover]');
        if (!tarjeta) return;
        arrastrada = tarjeta;
        tarjeta.classList.add('arrastrando');
        tablero.classList.add('arrastrando-tarjeta');
        e.dataTransfer.effectAllowed = 'move';
        e.dataTransfer.setData('text/plain', tarjeta.dataset.folio);
    });
    tablero.addEventListener('dragend', () => {
        if (arrastrada) arrastrada.classList.remove('arrastrando');
        arrastrada = null;
        tablero.classList.remove('arrastrando-tarjeta');
        tablero.querySelectorAll('.destino-activo, .destino-bloqueado')
            .forEach(el => el.classList.remove('destino-activo', 'destino-bloqueado'));
    });
    tablero.querySelectorAll('.columna-tubo').forEach(seccion => {
        const ul = seccion.querySelector('ul[data-columna]');
        const otraColumna = () => arrastrada && arrastrada.dataset.estado !== ul.dataset.columna;
        // Columna «Vencido»: solo recibe tarjetas cuya fecha de compromiso ya pasó
        const bloqueada = () => ul.hasAttribute('data-solo-vencidas') && !arrastrada.hasAttribute('data-vencida');
        seccion.addEventListener('dragover', (e) => {
            if (!otraColumna()) return;
            e.preventDefault();
            if (bloqueada()) {
                e.dataTransfer.dropEffect = 'none';
                seccion.classList.add('destino-bloqueado');
                return;
            }
            e.dataTransfer.dropEffect = 'move';
            seccion.classList.add('destino-activo');
        });
        seccion.addEventListener('dragleave', (e) => {
            if (!seccion.contains(e.relatedTarget)) seccion.classList.remove('destino-activo', 'destino-bloqueado');
        });
        seccion.addEventListener('drop', (e) => {
            if (!otraColumna()) return;
            e.preventDefault();
            seccion.classList.remove('destino-activo', 'destino-bloqueado');
            if (bloqueada()) {
                const folio = arrastrada.dataset.folio;
                arrastrada.classList.remove('arrastrando');
                arrastrada = null;
                tablero.classList.remove('arrastrando-tarjeta');
                const motivo = `${folio} todavía está a tiempo. ${ul.dataset.soloVencidas}`;
                if (dialogo) dialogo.fire({ icon: 'info', title: `No se movió la ${elemento}`, html: escapar(motivo),
                                            confirmButtonText: 'Entendido' });
                else window.alert(motivo);
                return;
            }
            const tarjeta = arrastrada;
            arrastrada = null;
            tarjeta.classList.remove('arrastrando');
            tablero.classList.remove('arrastrando-tarjeta');
            mover(tarjeta, ul.dataset.columna);
        });
    });
    tablero.addEventListener('change', (e) => {
        if (!e.target.matches('[data-mover-a]')) return;
        mover(e.target.closest('.tarjeta-tubo'), e.target.value);
    });
});
