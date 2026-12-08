// Efectos pequeños de OkaSan. Ninguno es necesario para entender la página:
// si el JS falla, los datos y los formularios siguen funcionando.

const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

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
  // vuelta, porque el mismo elemento viaja a la otra columna.
  const actualizarAlternar = (tarjeta, estado) => {
    const formulario = tarjeta.querySelector(".tarjeta__alternar");
    if (!formulario) return;
    const campo = formulario.querySelector('input[name="estado"]');
    const boton = formulario.querySelector("button");
    const nombre = tarjeta.dataset.nombre || "";
    const hecha = estado === "hecha";
    campo.value = hecha ? "pendiente" : "hecha";
    boton.textContent = hecha ? "↺" : "✓";
    boton.title = hecha ? "Reabrir" : "Marcar como hecha";
    boton.setAttribute(
      "aria-label",
      hecha ? `Reabrir ${nombre}` : `Marcar ${nombre} como hecha`,
    );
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

  tablero.querySelectorAll(".tarjeta").forEach((tarjeta) => {
    let inicio = null;
    let fantasma = null;
    let arrastrando = false;

    const limpiar = () => {
      fantasma?.remove();
      fantasma = null;
      tarjeta.classList.remove("tarjeta--origen");
      resaltar(null);
    };

    tarjeta.addEventListener("pointerdown", (evento) => {
      if (evento.pointerType === "mouse" && evento.button !== 0) return;
      if (tarjeta.dataset.moviendo) return;
      if (evento.target.closest("input, button, form, summary, details")) return;
      inicio = { x: evento.clientX, y: evento.clientY };
      arrastrando = false;
      tarjeta.setPointerCapture?.(evento.pointerId);
    });

    tarjeta.addEventListener("pointermove", (evento) => {
      if (!inicio) return;
      const distancia = Math.hypot(evento.clientX - inicio.x, evento.clientY - inicio.y);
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
      }

      fantasma.style.left = `${evento.clientX - fantasma.offsetWidth / 2}px`;
      fantasma.style.top = `${evento.clientY - 30}px`;
      resaltar(columnaBajo(evento.clientX, evento.clientY));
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

    // Con JS el POST del botón no recarga la página: viaja con la tarjeta.
    // Sin JS, el formulario sigue funcionando de la forma de siempre.
    tarjeta.querySelector(".tarjeta__alternar")?.addEventListener("submit", (evento) => {
      evento.preventDefault();
      const campo = evento.currentTarget.querySelector('input[name="estado"]');
      mover(tarjeta, campo.value);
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

// 5b. Buscar y filtrar el tablero sin recargar: las tarjetas ya traen sus
// datos en atributos y las columnas se recalculan solas.
const filtrosTareas = document.querySelector(".tablero-filtros");

if (tablero && filtrosTareas) {
  const buscador = document.getElementById("buscar-tarea");
  const chips = Array.from(filtrosTareas.querySelectorAll(".chip"));
  const conteo = document.getElementById("conteo-filtrado");
  const total = tablero.querySelectorAll(".tarjeta").length;
  let filtro = "todas";

  // Sin acentos ni mayúsculas: "aná" encuentra a "Ana".
  const normalizar = (texto) =>
    texto
      .toLowerCase()
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "");

  const coincide = (tarjeta) => {
    const busqueda = normalizar(buscador.value.trim());
    if (busqueda && !normalizar(tarjeta.dataset.buscar || "").includes(busqueda)) {
      return false;
    }
    if (filtro === "vencidas") return tarjeta.dataset.vencida === "1";
    if (filtro === "semana") return tarjeta.dataset.proxima === "1";
    if (filtro === "sin-responsable") return !tarjeta.dataset.responsable;
    return true;
  };

  const aplicarFiltro = () => {
    let visibles = 0;
    tablero.querySelectorAll(".tarjeta").forEach((tarjeta) => {
      tarjeta.hidden = !coincide(tarjeta);
      if (!tarjeta.hidden) visibles += 1;
    });

    tablero.querySelectorAll(".tablero__columna").forEach((columna) => {
      const cantidad = columna.querySelectorAll(".tarjeta:not([hidden])").length;
      const contador = columna.querySelector(".tablero__conteo");
      contador.textContent = String(cantidad);
      contador.setAttribute("aria-label", `${cantidad} tareas`);
      const vacio = columna.querySelector(".tablero__vacio");
      if (vacio) vacio.hidden = cantidad > 0;
    });

    conteo.textContent =
      visibles === total ? `${total} tareas` : `${visibles} de ${total} tareas`;
  };

  buscador.addEventListener("input", aplicarFiltro);
  buscador.addEventListener("search", aplicarFiltro);

  chips.forEach((chip) => {
    chip.addEventListener("click", () => {
      filtro = chip.dataset.filtro;
      chips.forEach((otro) => {
        const activo = otro === chip;
        otro.classList.toggle("activo", activo);
        otro.setAttribute("aria-pressed", String(activo));
      });
      aplicarFiltro();
    });
  });
}

// 6. Pedir confirmación antes de quitar algo. El texto viaja en un atributo
// y no dentro de un `onsubmit`: un nombre con apóstrofos ("Ana's cuarto")
// cortaba el string de JavaScript y rompía el diálogo.
document.querySelectorAll("form[data-confirmar]").forEach((formulario) => {
  formulario.addEventListener("submit", (evento) => {
    if (!window.confirm(formulario.dataset.confirmar)) evento.preventDefault();
  });
});

// 7. Panel para compartir el hogar: se cierra al tocar afuera o con Escape,
// como cualquier menú. El copiado vive justo abajo.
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
