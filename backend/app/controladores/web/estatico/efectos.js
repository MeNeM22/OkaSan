// Efectos pequeños de OkaSan. Ninguno es necesario para entender la página:
// si el JS falla, los datos y los formularios siguen funcionando.

const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

// Todas las ventanas (dictado, heladera nueva y confirmar) atrapan el teclado
// adentro mientras están abiertas: Tab no se escapa a la página de atrás.
const FOCALIZABLES =
  'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';

const mantenerFoco = (contenedor, evento) => {
  if (evento.key !== "Tab") return;
  const items = Array.from(contenedor.querySelectorAll(FOCALIZABLES)).filter(
    (elemento) => !elemento.hidden && elemento.offsetParent !== null,
  );
  if (!items.length) return;
  const primero = items[0];
  const ultimo = items[items.length - 1];
  if (!contenedor.contains(document.activeElement)) {
    evento.preventDefault();
    primero.focus();
  } else if (evento.shiftKey && document.activeElement === primero) {
    evento.preventDefault();
    ultimo.focus();
  } else if (!evento.shiftKey && document.activeElement === ultimo) {
    evento.preventDefault();
    primero.focus();
  }
};

// Si un formulario volvió con un error, el aviso ya está adentro del formulario
// y el foco va al campo que lo causó.
document.querySelectorAll("[data-formulario-con-error]").forEach((formulario) => {
  const aviso = formulario.querySelector("[data-error-formulario]");
  if (!aviso) return;
  const nombre = formulario.dataset.formularioConError;
  const campo = nombre ? formulario.querySelector(`[name="${nombre}"]`) : null;
  const destino = campo || formulario.querySelector("input, select, textarea");
  if (!destino) return;
  if (campo) campo.setAttribute("aria-invalid", "true");
  destino.focus({ preventScroll: true });
  destino.scrollIntoView({ block: "center" });
});

// 1. El tipo de comida decide qué campos extra se muestran.
const tipo = document.getElementById("tipo");
const campoOrigen = document.getElementById("campo-origen");
const campoTemporada = document.getElementById("campo-temporada");

if (tipo && campoOrigen && campoTemporada) {
  const actualizarCampos = () => {
    campoOrigen.hidden = tipo.value !== "pescado";
    campoTemporada.hidden = !["fruta", "verdura"].includes(tipo.value);
  };
  tipo.addEventListener("change", actualizarCampos);
  actualizarCampos();
}

// 2. Onda al apretar cualquier botón.
document.querySelectorAll(".boton").forEach((boton) => {
  boton.addEventListener("click", (evento) => {
    const rect = boton.getBoundingClientRect();
    const onda = document.createElement("span");
    onda.className = "onda";
    onda.style.left = `${(evento.clientX || rect.left + rect.width / 2) - rect.left - 9}px`;
    onda.style.top = `${(evento.clientY || rect.top + rect.height / 2) - rect.top - 9}px`;
    boton.appendChild(onda);
    onda.addEventListener("animationend", () => onda.remove());
  });
});

// 3. Contadores que suben desde cero hasta su valor real.
// Al llegar desde otra área, el número se muestra ya en su valor: si contara
// desde cero durante el deslizamiento, la sección nueva parecería estar
// todavía cargando.
document.querySelectorAll(".metrica__numero").forEach((numero) => {
  const destino = Number(numero.dataset.valor || 0);
  if (reduceMotion || document.documentElement.dataset.desliz) {
    numero.textContent = String(destino);
    return;
  }

  const duracion = 900;
  const inicio = performance.now();
  const paso = (ahora) => {
    const avance = Math.min((ahora - inicio) / duracion, 1);
    const suave = 1 - (1 - avance) ** 3;
    numero.textContent = String(Math.round(destino * suave));
    if (avance < 1) requestAnimationFrame(paso);
  };
  requestAnimationFrame(paso);
});

// 4. Fecha de hoy en texto, para que la página se sienta viva.
const reloj = document.getElementById("hoy");
if (reloj) {
  const texto = new Date().toLocaleDateString("es-AR", {
    weekday: "long",
    day: "numeric",
    month: "long",
  });
  reloj.textContent = texto.charAt(0).toUpperCase() + texto.slice(1);
}

// 5. Tablero de tareas: arrastrar una tarjeta a otra columna sin recargar.
// La tarjeta se mueve en el acto y el POST se hace por fetch al mismo endpoint.
// Si falla la red, queda el formulario de siempre como respaldo.
const tablero = document.querySelector(".tablero");
const formularioMover = document.getElementById("formulario-mover");

if (tablero && formularioMover) {
  const columnas = Array.from(tablero.querySelectorAll(".tablero__columna"));
  const aviso = document.getElementById("aviso-tablero");
  const campoNombre = formularioMover.querySelector('input[name="nombre"]');
  const campoEstado = formularioMover.querySelector('input[name="estado"]');

  const mostrarAviso = (texto) => {
    if (!aviso) return;
    aviso.textContent = texto;
    aviso.hidden = !texto;
  };

  const progreso = document.querySelector(".tablero-progreso");

  // Completar una tarea sin recargar también mueve la barra de progreso.
  const actualizarProgreso = () => {
    if (!progreso) return;
    const total = tablero.querySelectorAll(".tarjeta").length;
    const hechas = tablero.querySelectorAll(
      '.tablero__columna[data-estado="hecha"] .tarjeta',
    ).length;
    progreso.querySelector("[data-progreso-texto]").textContent = `${hechas} de ${total}`;
    const barra = progreso.querySelector('[role="progressbar"]');
    barra.setAttribute("aria-valuenow", String(hechas));
    barra.setAttribute("aria-valuetext", `${hechas} de ${total} tareas`);
    progreso.querySelector(".tablero-progreso__relleno").style.width = total
      ? `${Math.round((hechas / total) * 100)}%`
      : "0%";
  };

  const actualizarColumna = (columna) => {
    const lista = columna.querySelector(".tablero__lista");
    const cantidad = lista.querySelectorAll(".tarjeta:not([hidden])").length;
    const conteo = columna.querySelector(".tablero__conteo");
    conteo.textContent = String(cantidad);
    conteo.setAttribute("aria-label", `${cantidad} tareas`);
    const vacio = columna.querySelector(".tablero__vacio");
    if (vacio) vacio.hidden = cantidad > 0;
  };

  const destacar = (tarjeta) => {
    // `aparecer` es solo para la carga inicial: repetirla al mover hacía que
    // la tarjeta desapareciera y volviera a entrar. Acá solo se resalta.
    tarjeta.classList.remove("aparecer");
    if (reduceMotion) return;
    tarjeta.classList.remove("tarjeta--movida");
    requestAnimationFrame(() => {
      tarjeta.classList.add("tarjeta--movida");
      tarjeta.addEventListener(
        "animationend",
        () => tarjeta.classList.remove("tarjeta--movida"),
        { once: true },
      );
    });
  };

  // El botón de la tarjeta dice lo contrario de su columna: en pendiente y
  // en curso completa, en hecha reabre. Al mover la tarjeta hay que darle
  // vuelta, porque el mismo elemento viaja a la otra columna. El botón de
  // pasar a la columna vecina se actualiza igual.
  const actualizarAlternar = (tarjeta, estado) => {
    const hecha = estado === "hecha";
    const formulario = tarjeta.querySelector(".tarjeta__alternar");
    if (formulario) {
      const campo = formulario.querySelector('input[name="estado"]');
      const boton = formulario.querySelector("button");
      const nombre = tarjeta.dataset.nombre || "";
      campo.value = hecha ? "pendiente" : "hecha";
      const icono = boton.querySelector("[aria-hidden]");
      const texto = boton.querySelector(".tarjeta__hecho-texto");
      if (icono) icono.textContent = hecha ? "↺" : "✓";
      if (texto) texto.textContent = hecha ? "Reabrir" : "Hecha";
      boton.title = hecha ? "Reabrir" : "Marcar como hecha";
      boton.setAttribute(
        "aria-label",
        hecha ? `Reabrir ${nombre}` : `Marcar ${nombre} como hecha`,
      );
    }

    const pasar = tarjeta.querySelector(".tarjeta__pasar");
    if (pasar) {
      const enCurso = estado === "en_curso";
      pasar.hidden = hecha;
      pasar.querySelector('input[name="estado"]').value = enCurso ? "pendiente" : "en_curso";
      pasar.querySelector("button").textContent = enCurso
        ? "Volver a Pendiente"
        : "Pasar a En curso";
    }
  };

  const insertarAlFinal = (lista, tarjeta) => {
    const vacio = lista.querySelector(".tablero__vacio");
    if (vacio) lista.insertBefore(tarjeta, vacio);
    else lista.appendChild(tarjeta);
  };

  // La web ya ordena por vencimiento; acá se respeta el mismo criterio:
  // fecha más próxima primero, sin fecha al final.
  const insertarOrdenado = (lista, tarjeta) => {
    const fecha = tarjeta.dataset.fechaLimite || "";
    const tarjetas = Array.from(lista.children).filter((hijo) =>
      hijo.classList.contains("tarjeta")
    );
    const posterior = fecha
      ? tarjetas.find((otra) => {
          const otraFecha = otra.dataset.fechaLimite || "";
          return !otraFecha || otraFecha > fecha;
        })
      : null;
    if (posterior) lista.insertBefore(tarjeta, posterior);
    else insertarAlFinal(lista, tarjeta);
  };

  const mover = async (tarjeta, estado) => {
    const columnaActual = tarjeta.closest(".tablero__columna");
    if (!columnaActual || columnaActual.dataset.estado === estado) return;
    if (tarjeta.dataset.moviendo) return;
    const columnaDestino = columnas.find((columna) => columna.dataset.estado === estado);
    if (!columnaDestino) return;

    const nombre = tarjeta.dataset.nombre || "";
    const listaOrigen = columnaActual.querySelector(".tablero__lista");
    const listaDestino = columnaDestino.querySelector(".tablero__lista");
    const siguiente = tarjeta.nextElementSibling;

    campoNombre.value = nombre;
    campoEstado.value = estado;
    tarjeta.dataset.moviendo = "1";
    tarjeta.setAttribute("aria-busy", "true");
    tarjeta.classList.add("tarjeta--moviendo");
    mostrarAviso("");

    insertarOrdenado(listaDestino, tarjeta);
    actualizarAlternar(tarjeta, estado);
    actualizarColumna(columnaActual);
    actualizarColumna(columnaDestino);
    destacar(tarjeta);

    try {
      const respuesta = await fetch(formularioMover.action, {
        method: "POST",
        body: new URLSearchParams({ nombre, estado }),
        headers: { "X-OkaSan-Tablero": "1" },
        credentials: "same-origin",
      });
      if (!respuesta.ok) {
        const texto = await respuesta.text();
        let detalle = "No se pudo mover la tarea.";
        try {
          detalle = JSON.parse(texto).detalle || detalle;
        } catch (_) {
          // El servidor devolvió HTML; se muestra el mensaje genérico.
        }
        throw new Error(detalle);
      }
    } catch (error) {
      if (siguiente && siguiente.parentNode === listaOrigen) {
        listaOrigen.insertBefore(tarjeta, siguiente);
      } else {
        insertarAlFinal(listaOrigen, tarjeta);
      }
      actualizarAlternar(tarjeta, columnaActual.dataset.estado);
      actualizarColumna(columnaActual);
      actualizarColumna(columnaDestino);
      destacar(tarjeta);

      if (error instanceof TypeError) {
        formularioMover.submit();
        return;
      }
      mostrarAviso(error.message);
    } finally {
      delete tarjeta.dataset.moviendo;
      tarjeta.removeAttribute("aria-busy");
      tarjeta.classList.remove("tarjeta--moviendo");
      actualizarProgreso();
    }
  };

  const resaltar = (destino) => {
    columnas.forEach((columna) => {
      columna.classList.toggle("tablero__columna--destino", columna === destino);
    });
  };

  const columnaBajo = (x, y) => {
    const elemento = document.elementFromPoint(x, y);
    return elemento?.closest?.(".tablero__columna") || null;
  };

  // En pantallas chicas el tablero se desplaza de costado y las columnas no
  // entran juntas. Si el dedo se acerca al borde, la lista se corre sola: sin
  // eso la tarjeta nunca llega a la columna de la derecha.
  const ORILLA_DE_ARRASTRE = 64;
  const PASO_DE_ARRASTRE = 14;
  const RITMO_DE_ARRASTRE = 16;

  // Con el dedo, deslizar tiene que mover el tablero. El arrastre empieza solo
  // si el dedo se queda quieto un momento sobre la tarjeta; si se mueve antes,
  // el gesto es un desliz normal y la página lo hace.
  const ESPERA_DE_ARRASTRE = 240;
  const MOVIMIENTO_PARA_SOLTAR = 10;

  const correrTablero = (x) => {
    const caja = tablero.getBoundingClientRect();
    if (x < caja.left + ORILLA_DE_ARRASTRE) tablero.scrollLeft -= PASO_DE_ARRASTRE;
    else if (x > caja.right - ORILLA_DE_ARRASTRE) tablero.scrollLeft += PASO_DE_ARRASTRE;
  };

  // Mientras dura el arrastre la página no se mueve: el tablero se corre solo
  // cuando el dedo llega al borde.
  document.addEventListener(
    "touchmove",
    (evento) => {
      if (tablero.classList.contains("tablero--arrastrando")) evento.preventDefault();
    },
    { passive: false },
  );

  tablero.querySelectorAll(".tarjeta").forEach((tarjeta) => {
    let inicio = null;
    let fantasma = null;
    let arrastrando = false;
    let orilla = null;
    let corredera = 0;
    let espera = 0;
    let listo = false;

    const limpiar = () => {
      clearInterval(corredera);
      corredera = 0;
      clearTimeout(espera);
      espera = 0;
      listo = false;
      orilla = null;
      fantasma?.remove();
      fantasma = null;
      tarjeta.classList.remove("tarjeta--origen");
      tablero.classList.remove("tablero--arrastrando");
      resaltar(null);
    };

    tarjeta.addEventListener("pointerdown", (evento) => {
      if (evento.pointerType === "mouse" && evento.button !== 0) return;
      if (tarjeta.dataset.moviendo) return;
      if (evento.target.closest("input, button, form, summary, details")) return;
      inicio = { x: evento.clientX, y: evento.clientY };
      arrastrando = false;
      // El mouse arrastra enseguida; el dedo tiene que esperar un momento para
      // que un desliz rápido siga siendo un desliz.
      listo = evento.pointerType === "mouse";
      clearTimeout(espera);
      espera = 0;
      if (!listo) {
        espera = setTimeout(() => {
          listo = true;
        }, ESPERA_DE_ARRASTRE);
      }
      tarjeta.setPointerCapture?.(evento.pointerId);
    });

    tarjeta.addEventListener("pointermove", (evento) => {
      if (!inicio) return;
      const distancia = Math.hypot(evento.clientX - inicio.x, evento.clientY - inicio.y);
      if (!listo) {
        // Se movió antes de la pausa: es un desliz para mover la página.
        if (distancia > MOVIMIENTO_PARA_SOLTAR) {
          clearTimeout(espera);
          espera = 0;
          inicio = null;
        }
        return;
      }
      if (!arrastrando && distancia < 6) return;

      if (!arrastrando) {
        arrastrando = true;
        const rect = tarjeta.getBoundingClientRect();
        fantasma = tarjeta.cloneNode(true);
        fantasma.classList.add("tarjeta--fantasma");
        fantasma.classList.remove("aparecer");
        fantasma.removeAttribute("tabindex");
        fantasma.removeAttribute("aria-label");
        fantasma.setAttribute("aria-hidden", "true");
        fantasma.style.width = `${rect.width}px`;
        document.body.appendChild(fantasma);
        tarjeta.classList.add("tarjeta--origen");
        // El imán del scroll devuelve la columna al centro y frena el
        // corrimiento automático: se apaga mientras dura el arrastre.
        tablero.classList.add("tablero--arrastrando");
      }

      fantasma.style.left = `${evento.clientX - fantasma.offsetWidth / 2}px`;
      fantasma.style.top = `${evento.clientY - 30}px`;
      resaltar(columnaBajo(evento.clientX, evento.clientY));
      // El dedo puede quedarse quieto contra el borde: el intervalo sigue
      // corriendo la lista y marca la columna que va quedando debajo, aunque
      // no lleguen más movimientos.
      orilla = { x: evento.clientX, y: evento.clientY };
      if (!corredera) {
        corredera = setInterval(() => {
          if (!orilla) return;
          correrTablero(orilla.x);
          resaltar(columnaBajo(orilla.x, orilla.y));
        }, RITMO_DE_ARRASTRE);
      }
      evento.preventDefault();
    });

    tarjeta.addEventListener("pointerup", (evento) => {
      if (!inicio) return;
      const destino = arrastrando ? columnaBajo(evento.clientX, evento.clientY) : null;
      const estado = destino?.dataset.estado;
      limpiar();
      inicio = null;
      if (arrastrando) mover(tarjeta, estado);
      arrastrando = false;
    });

    tarjeta.addEventListener("pointercancel", () => {
      limpiar();
      inicio = null;
      arrastrando = false;
    });

    // Con JS el POST de los botones no recarga la página: viaja con la
    // tarjeta. Sin JS, los formularios siguen funcionando como siempre.
    tarjeta
      .querySelectorAll(".tarjeta__alternar, .tarjeta__pasar")
      .forEach((formulario) => {
        formulario.addEventListener("submit", (evento) => {
          evento.preventDefault();
          const campo = evento.currentTarget.querySelector('input[name="estado"]');
          mover(tarjeta, campo.value);
        });
      });

    tarjeta.addEventListener("keydown", (evento) => {
      if (evento.target.closest("input, button, form, summary, details")) return;
      if (!["ArrowLeft", "ArrowRight"].includes(evento.key)) return;
      const actual = columnas.indexOf(tarjeta.closest(".tablero__columna"));
      const indice = actual + (evento.key === "ArrowRight" ? 1 : -1);
      if (indice < 0 || indice >= columnas.length) return;
      evento.preventDefault();
      mover(tarjeta, columnas[indice].dataset.estado);
    });
  });
}

// 5. Buscar y filtrar sin recargar. Las dos páginas comparten esta función:
// cada fila o tarjeta trae sus datos en atributos, cada panel muestra cuántas
// quedan a la vista y el conteo general dice "N de M".

// Sin acentos ni mayúsculas: "aná" encuentra a "Ana".
const normalizar = (texto) =>
  texto
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "");

const crearFiltro = ({
  contenedor,
  buscador,
  conteo,
  elementos,
  grupos,
  selectorElemento,
  selectorContador,
  selectorVacio,
  reglas,
  sustantivo,
}) => {
  const chips = Array.from(contenedor.querySelectorAll(".chip"));
  const botonLimpiar = contenedor.querySelector("[data-limpiar-filtros]");
  const total = elementos().length;
  let filtro = "todas";

  const coincide = (elemento) => {
    const busqueda = normalizar(buscador.value.trim());
    if (busqueda && !normalizar(elemento.dataset.buscar || "").includes(busqueda)) {
      return false;
    }
    const regla = reglas[filtro];
    return regla ? regla(elemento) : true;
  };

  const aplicarFiltro = () => {
    // Con varios equipos, los botones de arriba eligen uno y el resto se
    // esconde. El buscador y los chips tienen que respetar esa elección.
    const equipoActivo = document.body.dataset.equipo || "";
    elementos().forEach((elemento) => {
      elemento.hidden = !coincide(elemento);
    });

    grupos().forEach((grupo) => {
      const cantidad = grupo.querySelectorAll(`${selectorElemento}:not([hidden])`).length;
      const contador = grupo.querySelector(selectorContador);
      if (contador) {
        contador.textContent = String(cantidad);
        contador.setAttribute("aria-label", `${cantidad} ${sustantivo}`);
      }
      const vacio = grupo.querySelector(selectorVacio);
      if (vacio) vacio.hidden = cantidad > 0;
    });

    // El encabezado de cada equipo suma sus paneles: no queda un número viejo
    // mientras se busca.
    const filtrando = Boolean(buscador.value.trim()) || filtro !== "todas";
    const bloques = document.querySelectorAll(".grupo-equipo");
    let visibles = 0;

    if (bloques.length) {
      bloques.forEach((grupoEquipo) => {
        const delEquipo =
          !equipoActivo || grupoEquipo.dataset.grupo === equipoActivo;
        const cantidad = grupoEquipo.querySelectorAll(
          `${selectorElemento}:not([hidden])`
        ).length;
        grupoEquipo.hidden = !delEquipo || (filtrando && cantidad === 0);
        if (!grupoEquipo.hidden) visibles += cantidad;

        const contador = grupoEquipo.querySelector("[data-conteo-equipo]");
        if (!contador) return;
        const etiqueta = cantidad === 1 ? sustantivo.replace(/s$/, "") : sustantivo;
        contador.textContent = `${cantidad} ${etiqueta}`;
      });
    } else {
      elementos().forEach((elemento) => {
        if (!elemento.hidden) visibles += 1;
      });
    }

    conteo.textContent =
      visibles === total ? `${total} ${sustantivo}` : `${visibles} de ${total} ${sustantivo}`;
    // «Limpiar filtros» aparece solo cuando hay algo que limpiar.
    if (botonLimpiar) botonLimpiar.hidden = !filtrando;
  };

  buscador.addEventListener("input", aplicarFiltro);
  buscador.addEventListener("search", aplicarFiltro);

  // Los chips se prenden y se apagan con el mismo toque: no hace falta un chip
  // «Todas» que se repita con el de equipos.
  chips.forEach((chip) => {
    chip.addEventListener("click", () => {
      filtro = filtro === chip.dataset.filtro ? "todas" : chip.dataset.filtro;
      chips.forEach((otro) => {
        const activo = otro.dataset.filtro === filtro;
        otro.classList.toggle("activo", activo);
        otro.setAttribute("aria-pressed", String(activo));
      });
      aplicarFiltro();
    });
  });

  if (botonLimpiar) {
    botonLimpiar.addEventListener("click", () => {
      buscador.value = "";
      filtro = "todas";
      chips.forEach((chip) => {
        chip.classList.remove("activo");
        chip.setAttribute("aria-pressed", "false");
      });
      // Si se eligió un equipo con los botones de arriba, vuelve a «Todas».
      // Solo se toca cuando el filtro de equipos está activo en esta página:
      // si el servidor ya mostró un solo equipo, el enlace recargaría igual.
      const sinEquipo = document.querySelector("[data-filtros-equipos] [data-equipo='']");
      if (document.body.dataset.equipo && sinEquipo) sinEquipo.click();
      aplicarFiltro();
      buscador.focus();
    });
  }

  return { aplicar: aplicarFiltro };
};

const filtrosTareas = document.getElementById("filtros-tareas");

if (tablero && filtrosTareas) {
  crearFiltro({
    contenedor: filtrosTareas,
    buscador: document.getElementById("buscar-tarea"),
    conteo: document.getElementById("conteo-filtrado"),
    elementos: () => tablero.querySelectorAll(".tarjeta"),
    grupos: () => tablero.querySelectorAll(".tablero__columna"),
    selectorElemento: ".tarjeta",
    selectorContador: ".tablero__conteo",
    selectorVacio: ".tablero__vacio",
    reglas: {
      vencidas: (tarjeta) => tarjeta.dataset.vencida === "1",
      semana: (tarjeta) => tarjeta.dataset.proxima === "1",
      "sin-responsable": (tarjeta) => !tarjeta.dataset.responsable,
    },
    sustantivo: "tareas",
  });
}

const filtrosComidas = document.getElementById("filtros-comidas");

const filtroComidas = filtrosComidas
  ? crearFiltro({
    contenedor: filtrosComidas,
    buscador: document.getElementById("buscar-comida"),
    conteo: document.getElementById("conteo-comidas"),
    elementos: () => document.querySelectorAll("tr[data-buscar]"),
    grupos: () => document.querySelectorAll(".paneles-comidas .panel"),
    selectorElemento: "tr[data-buscar]",
    selectorContador: ".panel__conteo",
    selectorVacio: ".panel__vacio",
    reglas: {
      vencidas: (fila) => fila.dataset.vencida === "1",
      semana: (fila) => fila.dataset.proxima === "1",
      estimada: (fila) => fila.dataset.estimada === "1",
    },
    sustantivo: "comidas",
  })
  : null;

// 5b. Los botones de equipo eligen una heladera o un freezer sin recargar.
// Las filas ya están todas en la página; si el servidor mostró un solo
// equipo, se deja navegar como siempre.
const filtrosEquipos = document.querySelector("[data-filtros-equipos]");

if (filtrosEquipos) {
  const botones = Array.from(filtrosEquipos.querySelectorAll("[data-equipo]"));
  const bloques = document.querySelectorAll(".grupo-equipo");
  // «Todas» no tiene bloque: con todos los bloques a la vista se puede filtrar.
  const completo = bloques.length === botones.length - 1;

  const ocultarOtros = (equipo) => {
    bloques.forEach((bloque) => {
      bloque.hidden = Boolean(equipo) && bloque.dataset.grupo !== equipo;
    });
  };

  botones.forEach((boton) => {
    boton.addEventListener("click", (evento) => {
      if (!completo) return;
      if (evento.button !== 0) return;
      if (evento.metaKey || evento.ctrlKey || evento.shiftKey || evento.altKey) return;
      evento.preventDefault();

      const equipo = boton.dataset.equipo || "";
      document.body.dataset.equipo = equipo;
      botones.forEach((otro) => {
        const activo = otro === boton;
        otro.classList.toggle("activo", activo);
        if (activo) otro.setAttribute("aria-current", "page");
        else otro.removeAttribute("aria-current");
      });

      if (filtroComidas) filtroComidas.aplicar();
      else ocultarOtros(equipo);

      // La dirección recuerda el equipo elegido: recargar no vuelve a mostrar
      // todo y el enlace se puede compartir.
      const url = new URL(window.location.href);
      if (equipo) url.searchParams.set("aparato", equipo);
      else url.searchParams.delete("aparato");
      window.history.replaceState({}, "", url);
    });
  });
}

// 6. Pedir confirmación antes de quitar algo en la ventana propia de la app.
// El texto viaja en un atributo y no dentro de un `onsubmit`: un nombre con
// apóstrofos ("Ana's cuarto") cortaba el string de JavaScript y rompía el
// diálogo. El foco arranca en «Cancelar» y vuelve al botón que abrió.
const panelConfirmar = document.getElementById("confirmar-panel");
let formularioPorConfirmar = null;
let focoAlCerrarConfirmar = null;

if (panelConfirmar) {
  const textoConfirmar = panelConfirmar.querySelector("[data-confirmar-texto]");
  const aceptarConfirmar = panelConfirmar.querySelector("[data-confirmar-aceptar]");
  const botonCancelar = panelConfirmar.querySelector(
    ".formulario__acciones [data-confirmar-cancelar]",
  );

  const cerrarConfirmar = (devolverFoco = true) => {
    panelConfirmar.hidden = true;
    document.documentElement.classList.remove("ventana-abierta");
    formularioPorConfirmar = null;
    if (devolverFoco) focoAlCerrarConfirmar?.focus({ preventScroll: true });
  };

  document.querySelectorAll("form[data-confirmar]").forEach((formulario) => {
    formulario.addEventListener("submit", (evento) => {
      evento.preventDefault();
      formularioPorConfirmar = formulario;
      focoAlCerrarConfirmar = evento.submitter || document.activeElement;
      textoConfirmar.textContent = formulario.dataset.confirmar || "¿Quitarlo?";
      panelConfirmar.hidden = false;
      document.documentElement.classList.add("ventana-abierta");
      botonCancelar.focus({ preventScroll: true });
    });
  });

  panelConfirmar.querySelectorAll("[data-confirmar-cancelar]").forEach((boton) => {
    boton.addEventListener("click", () => cerrarConfirmar());
  });

  aceptarConfirmar.addEventListener("click", () => {
    const formulario = formularioPorConfirmar;
    cerrarConfirmar(false);
    formulario?.submit();
  });

  panelConfirmar.addEventListener("click", (evento) => {
    if (evento.target === panelConfirmar) cerrarConfirmar();
  });

  document.addEventListener("keydown", (evento) => {
    if (panelConfirmar.hidden) return;
    if (evento.key === "Escape") cerrarConfirmar();
    else mantenerFoco(panelConfirmar, evento);
  });
}

// 7. Panel para compartir el hogar: se cierra al tocar afuera o con Escape,
// como cualquier menú. El copiado vive justo abajo. El dictado tiene su propio
// cierre porque su ventana vive fuera del encabezado.
const panelCompartir = document.querySelector(".compartir");

if (panelCompartir) {
  document.addEventListener("click", (evento) => {
    if (panelCompartir.open && !panelCompartir.contains(evento.target)) {
      panelCompartir.open = false;
    }
  });
  document.addEventListener("keydown", (evento) => {
    if (evento.key === "Escape" && panelCompartir.open) {
      panelCompartir.open = false;
    }
  });

  // La guía del inicio vacío abre el mismo panel de la barra y deja el foco
  // en el link, listo para copiar.
  document.querySelectorAll("[data-abrir-compartir]").forEach((boton) => {
    boton.addEventListener("click", () => {
      panelCompartir.open = true;
      panelCompartir.querySelector("summary")?.focus({ preventScroll: true });
      const campo = panelCompartir.querySelector("#link-hogar");
      campo?.scrollIntoView({ block: "nearest" });
    });
  });
}

// El dictado se abre como una ventana centrada: el encabezado queda desenfocado,
// se traba el scroll de atrás y el campo se enfoca solo en computadora.
const ventanaVoz = document.querySelector(".barra-voz");
const panelVoz = document.getElementById("voz-panel");

if (ventanaVoz && panelVoz) {
  const resumenVoz = ventanaVoz.querySelector("summary");

  ventanaVoz.addEventListener("toggle", () => {
    const abierta = ventanaVoz.open;
    panelVoz.hidden = !abierta;
    document.documentElement.classList.toggle("dictando", abierta);
    if (!abierta) return;
    // El foco entra a la ventana: en computadora va al campo de texto; en el
    // celular, al botón de cerrar, así no se abre el teclado solo.
    const destino = window.matchMedia("(pointer: fine)").matches
      ? document.getElementById("voz-texto")
      : document.getElementById("voz-cerrar");
    setTimeout(() => destino?.focus({ preventScroll: true }), 80);
  });

  panelVoz.addEventListener("keydown", (evento) => mantenerFoco(panelVoz, evento));

  panelVoz.addEventListener("click", (evento) => {
    if (evento.target !== panelVoz) return;
    ventanaVoz.open = false;
    resumenVoz?.focus({ preventScroll: true });
  });

  const cerrarVoz = document.getElementById("voz-cerrar");
  if (cerrarVoz) {
    cerrarVoz.addEventListener("click", () => {
      ventanaVoz.open = false;
      if (resumenVoz) resumenVoz.focus();
    });
  }

  document.addEventListener("keydown", (evento) => {
    if (evento.key === "Escape" && ventanaVoz.open) {
      ventanaVoz.open = false;
      if (resumenVoz) resumenVoz.focus();
    }
  });
}

// La ventana de «Agregar equipo» se abre sin recargar: el formulario ya está
// en la página. Sin JavaScript, el enlace ?nuevo=1 la deja abierta igual.
const abrirEquipo = document.querySelector("[data-abrir-equipo]");
const ventanaEquipo = document.getElementById("equipo-panel");

if (abrirEquipo && ventanaEquipo) {
  const cerrarEquipo = document.getElementById("equipo-cerrar");
  const campoNombre = ventanaEquipo.querySelector("input[name='nombre']");

  const recordarEnLaUrl = (abierta) => {
    const url = new URL(window.location.href);
    if (abierta) url.searchParams.set("nuevo", "1");
    else url.searchParams.delete("nuevo");
    window.history.replaceState({}, "", url);
  };

  const mostrarVentana = () => {
    ventanaEquipo.hidden = false;
    document.documentElement.classList.add("ventana-abierta");
    recordarEnLaUrl(true);
    setTimeout(() => campoNombre?.focus({ preventScroll: true }), 80);
  };

  const ocultarVentana = () => {
    ventanaEquipo.hidden = true;
    document.documentElement.classList.remove("ventana-abierta");
    recordarEnLaUrl(false);
    abrirEquipo.focus({ preventScroll: true });
  };

  abrirEquipo.addEventListener("click", (evento) => {
    if (evento.button !== 0) return;
    if (evento.metaKey || evento.ctrlKey || evento.shiftKey || evento.altKey) return;
    evento.preventDefault();
    mostrarVentana();
  });

  if (cerrarEquipo) cerrarEquipo.addEventListener("click", ocultarVentana);

  ventanaEquipo.addEventListener("click", (evento) => {
    if (evento.target === ventanaEquipo) ocultarVentana();
  });

  ventanaEquipo.addEventListener("keydown", (evento) => mantenerFoco(ventanaEquipo, evento));

  document.addEventListener("keydown", (evento) => {
    if (evento.key === "Escape" && !ventanaEquipo.hidden) ocultarVentana();
  });

  // Si el servidor la abrió por un error del formulario, la página de atrás
  // ya nace trabada y el foco arranca en el campo.
  if (!ventanaEquipo.hidden) {
    document.documentElement.classList.add("ventana-abierta");
    if (window.matchMedia("(pointer: fine)").matches) {
      setTimeout(() => campoNombre?.focus({ preventScroll: true }), 80);
    }
  }
}

// Copiar el link del hogar. Si el navegador no da acceso al portapapeles,
// se selecciona el texto para que se pueda copiar a mano.
const botonCopiar = document.getElementById("copiar-link");
const campoLink = document.getElementById("link-hogar");

if (botonCopiar && campoLink) {
  botonCopiar.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(campoLink.value);
      botonCopiar.textContent = "¡Copiado!";
    } catch (_) {
      campoLink.focus();
      campoLink.select();
      botonCopiar.textContent = "Seleccionado: copiá con Ctrl+C";
    }
  });
}

// 7. En la bienvenida, si pegan el link completo, dejar solo el código.
// El servidor también acepta el link entero: esto es solo comodidad.
const campoCodigo = document.getElementById("codigo");
const formularioUnirse = campoCodigo?.closest("form");

if (campoCodigo && formularioUnirse?.getAttribute("action") === "/web/unirse") {
  const extraerCodigo = (texto) => {
    const limpio = texto.trim();
    const conParametro = limpio.match(/[?&]hogar=([A-Za-z0-9_-]{22})(?:[&#]|$)/);
    if (conParametro) return conParametro[1];
    return /^[A-Za-z0-9_-]{22}$/.test(limpio) ? limpio : null;
  };

  const normalizarCodigo = () => {
    const codigo = extraerCodigo(campoCodigo.value);
    if (codigo) campoCodigo.value = codigo;
  };

  // El evento `paste` ocurre antes de que el navegador actualice el valor.
  campoCodigo.addEventListener("paste", () => setTimeout(normalizarCodigo, 0));
  campoCodigo.addEventListener("blur", normalizarCodigo);
}

// 8. Deslizamiento lateral entre las áreas del hogar. La dirección se guarda
// en sessionStorage y tema.js la aplica antes del CSS de la página siguiente.
// Se mira la URL destino: así cubre la barra, los accesos del inicio y
// cualquier enlace entre áreas sin tener que marcar cada enlace.
const ORDEN_AREAS = ["inicio", "comidas", "tareas"];
const AREA_POR_RUTA = {
  "/web": "inicio",
  "/web/comidas": "comidas",
  "/web/tareas": "tareas",
};
const CLAVE_DESLIZ = "okasan-desliz";
const areaActual = document.body.dataset.area || "";
// tema.js marca este atributo cuando el navegador no anima el cambio de
// página entre documentos: ahí la salida la tenemos que animar nosotros.
const deslizEnCss = document.documentElement.dataset.sinTransicion === "1";

// Sin transición nativa, el navegador cambiaría de página en el acto. Se
// anima una salida corta y recién ahí se navega; el temporizador asegura que
// el click nunca quede sin efecto si la animación no llega a correr. Va con
// un empujón chico y no con la página entera viajando: así no queda un hueco
// vacío a la vista que parece una carga lenta.
const salirDeslizando = (evento, url, direccion) => {
  const bloques = document.querySelectorAll(".principal");
  if (reduceMotion || !bloques.length) return;

  evento.preventDefault();
  const salida = direccion === "adelante" ? "area-sale-suave-izquierda" : "area-sale-suave-derecha";
  bloques.forEach((bloque) => {
    bloque.style.animation = `${salida} 130ms ease-in both`;
  });

  let navegado = false;
  const navegar = () => {
    if (navegado) return;
    navegado = true;
    window.location.href = url;
  };
  bloques[0].addEventListener("animationend", navegar, { once: true });
  setTimeout(navegar, 170);
};

// Al volver con el botón de atrás el navegador puede restaurar la página tal
// como quedó: hay que sacarle la animación de salida que dejó el click.
window.addEventListener("pageshow", (evento) => {
  if (!evento.persisted) return;
  document.querySelectorAll(".principal").forEach((bloque) => {
    bloque.style.animation = "";
  });
});

const marcarEnlaceActivo = (ruta) => {
  document.querySelectorAll(".navegacion .enlace").forEach((enlace) => {
    const propia = new URL(enlace.href, window.location.href).pathname.replace(/\/+$/, "") || "/";
    enlace.classList.toggle("activo", propia === ruta);
  });
};

if (ORDEN_AREAS.includes(areaActual)) {
  document.querySelectorAll("a[href]").forEach((enlace) => {
    enlace.addEventListener("click", (evento) => {
      if (evento.defaultPrevented || evento.button !== 0) return;
      if (evento.metaKey || evento.ctrlKey || evento.shiftKey || evento.altKey) return;
      const destino = new URL(enlace.href, window.location.href);
      if (destino.origin !== window.location.origin) return;
      const ruta = destino.pathname.replace(/\/+$/, "") || "/";
      const hasta = ORDEN_AREAS.indexOf(AREA_POR_RUTA[ruta]);
      const desde = ORDEN_AREAS.indexOf(areaActual);
      if (hasta < 0 || hasta === desde) return;

      const direccion = hasta > desde ? "adelante" : "atras";
      // La página que sale también necesita saber el sentido: el navegador
      // anima cada lado con el CSS de su propio documento, y si el que sale
      // no lo tiene usa el fundido por defecto. Eso se veía como dos
      // animaciones encimadas y como si la sección nueva se armara sola.
      document.documentElement.dataset.desliz = direccion;
      // El botón de la barra se marca en el acto: es la señal de que el click
      // se registró mientras el navegador trae la página siguiente.
      marcarEnlaceActivo(ruta);
      try {
        sessionStorage.setItem(CLAVE_DESLIZ, direccion);
      } catch (_) {
        // Si sessionStorage está bloqueado, se usa el fundido normal.
      }
      if (deslizEnCss) salirDeslizando(evento, destino.href, direccion);
    });
  });
}

// 8b. Cambiar de área deslizando el dedo: un tirón horizontal sobre la página
// abre la sección anterior o la siguiente, igual que tocar su botón en la
// barra. Las zonas que ya se deslizan solas (tablero, paneles de comidas,
// tablas) y los campos quedan afuera para no robarles el gesto.
if (ORDEN_AREAS.includes(areaActual)) {
  const ZONA_CON_GESTO_PROPIO =
    ".tablero, .paneles-comidas, .desplazable, input, select, textarea, [contenteditable]";
  const DISTANCIA_MINIMA = 70;
  const TIEMPO_MAXIMO = 900;
  let inicioDelToque = null;

  const abrirArea = (direccion) => {
    const indice = ORDEN_AREAS.indexOf(areaActual) + (direccion === "adelante" ? 1 : -1);
    const destino = ORDEN_AREAS[indice];
    if (!destino) return;
    const enlace = Array.from(document.querySelectorAll(".navegacion .enlace")).find(
      (candidato) =>
        AREA_POR_RUTA[
          new URL(candidato.href, window.location.href).pathname.replace(/\/+$/, "") || "/"
        ] === destino,
    );
    // Se dispara el click para reusar la animación y la marca del botón.
    enlace?.click();
  };

  document.addEventListener(
    "touchstart",
    (evento) => {
      if (evento.touches.length !== 1 || evento.target.closest(ZONA_CON_GESTO_PROPIO)) {
        inicioDelToque = null;
        return;
      }
      const toque = evento.touches[0];
      inicioDelToque = { x: toque.clientX, y: toque.clientY, cuando: Date.now() };
    },
    { passive: true },
  );

  document.addEventListener(
    "touchend",
    (evento) => {
      if (!inicioDelToque) return;
      const toque = evento.changedTouches[0];
      const recorridoX = toque.clientX - inicioDelToque.x;
      const recorridoY = toque.clientY - inicioDelToque.y;
      const rapido = Date.now() - inicioDelToque.cuando < TIEMPO_MAXIMO;
      inicioDelToque = null;
      if (!rapido) return;
      if (Math.abs(recorridoX) < DISTANCIA_MINIMA) return;
      // Tiene que ser claramente horizontal: así un scroll vertical no navega.
      if (Math.abs(recorridoX) < Math.abs(recorridoY) * 1.5) return;
      abrirArea(recorridoX < 0 ? "adelante" : "atras");
    },
    { passive: true },
  );
}

// 8. Voz: dictar una frase, revisar la propuesta y confirmarla.
// Nada se guarda hasta confirmar. Si el navegador no reconoce voz, el campo de
// texto sigue funcionando igual; si no hay JavaScript, la página no cambia.
const voz = document.getElementById("voz");

if (voz) {
  const campo = document.getElementById("voz-texto");
  const micro = document.getElementById("voz-micro");
  const estado = document.getElementById("voz-estado");
  const propuestas = document.getElementById("voz-propuestas");
  const formulario = document.getElementById("voz-form");
  const onda = document.getElementById("voz-onda");
  const textoMicro = micro.querySelector(".voz__micro-texto");

  const A_MEDIO = { refrigerada: "a la heladera", congelada: "al freezer" };

  // Cada acción termina en el endpoint de siempre: la voz no tiene su propio
  // camino de escritura, así valida exactamente igual que los formularios.
  const DESTINOS = {
    agregar_comida: {
      url: "/web/comidas/nueva",
      campos: (propuesta) => ({
        nombre: propuesta.nombre,
        cantidad: String(propuesta.cantidad || 1),
        tipo: propuesta.tipo || "otro",
        medio: propuesta.medio || "refrigerada",
        fecha_vencimiento: propuesta.fecha_limite || "",
      }),
    },
    agregar_tarea: {
      url: "/web/tareas/nueva",
      campos: (propuesta) => ({
        nombre: propuesta.nombre,
        responsable: propuesta.responsable || "",
        fecha_limite: propuesta.fecha_limite || "",
      }),
    },
    mover_comida: {
      url: "/web/comidas/mover",
      campos: (propuesta) => ({
        nombre: propuesta.nombre,
        desde: propuesta.desde,
        hacia: propuesta.hacia,
      }),
    },
    marcar_hecha: {
      url: "/web/tareas/estado",
      campos: (propuesta) => ({ nombre: propuesta.nombre, estado: "hecha" }),
    },
  };

  // La fecha la pone el teléfono: el servidor corre en UTC y "mañana" a las 22
  // de Argentina ya sería otro día para él.
  const fechaLocal = () => {
    const hoy = new Date();
    const mes = String(hoy.getMonth() + 1).padStart(2, "0");
    const dia = String(hoy.getDate()).padStart(2, "0");
    return `${hoy.getFullYear()}-${mes}-${dia}`;
  };

  const fechaCorta = (fecha) => {
    if (!fecha) return "";
    return new Date(`${fecha}T00:00:00`).toLocaleDateString("es-AR", {
      day: "numeric",
      month: "short",
    });
  };

  const resumen = (propuesta) => {
    if (propuesta.accion === "agregar_comida") {
      const medio = A_MEDIO[propuesta.medio] || "a la heladera";
      const vence = propuesta.fecha_limite ? ` · vence ${fechaCorta(propuesta.fecha_limite)}` : "";
      return `Agregar ${propuesta.cantidad || 1} × ${propuesta.nombre} ${medio}${vence}`;
    }
    if (propuesta.accion === "mover_comida") {
      const destino = A_MEDIO[propuesta.hacia] || "al otro compartimiento";
      return `Mover ${propuesta.nombre} ${destino}`;
    }
    if (propuesta.accion === "marcar_hecha") {
      return `Marcar «${propuesta.nombre}» como hecha`;
    }
    const para = propuesta.responsable ? ` para ${propuesta.responsable}` : "";
    const cuando = propuesta.fecha_limite ? ` · ${fechaCorta(propuesta.fecha_limite)}` : "";
    return `Crear tarea «${propuesta.nombre}»${para}${cuando}`;
  };

  const mostrarEstado = (texto) => {
    estado.textContent = texto;
    estado.hidden = !texto;
  };

  const confirmar = (propuesta) => {
    const destino = DESTINOS[propuesta.accion];
    if (!destino) return;
    const form = document.createElement("form");
    form.method = "post";
    form.action = destino.url;
    Object.entries(destino.campos(propuesta)).forEach(([nombre, valor]) => {
      const oculto = document.createElement("input");
      oculto.type = "hidden";
      oculto.name = nombre;
      oculto.value = valor;
      form.appendChild(oculto);
    });
    document.body.appendChild(form);
    form.submit();
  };

  // Un dictado puede traer varias cosas. Confirmarlas de a una recargaría la
  // página y perdería el resto, así que se guardan todas y se recarga al final.
  const confirmarTodo = async (lista) => {
    mostrarEstado("Guardando…");
    for (const propuesta of lista) {
      const destino = DESTINOS[propuesta.accion];
      if (propuesta.descartada || !propuesta.nombre || !destino) continue;
      const respuesta = await fetch(destino.url, {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: new URLSearchParams(destino.campos(propuesta)),
      }).catch(() => null);
      if (!respuesta || !respuesta.ok) {
        mostrarEstado("No pude guardar todo. Revisá los datos y probá de nuevo.");
        return;
      }
    }
    window.location.reload();
  };

  const dibujar = (lista) => {
    propuestas.innerHTML = "";
    lista.forEach((propuesta) => {
      const tarjeta = document.createElement("article");
      tarjeta.className = "voz__propuesta";

      const titulo = document.createElement("p");
      titulo.className = "voz__resumen";
      const actualizarTitulo = () => {
        titulo.textContent = resumen(propuesta);
      };
      actualizarTitulo();

      const controles = document.createElement("div");
      controles.className = "voz__controles";

      const etiquetaNombre = document.createElement("label");
      etiquetaNombre.append("Nombre");
      const entradaNombre = document.createElement("input");
      entradaNombre.value = propuesta.nombre;
      entradaNombre.addEventListener("input", () => {
        propuesta.nombre = entradaNombre.value.trim();
        actualizarTitulo();
      });
      etiquetaNombre.appendChild(entradaNombre);
      controles.appendChild(etiquetaNombre);

      if (propuesta.accion === "agregar_comida") {
        const etiquetaMedio = document.createElement("label");
        etiquetaMedio.append("Lugar");
        const selector = document.createElement("select");
        [["refrigerada", "Heladera"], ["congelada", "Freezer"]].forEach(([valor, texto]) => {
          const opcion = document.createElement("option");
          opcion.value = valor;
          opcion.textContent = texto;
          selector.appendChild(opcion);
        });
        selector.value = propuesta.medio || "refrigerada";
        selector.addEventListener("change", () => {
          propuesta.medio = selector.value;
          actualizarTitulo();
        });
        etiquetaMedio.appendChild(selector);
        controles.appendChild(etiquetaMedio);
      }

      tarjeta.append(titulo, controles);

      if (propuesta.avisos && propuesta.avisos.length) {
        const avisos = document.createElement("ul");
        avisos.className = "voz__avisos";
        propuesta.avisos.forEach((aviso) => {
          const item = document.createElement("li");
          item.textContent = aviso;
          avisos.appendChild(item);
        });
        tarjeta.appendChild(avisos);
      }

      const acciones = document.createElement("div");
      acciones.className = "voz__acciones";

      const confirmarBoton = document.createElement("button");
      confirmarBoton.type = "button";
      confirmarBoton.className = "boton boton--chico";
      confirmarBoton.textContent = "Confirmar";
      confirmarBoton.addEventListener("click", () => {
        if (!propuesta.nombre) {
          entradaNombre.focus();
          return;
        }
        confirmar(propuesta);
      });

      const descartar = document.createElement("button");
      descartar.type = "button";
      descartar.className = "boton boton--suave boton--chico";
      descartar.textContent = "Descartar";
      descartar.addEventListener("click", () => {
        propuesta.descartada = true;
        tarjeta.remove();
      });

      acciones.append(confirmarBoton, descartar);
      tarjeta.appendChild(acciones);
      propuestas.appendChild(tarjeta);
    });

    if (lista.length > 1) {
      const todos = document.createElement("div");
      todos.className = "voz__acciones";
      const boton = document.createElement("button");
      boton.type = "button";
      boton.className = "boton voz__enviar";
      boton.textContent = `Confirmar todo (${lista.length})`;
      boton.addEventListener("click", () => confirmarTodo(lista));
      todos.appendChild(boton);
      propuestas.prepend(todos);
    }
  };

  const interpretar = async () => {
    const texto = campo.value.trim();
    if (!texto) return;
    mostrarEstado("Interpretando…");
    try {
      const respuesta = await fetch("/voz/interpretar", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ texto, hoy: fechaLocal() }),
      });
      if (!respuesta.ok) throw new Error("respuesta");
      const datos = await respuesta.json();
      if (!datos.propuestas.length) {
        propuestas.innerHTML = "";
        mostrarEstado(
          [datos.aviso, datos.detalle || "No pude interpretarlo."]
            .filter(Boolean)
            .join(" "),
        );
        return;
      }
      // El aviso de cupo agotado queda a la vista: las reglas entienden menos.
      mostrarEstado(datos.aviso || "");
      dibujar(datos.propuestas);
    } catch (_) {
      mostrarEstado("No pude consultar al servidor. Revisá la conexión.");
    }
  };

  formulario.addEventListener("submit", (evento) => {
    evento.preventDefault();
    interpretar();
  });

  // Onda de la voz: barras que laten mientras el navegador escucha. Antes se
  // abría un segundo micrófono con getUserMedia solo para mover las barras; en
  // Edge eso abortaba el dictado. Ahora es solo un dibujo y el micrófono lo usa
  // únicamente el reconocimiento.
  //
  // El navegador solo da el micrófono en una dirección segura (https o
  // localhost) y solo muestra su aviso de permiso cuando la página lo pide.
  // Sin eso, la persona ve un error y no sabe qué activar.
  const AVISO_SIN_HTTPS =
    "Esta dirección no deja usar el micrófono. Abrí OkaSan con https:// o desde localhost, en la misma computadora. Mientras tanto, escribí la frase.";
  const AVISO_DE_PERMISO =
    "El micrófono está bloqueado. Tocá el candado (o el ícono de ajustes) al lado de la dirección de arriba, poné «Micrófono» en «Permitir», recargá la página y volvé a tocar Hablar.";
  const AVISO_SIN_MICROFONO =
    "No encuentro el micrófono. Revisá que esté conectado y que no lo use otro programa.";

  const MENSAJES_DE_ERROR = {
    "not-allowed": AVISO_DE_PERMISO,
    "service-not-allowed": AVISO_DE_PERMISO,
    "audio-capture": AVISO_SIN_MICROFONO,
    network: "El dictado necesita internet. Revisá la conexión o escribí la frase.",
    "no-speech": "No te escuché. Probá otra vez o escribí la frase.",
  };

  // El navegador cierra el dictado en la primera pausa. Antes se proponía en
  // el acto y no dejaba terminar la idea. Ahora se vuelve a abrir el micrófono
  // y se espera esta pausa: si no entra nada nuevo, ahí se proponen las cosas.
  const PAUSA_MS = 2500;

  let cuadro = 0;
  let escuchando = false;
  let reinicios = 0;
  let errorGrave = false;
  let dicho = "";
  let hablo = false;
  let espera = 0;
  let reinicio = 0;

  const cancelarEspera = () => {
    clearTimeout(espera);
    espera = 0;
  };

  const apagarOnda = () => {
    cancelAnimationFrame(cuadro);
    cuadro = 0;
    onda.hidden = true;
    onda.getContext("2d").clearRect(0, 0, onda.width, onda.height);
  };

  const empezarOnda = () => {
    onda.hidden = false;
    const pincel = onda.getContext("2d");
    const densidad = Math.min(window.devicePixelRatio || 1, 2);
    const ancho = onda.clientWidth || 220;
    const alto = onda.clientHeight || 44;
    onda.width = Math.round(ancho * densidad);
    onda.height = Math.round(alto * densidad);
    pincel.setTransform(densidad, 0, 0, densidad, 0, 0);

    const color =
      getComputedStyle(document.documentElement).getPropertyValue("--primario").trim() || "#a85d43";
    const redondo = typeof pincel.roundRect === "function";
    const barras = 24;
    const paso = ancho / barras;
    const grosor = Math.max(3, paso * 0.55);
    const inicio = performance.now();

    const pintar = (ahora) => {
      const tiempo = (ahora - inicio) / 1000;
      pincel.clearRect(0, 0, ancho, alto);
      pincel.fillStyle = color;
      pincel.globalAlpha = 0.9;
      for (let i = 0; i < barras; i += 1) {
        const vaiven = reduceMotion
          ? 0.5
          : Math.sin(tiempo * 5 + i * 0.8) * 0.25 + Math.sin(tiempo * 2.3 + i) * 0.2 + 0.5;
        const altura = Math.max(3, Math.min(vaiven, 1) * alto * 0.85);
        const x = i * paso + (paso - grosor) / 2;
        const y = (alto - altura) / 2;
        pincel.beginPath();
        if (redondo) pincel.roundRect(x, y, grosor, altura, grosor / 2);
        else pincel.rect(x, y, grosor, altura);
        pincel.fill();
      }
      if (!reduceMotion) cuadro = requestAnimationFrame(pintar);
    };

    cuadro = requestAnimationFrame(pintar);
  };

  const terminarEscucha = () => {
    escuchando = false;
    micro.setAttribute("aria-pressed", "false");
    micro.classList.remove("voz__micro--activo");
    textoMicro.textContent = "Hablar";
    apagarOnda();
  };

  // Estado del permiso: «granted», «denied», «prompt» o null si el navegador
  // no sabe informarlo.
  const estadoDelMicrofono = async () => {
    if (!navigator.permissions || !navigator.permissions.query) return null;
    try {
      return (await navigator.permissions.query({ name: "microphone" })).state;
    } catch (_) {
      return null;
    }
  };

  // Pide el permiso antes de dictar y devuelve el aviso a mostrar, o null si se
  // puede hablar. El micrófono se cierra en el acto: mientras se habla lo usa
  // solo el reconocimiento.
  const pedirPermiso = async () => {
    if (!window.isSecureContext || !navigator.mediaDevices) return AVISO_SIN_HTTPS;
    const estado = await estadoDelMicrofono();
    if (estado === "denied") return AVISO_DE_PERMISO;
    if (estado === "granted") return null;
    try {
      const medios = await navigator.mediaDevices.getUserMedia({ audio: true });
      medios.getTracks().forEach((pista) => pista.stop());
      return null;
    } catch (error) {
      return error && error.name === "NotAllowedError" ? AVISO_DE_PERMISO : AVISO_SIN_MICROFONO;
    }
  };

  const Reconocimiento = window.SpeechRecognition || window.webkitSpeechRecognition;

  if (Reconocimiento) {
    micro.hidden = false;
    // Con el permiso ya negado se dice qué activar sin esperar un toque.
    estadoDelMicrofono().then((estado) => {
      if (estado === "denied") mostrarEstado(AVISO_DE_PERMISO);
    });
    const reconocedor = new Reconocimiento();
    reconocedor.lang = "es-AR";
    reconocedor.interimResults = true;
    // Se cierra con cada pausa; el evento «end» lo vuelve a abrir sin cortar
    // la frase, así la espera la decide PAUSA_MS y no el navegador.
    reconocedor.continuous = false;
    reconocedor.maxAlternatives = 1;

    // Se para el micrófono y recién ahí se proponen las cosas: el cierre del
    // reconocedor nunca interpreta por su cuenta.
    const interpretarYParar = () => {
      cancelarEspera();
      if (escuchando) {
        escuchando = false;
        try {
          reconocedor.stop();
        } catch (_) {
          // Ya estaba detenido.
        }
        terminarEscucha();
      }
      if (campo.value.trim()) interpretar();
    };

    const seguirEsperando = () => {
      cancelarEspera();
      espera = setTimeout(interpretarYParar, PAUSA_MS);
    };

    const arrancar = () => {
      try {
        reconocedor.start();
      } catch (_) {
        // «start()» falla si el reconocimiento ya estaba andando o si el
        // navegador no lo permite: se corta y se avisa.
        terminarEscucha();
        mostrarEstado("No pude abrir el micrófono. Probá otra vez o escribí la frase.");
        return false;
      }
      return true;
    };

    reconocedor.addEventListener("start", () => {
      if (escuchando)
        mostrarEstado("Te escucho. Hablá tranquilo: espero una pausa antes de proponer.");
    });

    reconocedor.addEventListener("result", (evento) => {
      let finales = "";
      let parcial = "";
      for (const resultado of evento.results) {
        if (resultado.isFinal) finales += resultado[0].transcript;
        else parcial += resultado[0].transcript;
      }
      // Lo ya dicho en sesiones anteriores se suma a lo de esta sesión.
      campo.value = `${dicho} ${finales} ${parcial}`.replace(/\s+/g, " ").trim();
      if (finales || parcial) {
        hablo = true;
        // Mientras habla, la espera se estira: todavía no terminó la idea.
        seguirEsperando();
      }
    });

    reconocedor.addEventListener("error", (evento) => {
      const codigo = evento.error || "";
      if (codigo === "aborted") return;
      // El reconocedor de Edge no siempre entiende «es-AR»: se reintenta con
      // «es-ES», que se entiende igual para dictar.
      if (
        (codigo === "language-not-supported" || codigo === "language-unavailable") &&
        reconocedor.lang !== "es-ES"
      ) {
        reconocedor.lang = "es-ES";
        errorGrave = false;
        setTimeout(() => {
          if (escuchando) arrancar();
        }, 200);
        return;
      }
      errorGrave = codigo !== "no-speech";
      if (!campo.value.trim()) {
        mostrarEstado(
          MENSAJES_DE_ERROR[codigo] || "No pude escucharte. Probá otra vez o escribí la frase.",
        );
      }
    });

    reconocedor.addEventListener("end", () => {
      if (!escuchando) return;
      if (hablo) dicho = campo.value.trim();

      if (errorGrave || (!dicho && reinicios >= 3)) {
        // Un error real o demasiados cierres seguidos: no se reintenta más.
        terminarEscucha();
        cancelarEspera();
        if (dicho) interpretar();
        return;
      }

      // El cierre es normal: se sigue escuchando y se espera la pausa. Edge a
      // veces cierra apenas empieza, así que el reintento cubre los dos casos.
      reinicios += 1;
      seguirEsperando();
      clearTimeout(reinicio);
      reinicio = setTimeout(() => {
        reinicio = 0;
        if (escuchando) arrancar();
      }, 150);
    });

    // Parar solo detiene. La interpretación sale de un único lugar: el
    // temporizador de la pausa. Antes también se interpretaba acá y la frase se
    // proponía dos veces.
    const detenerEscucha = () => {
      cancelarEspera();
      escuchando = false;
      try {
        reconocedor.stop();
      } catch (_) {
        // Ya estaba detenido.
      }
      terminarEscucha();
    };

    micro.addEventListener("click", async () => {
      if (escuchando) {
        detenerEscucha();
        return;
      }
      reinicios = 0;
      errorGrave = false;
      dicho = "";
      hablo = false;
      // Antes de dictar se pide el permiso. Si no se puede, se explica qué tocar.
      const aviso = await pedirPermiso();
      if (aviso) {
        mostrarEstado(aviso);
        return;
      }
      escuchando = true;
      micro.setAttribute("aria-pressed", "true");
      micro.classList.add("voz__micro--activo");
      textoMicro.textContent = "Escuchando…";
      mostrarEstado("Te escucho. Hablá tranquilo: espero una pausa antes de proponer.");
      if (!arrancar()) return;
      empezarOnda();
    });
  }

  // Atajos: frases ya armadas para quien no quiere escribir ni pensar.
  voz.querySelectorAll("[data-voz-ejemplo]").forEach((atajo) => {
    atajo.addEventListener("click", () => {
      campo.value = atajo.dataset.vozEjemplo || "";
      interpretar();
    });
  });
}
