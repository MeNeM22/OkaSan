// Al apretar Enter dentro de un formulario, pasar al siguiente campo vacío en
// vez de enviarlo. Si ya no queda ningún campo vacío, el envío sigue igual.

const CAMPOS_EDITABLES =
  'input:not([type="hidden"]):not([disabled]), select:not([disabled]), textarea:not([disabled])';

const estaVacio = (campo) => campo.value.trim() === "";

document.addEventListener("keydown", (evento) => {
  if (evento.key !== "Enter") return;

  const campo = evento.target;
  if (campo.tagName === "BUTTON" || campo.tagName === "TEXTAREA") return;
  if (!campo.matches?.(CAMPOS_EDITABLES) || !campo.form) return;

  const siguienteVacio = Array.from(campo.form.querySelectorAll(CAMPOS_EDITABLES)).find(
    (candidato) => candidato !== campo && estaVacio(candidato),
  );

  if (!siguienteVacio) return;

  evento.preventDefault();
  siguienteVacio.focus();
});
