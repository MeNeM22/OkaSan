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
