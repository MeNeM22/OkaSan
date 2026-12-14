// Tema de OkaSan. Se ejecuta en el <head>, antes del CSS, para evitar el
// parpadeo inicial: respeta el sistema y guarda la elección del botón.

const CLAVE_TEMA = "okasan-tema";
const raiz = document.documentElement;

// Dirección del deslizamiento lateral entre áreas. La guarda efectos.js al
// cambiar de área y se aplica acá, antes del CSS, para que la página
// siguiente arranque con la transición correcta.
try {
  const desliz = sessionStorage.getItem("okasan-desliz");
  if (desliz === "adelante" || desliz === "atras") {
    raiz.dataset.desliz = desliz;
  }
  if (desliz) sessionStorage.removeItem("okasan-desliz");
} catch (_) {
  // Sin sessionStorage se usa el fundido normal.
}

// Firefox no anima el cambio de página entre documentos (no tiene
// `pagereveal`, que es lo que dispara `@view-transition`), así que ahí el
// deslizamiento se arma con CSS: efectos.js frena un instante la salida y la
// página nueva entra deslizando. En el resto de los navegadores lo hace el
// propio navegador y no hace falta el respaldo.
if (!("onpagereveal" in window)) {
  raiz.dataset.sinTransicion = "1";
}

function temaGuardado() {
  try {
    const guardado = localStorage.getItem(CLAVE_TEMA);
    if (guardado === "claro" || guardado === "oscuro") return guardado;
  } catch (_) {
    // localStorage puede estar bloqueado; seguimos con la preferencia del sistema.
  }
  return null;
}

function temaDelSistema() {
  return window.matchMedia("(prefers-color-scheme: dark)").matches ? "oscuro" : "claro";
}

function aplicarTema(tema, guardar) {
  raiz.dataset.tema = tema;
  if (guardar) {
    try {
      localStorage.setItem(CLAVE_TEMA, tema);
    } catch (_) {
      // Si no se puede guardar, el tema sigue funcionando en esta visita.
    }
  }
  actualizarBoton();
}

function actualizarBoton() {
  const boton = document.getElementById("boton-tema");
  if (!boton) return;
  const oscuro = raiz.dataset.tema === "oscuro";
  boton.setAttribute("aria-pressed", String(oscuro));
  boton.setAttribute("aria-label", oscuro ? "Usar tema claro" : "Usar tema oscuro");
  boton.title = oscuro ? "Usar tema claro" : "Usar tema oscuro";
  const icono = boton.querySelector(".boton-tema__icono");
  if (icono) icono.textContent = oscuro ? "☀" : "☾";
}

// Esto corre antes de que llegue el stylesheet: sin flash blanco.
raiz.dataset.tema = temaGuardado() || temaDelSistema();

document.addEventListener("DOMContentLoaded", () => {
  actualizarBoton();
  document.getElementById("boton-tema")?.addEventListener("click", () => {
    aplicarTema(raiz.dataset.tema === "oscuro" ? "claro" : "oscuro", true);
  });
});

window.matchMedia("(prefers-color-scheme: dark)").addEventListener?.("change", (evento) => {
  if (temaGuardado()) return; // Si el usuario eligió, respetamos su elección.
  aplicarTema(evento.matches ? "oscuro" : "claro", false);
});
