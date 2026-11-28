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
document.querySelectorAll(".metrica__numero").forEach((numero) => {
  const destino = Number(numero.dataset.valor || 0);
  if (reduceMotion) {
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

// 5. Tablero de tareas: arrastrar una tarjeta a otra columna.
// No usa fetch: al soltar, completa el formulario POST de siempre y el servidor
// guarda el cambio con el mismo endpoint que ya usaba el botón.
const tablero = document.querySelector(".tablero");
const formularioMover = document.getElementById("formulario-mover");

if (tablero && formularioMover) {
  const columnas = Array.from(tablero.querySelectorAll(".tablero__columna"));
  const campoNombre = formularioMover.querySelector('input[name="nombre"]');
  const campoEstado = formularioMover.querySelector('input[name="estado"]');

  const mover = (tarjeta, estado) => {
    const columnaActual = tarjeta.closest(".tablero__columna");
    if (!columnaActual || columnaActual.dataset.estado === estado) return;
    campoNombre.value = tarjeta.dataset.nombre || "";
    campoEstado.value = estado;
    formularioMover.submit();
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
