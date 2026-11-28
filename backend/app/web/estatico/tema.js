// Tema de OkaSan. Se ejecuta en el <head>, antes del CSS, para evitar el
// parpadeo inicial: respeta el sistema, guarda la elección del botón y avisa
// a la escena 3D cuando el tema cambia.

const CLAVE_TEMA = "okasan-tema";
const raiz = document.documentElement;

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
  document.dispatchEvent(new CustomEvent("okasan:tema", { detail: { tema } }));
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
