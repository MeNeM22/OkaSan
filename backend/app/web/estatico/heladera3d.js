// Heladera 3D de OkaSan con secuencia cinematográfica.
// Al hacer clic en una puerta: la cámara se alinea, la puerta se abre con
// la luz interior encendida y la lista del compartimiento aparece dentro de
// la heladera. Después crece hasta ocupar la vista, sin fundidos ni cortes.

import * as THREE from "/web/estatico/vendor/three.module.js";

const contenedor = document.querySelector("[data-heladera-3d]");
const lienzo = contenedor?.querySelector(".escena3d__lienzo");
const aviso = contenedor?.querySelector(".escena3d__aviso");
const experiencia = document.querySelector("[data-experiencia-comidas]");

const ESPERA_SALIDA_MS = 320;

// Duraciones de la secuencia cinematográfica (ms).
const DURACION_ALINEAR_MS = 420;
const DURACION_ABRIR_MS = 520;
const DURACION_ACERCAR_MS = 700;
const DURACION_PORTAL_ESPERA_MS = 240;
const DURACION_PORTAL_MS = 820;

// Aire alrededor del compartimiento para que la cámara no recorte la escena.
const MARGEN_APERTURA = 1.12;
const DISTANCIA_MINIMA_APERTURA = 3.6;

const LUZ_INTERIOR_ABIERTA = 1.8;
const ALTURA_LUZ_CERRADA = 2.1;
const ALTURA_LUZ_FREEZER = 3.9;
const ALTURA_LUZ_HELADERA = 1.7;

const limitar01 = (valor) => Math.min(1, Math.max(0, valor));
const easeInOutCubic = (t) =>
  t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
const easeOutCubic = (t) => 1 - Math.pow(1 - t, 3);
const easeOutBack = (t) => {
  const c1 = 1.15;
  const c3 = c1 + 1;
  return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2);
};

const MEDIDAS = {
  ancho: 2.4,
  alto: 4.6,
  profundidad: 1.8,
  grosor: 0.1,
  altoPuertaFreezer: 1.15,
  altoPuertaHeladera: 2.9,
  separacionPuertas: 0.1,
  profundidadPuerta: 0.14,
  radioPuerta: 0.08,
  margenSuperior: 0.225,
  centroHeladera: 2.2,
};

const PALETAS = {
  claro: {
    cuerpo: 0xe7ded0,
    puertaHeladera: 0xf4eee4,
    puertaFreezer: 0xdfe8e2,
    interior: 0xf2e9dc,
    manija: 0x6f5a45,
    bisagra: 0x8c7b67,
    pata: 0x5f5144,
    etiqueta: "#8a7761",
    luzInterior: 0xffd9a8,
    cielo: 0xfff8ec,
    suelo: 0x8a7562,
    principal: 0xfff1dd,
    relleno: 0xd7e4f2,
    calida: 0xffd9a8,
    exposicion: 1.1,
  },
  oscuro: {
    cuerpo: 0x403a33,
    puertaHeladera: 0x5b5146,
    puertaFreezer: 0x44525a,
    interior: 0x2f2a24,
    manija: 0xd2c0a6,
    bisagra: 0xa7937b,
    pata: 0x211d19,
    etiqueta: "#e0d1bd",
    luzInterior: 0xffc98d,
    cielo: 0x9fb4c8,
    suelo: 0x2a241f,
    principal: 0xffd9b0,
    relleno: 0x809fbd,
    calida: 0xffc98d,
    exposicion: 1.25,
  },
};

const paletaActual = () =>
  PALETAS[document.documentElement.dataset.tema === "oscuro" ? "oscuro" : "claro"];

if (contenedor && lienzo) {
  iniciarHeladera();
}

function iniciarHeladera() {
  const movimientoReducido = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const cajaLienzo = lienzo.parentElement;
  const rutaComidas = window.location.pathname;
  const tituloDocumentoPortada = document.title;
  const destinoHeladera = contenedor.dataset.urlHeladera || "/web/comidas?medio=refrigerada";
  const destinoFreezer = contenedor.dataset.urlFreezer || "/web/comidas?medio=congelada";

  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ canvas: lienzo, antialias: true, alpha: true });
  } catch {
    mostrarAvisoSinWebgl();
    return;
  }

  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.1;

  const escena = new THREE.Scene();
  const camara = new THREE.PerspectiveCamera(32, 1, 0.1, 100);
  const posicionBaseCamara = new THREE.Vector3();

  const luzAmbiente = new THREE.HemisphereLight(paletaActual().cielo, paletaActual().suelo, 2.1);
  escena.add(luzAmbiente);

  const luzPrincipal = new THREE.DirectionalLight(paletaActual().principal, 2.8);
  luzPrincipal.position.set(5, 8, 6);
  luzPrincipal.castShadow = true;
  luzPrincipal.shadow.mapSize.set(1024, 1024);
  luzPrincipal.shadow.camera.near = 1;
  luzPrincipal.shadow.camera.far = 30;
  luzPrincipal.shadow.camera.left = -9;
  luzPrincipal.shadow.camera.right = 9;
  luzPrincipal.shadow.camera.top = 10;
  luzPrincipal.shadow.camera.bottom = -4;
  escena.add(luzPrincipal);

  const luzRelleno = new THREE.DirectionalLight(paletaActual().relleno, 1.1);
  luzRelleno.position.set(-6, 4, 4);
  escena.add(luzRelleno);

  const luzCalida = new THREE.PointLight(paletaActual().calida, 0.7, 12);
  luzCalida.position.set(0, 2.2, 4);
  escena.add(luzCalida);

  // Sombra de contacto suave.
  const sombraContacto = new THREE.Mesh(
    new THREE.PlaneGeometry(5.2, 3.6),
    new THREE.MeshBasicMaterial({
      map: crearTexturaSombra(),
      transparent: true,
      depthWrite: false,
    }),
  );
  sombraContacto.rotation.x = -Math.PI / 2;
  sombraContacto.position.y = 0.005;
  escena.add(sombraContacto);

  const materialCuerpo = new THREE.MeshStandardMaterial({
    color: paletaActual().cuerpo,
    roughness: 0.72,
    metalness: 0.04,
  });
  const materialPuertaHeladera = new THREE.MeshStandardMaterial({
    color: paletaActual().puertaHeladera,
    roughness: 0.55,
    metalness: 0.02,
  });
  const materialPuertaFreezer = new THREE.MeshStandardMaterial({
    color: paletaActual().puertaFreezer,
    roughness: 0.5,
    metalness: 0.03,
  });
  const materialInterior = new THREE.MeshStandardMaterial({
    color: paletaActual().interior,
    roughness: 0.9,
  });
  const materialManija = new THREE.MeshStandardMaterial({
    color: paletaActual().manija,
    roughness: 0.32,
    metalness: 0.7,
  });
  const materialBisagra = new THREE.MeshStandardMaterial({
    color: paletaActual().bisagra,
    roughness: 0.35,
    metalness: 0.65,
  });
  const materialPata = new THREE.MeshStandardMaterial({
    color: paletaActual().pata,
    roughness: 0.7,
  });

  const heladera = new THREE.Group();
  escena.add(heladera);

  const objetosClickables = [];
  const etiquetas = [];
  const zonas = [];

  agregarCuerpo();
  agregarInterior();

  crearPuerta({
    alto: MEDIDAS.altoPuertaFreezer,
    centroY:
      MEDIDAS.alto -
      MEDIDAS.margenSuperior -
      MEDIDAS.altoPuertaFreezer / 2,
    material: materialPuertaFreezer,
    texto: "FREEZER",
    medio: "congelada",
    destino: destinoFreezer,
    apertura: -0.14,
    aperturaAbierta: -1.8, // abre hacia el frente, casi 103°
  });
  crearPuerta({
    alto: MEDIDAS.altoPuertaHeladera,
    centroY:
      MEDIDAS.margenSuperior +
      MEDIDAS.altoPuertaHeladera / 2,
    material: materialPuertaHeladera,
    texto: "HELADERA",
    medio: "refrigerada",
    destino: destinoHeladera,
    apertura: -0.12,
    aperturaAbierta: -1.8, // abre hacia el frente, casi 103°
  });

  const luzInterior = new THREE.PointLight(paletaActual().luzInterior, 0, 5);
  luzInterior.position.set(0, 2.1, 0.2);
  heladera.add(luzInterior);

  aplicarPaleta(document.documentElement.dataset.tema);
  document.addEventListener("okasan:tema", (evento) => aplicarPaleta(evento.detail.tema));

  const raycaster = new THREE.Raycaster();
  const puntero = new THREE.Vector2();
  let zonaActiva = null;
  let navegando = false;
  let punteroX = 0;
  let punteroY = 0;
  let temporizadorVuelta = 0;
  let temporizadorNavegando = 0;
  let temporizadorPortal = 0;
  let portalActivo = null;
  let portalPendiente = null;
  let ultimoFrame = performance.now();
  // Estado de la secuencia cinematográfica coordinada.
  const animacion = {
    etapa: 0, // 1=alinear, 2=abrir, 3=acercar, 4=portal, 0=inactiva
    tiempoInicio: 0,
    zonaSeleccionada: null,
    camaraInicio: new THREE.Vector3(),
    camaraObjetivo: new THREE.Vector3(),
    miradaInicio: new THREE.Vector3(0, MEDIDAS.centroHeladera, 0),
    miradaObjetivo: new THREE.Vector3(0, MEDIDAS.centroHeladera, 0),
    rotacionInicio: 0,
    luzInicio: 0,
  };

  ajustarCamara();
  renderer.setAnimationLoop(animar);

  if (window.ResizeObserver) {
    new ResizeObserver(ajustarCamara).observe(cajaLienzo);
  } else {
    window.addEventListener("resize", ajustarCamara);
  }

  lienzo.addEventListener("pointermove", (evento) => {
    const rect = lienzo.getBoundingClientRect();
    punteroX = ((evento.clientX - rect.left) / rect.width) * 2 - 1;
    punteroY = -((evento.clientY - rect.top) / rect.height) * 2 + 1;
    activarZona(zonaEnEvento(evento));
  });

  lienzo.addEventListener("pointerleave", () => {
    activarZona(null);
    punteroX = 0;
    punteroY = 0;
  });

  lienzo.addEventListener("click", (evento) => {
    const zona = zonaActiva || zonaEnEvento(evento);
    if (!zona || navegando) return;
    abrirMedio(zona);
  });

  function animacionReiniciar(zona) {
    animacion.etapa = 1;
    animacion.tiempoInicio = performance.now();
    animacion.zonaSeleccionada = zona;
    animacion.rotacionInicio = zona.grupo.rotation.y;
    animacion.luzInicio = luzInterior.intensity;

    // Etapa 1: encuadre casi frontal, un poco más cerca que la portada.
    const escala = cajaLienzo.clientWidth < 640 ? 1.38 : 1;
    animacion.camaraInicio.copy(camara.position);
    animacion.camaraObjetivo.set(1.7 * escala, 3.0, 8.2 * escala);
    animacion.miradaInicio.set(0, MEDIDAS.centroHeladera, 0);
    animacion.miradaObjetivo.set(0, MEDIDAS.centroHeladera, 0);

    zonas.forEach((z) => {
      z.hover = false;
    });

    cancelarTimersViejos();
  }

  function cancelarTimersViejos() {
    window.clearTimeout(temporizadorVuelta);
    window.clearTimeout(temporizadorNavegando);
    window.clearTimeout(temporizadorPortal);
    temporizadorVuelta = 0;
    temporizadorNavegando = 0;
    temporizadorPortal = 0;
  }

  function abrirMedio(zona) {
    const vista = document.querySelector(`[data-vista-medio="${zona.medio}"]`);
    if (!vista) {
      irA(zona.destino);
      return;
    }

    // Si ya estamos navegando, ignora el clic nuevo
    if (navegando) return;

    navegando = true;
    contenedor.classList.remove("aparecer");
    contenedor.classList.add("portada-heladera--secuencia");
    animacionReiniciar(zona);

    // Marcar todas las zonas como no-hover antes de empezar
    zonas.forEach((candidata) => {
      candidata.hover = candidata === zona;
    });

    // Si movimiento reducido, saltar directamente al mostrarVista
    if (movimientoReducido) {
      mostrarVista(zona.medio, { actualizarHistorial: true });
      navegando = false;
      return;
    }

    // Red de seguridad: si la secuencia se tranca, liberar navegando.
    // El reset normal ocurre al terminar la etapa 4.
    window.clearTimeout(temporizadorNavegando);
    temporizadorNavegando = window.setTimeout(() => {
      navegando = false;
      temporizadorNavegando = 0;
    }, 4000);
  }

  function cancelarTransiciones() {
    cancelarTimersViejos();
    portalPendiente = null;
    luzInterior.intensity = 0;
    luzInterior.position.y = ALTURA_LUZ_CERRADA;
    contenedor.classList.remove("portada-heladera--volviendo");
    contenedor.classList.remove("portada-heladera--secuencia");
    zonas.forEach((z) => {
      z.grupo.rotation.y = 0;
    });
  }

  function irA(destino) {
    if (movimientoReducido) {
      window.location.href = destino;
      return;
    }
    contenedor.classList.add("portada-heladera--saliendo");
    window.setTimeout(() => {
      window.location.href = destino;
    }, ESPERA_SALIDA_MS);
  }

  function mostrarVista(medio, { actualizarHistorial }) {
    limpiarPortal();

    const vista = document.querySelector(`[data-vista-medio="${medio}"]`);
    if (!vista || !vista.hidden) return;

    navegando = true;

    document.querySelectorAll("[data-vista-medio]").forEach((candidata) => {
      candidata.hidden = candidata !== vista;
      candidata.classList.remove("vista-comidas--entrando");
    });
    vista.hidden = false;
    vista.classList.add("vista-comidas--entrando");

    const alturaPortada = contenedor.hidden ? 0 : contenedor.offsetHeight;
    if (alturaPortada) {
      experiencia.style.minHeight = `${Math.max(vista.offsetHeight, alturaPortada)}px`;
    }

    cancelarTransiciones();
    animacion.etapa = 0;
    contenedor.hidden = true;
    renderer.setAnimationLoop(null);
    document.title = vista.dataset.tituloDocumento || document.title;
    if (actualizarHistorial) {
      history.pushState({ medio }, "", `${rutaComidas}?medio=${medio}`);
    }
    enfocarTitulo(vista);
    window.scrollTo({ top: 0, behavior: "auto" });
    navegando = false;
  }

  function medirVista(vista) {
    const estiloOriginal = vista.getAttribute("style");
    const estabaOculta = vista.hidden;
    vista.hidden = false;
    vista.style.position = "absolute";
    vista.style.top = "0";
    vista.style.left = "0";
    vista.style.width = "100%";
    vista.style.visibility = "hidden";
    vista.style.pointerEvents = "none";
    const medidas = {
      ancho: experiencia.clientWidth,
      alto: vista.offsetHeight || experiencia.clientHeight,
    };
    if (estiloOriginal === null) {
      vista.removeAttribute("style");
    } else {
      vista.setAttribute("style", estiloOriginal);
    }
    vista.hidden = estabaOculta;
    return medidas;
  }

  function rectoApertura(zona) {
    const esFreezer = zona.medio === "congelada";
    const y0 = esFreezer
      ? MEDIDAS.alto - MEDIDAS.margenSuperior - MEDIDAS.altoPuertaFreezer
      : MEDIDAS.margenSuperior;
    const y1 = esFreezer
      ? MEDIDAS.alto - MEDIDAS.margenSuperior
      : MEDIDAS.margenSuperior + MEDIDAS.altoPuertaHeladera;
    const x0 = -MEDIDAS.ancho / 2 + MEDIDAS.grosor;
    const x1 = MEDIDAS.ancho / 2 - MEDIDAS.grosor;
    const z = MEDIDAS.profundidad / 2;

    camara.updateMatrixWorld();
    camara.matrixWorldInverse.copy(camara.matrixWorld).invert();

    const puntos = [
      [x0, y0],
      [x1, y0],
      [x0, y1],
      [x1, y1],
    ].map(([x, y]) => new THREE.Vector3(x, y, z).project(camara));

    const rectLienzo = lienzo.getBoundingClientRect();
    const rectExperiencia = experiencia.getBoundingClientRect();
    const xs = puntos.map((punto) => (punto.x * 0.5 + 0.5) * rectLienzo.width);
    const ys = puntos.map((punto) => (-punto.y * 0.5 + 0.5) * rectLienzo.height);
    const margen = 6;

    let izquierda = Math.min(...xs) + margen;
    let derecha = Math.max(...xs) - margen;
    let arriba = Math.min(...ys) + margen;
    let abajo = Math.max(...ys) - margen;

    izquierda = Math.max(0, Math.min(rectLienzo.width, izquierda));
    derecha = Math.max(0, Math.min(rectLienzo.width, derecha));
    arriba = Math.max(0, Math.min(rectLienzo.height, arriba));
    abajo = Math.max(0, Math.min(rectLienzo.height, abajo));

    return {
      left: izquierda + rectLienzo.left - rectExperiencia.left,
      top: arriba + rectLienzo.top - rectExperiencia.top,
      width: Math.max(40, derecha - izquierda),
      height: Math.max(40, abajo - arriba),
    };
  }

  function iniciarPortal(zona) {
    if (movimientoReducido) {
      mostrarVista(zona.medio, { actualizarHistorial: true });
      return;
    }

    const vista = document.querySelector(`[data-vista-medio="${zona.medio}"]`);
    if (!vista || !vista.hidden) {
      mostrarVista(zona.medio, { actualizarHistorial: true });
      return;
    }

    const apertura = rectoApertura(zona);
    const medidas = medirVista(vista);
    const final = {
      left: 0,
      top: 0,
      width: medidas.ancho,
      height: medidas.alto,
    };

    // El portal tiene que cubrir toda la experiencia para que, al final,
    // también tape la base del mueble y no quede un salto al retirarlo.
    const altoPortal = experiencia.clientHeight || final.height;

    const padre = vista.parentNode;
    const siguiente = vista.nextSibling;
    const estiloOriginal = vista.getAttribute("style");

    document.querySelectorAll("[data-vista-medio]").forEach((candidata) => {
      if (candidata !== vista) {
        candidata.hidden = true;
        candidata.classList.remove("vista-comidas--entrando");
      }
    });

    vista.hidden = false;
    vista.classList.remove("vista-comidas--entrando");
    vista.classList.add("vista-comidas--asentada");
    vista.style.position = "absolute";
    vista.style.top = "0";
    vista.style.left = "0";
    vista.style.width = `${final.width}px`;
    vista.style.margin = "0";
    vista.style.transformOrigin = "0 0";
    vista.style.transition = "none";
    vista.style.willChange = "transform";

    const portal = document.createElement("div");
    portal.className = "portal-comidas";
    portal.setAttribute("aria-hidden", "true");
    portal.inert = true;
    portal.style.left = `${final.left}px`;
    portal.style.top = `${final.top}px`;
    portal.style.width = `${final.width}px`;
    portal.style.height = `${altoPortal}px`;

    portal.appendChild(vista);
    experiencia.appendChild(portal);

    // Reservar el alto de la portada para que el pie no salte al terminar.
    experiencia.style.minHeight = `${Math.max(final.height, contenedor.offsetHeight)}px`;

    const relLeft = Math.max(0, apertura.left - final.left);
    const relTop = Math.max(0, apertura.top - final.top);
    const relRight = Math.max(
      0,
      final.width - (apertura.left - final.left + apertura.width),
    );
    const relBottom = Math.max(
      0,
      altoPortal - (apertura.top - final.top + apertura.height),
    );
    const anchoApertura = Math.max(1, final.width - relLeft - relRight);
    const altoApertura = Math.max(1, altoPortal - relTop - relBottom);

    // La lista entra a escala real, anclada al borde superior izquierdo de la
    // boca: la boca es una ventana y, al abrirse, va revelando el resto de la
    // vista. Así el texto se lee desde el primer frame y no parece una
    // miniatura pegada dentro del mueble.
    portal.style.clipPath = `inset(${relTop}px ${relRight}px ${relBottom}px ${relLeft}px)`;
    vista.style.transform = `translate(${relLeft}px, ${relTop}px)`;

    // Forzar el estado inicial antes de mostrar la lista dentro del portal.
    portal.offsetWidth;
    vista.offsetWidth;

    portalActivo = { vista, padre, siguiente, estiloOriginal, portal };
    portalPendiente = null;
    renderer.setAnimationLoop(null);

    const curva = "cubic-bezier(0.22, 1, 0.36, 1)";
    const expandir = () => {
      if (!portalActivo) return;
      portal.style.transition = `clip-path ${DURACION_PORTAL_MS}ms ${curva}`;
      vista.style.transition = `transform ${DURACION_PORTAL_MS}ms ${curva}`;
      portal.style.clipPath = "inset(0px)";
      vista.style.transform = "translate(0px, 0px)";
      temporizadorPortal = window.setTimeout(
        () => finalizarPortal(zona),
        DURACION_PORTAL_MS + 120,
      );
    };

    // Una pausa breve para que se lea la lista dentro del compartimiento
    // antes de que empiece a crecer.
    temporizadorPortal = window.setTimeout(expandir, DURACION_PORTAL_ESPERA_MS);
    portal.addEventListener(
      "transitionend",
      (evento) => {
        if (evento.target === portal && evento.propertyName === "clip-path") {
          window.clearTimeout(temporizadorPortal);
          temporizadorPortal = 0;
          finalizarPortal(zona);
        }
      },
      { once: true },
    );
  }

  function finalizarPortal(zona) {
    if (!portalActivo) return;

    const { vista, padre, siguiente, estiloOriginal, portal } = portalActivo;
    portalActivo = null;
    window.clearTimeout(temporizadorPortal);
    temporizadorPortal = 0;

    portal.remove();
    if (estiloOriginal === null) {
      vista.removeAttribute("style");
    } else {
      vista.setAttribute("style", estiloOriginal);
    }
    vista.hidden = false;
    if (siguiente && siguiente.parentNode === padre) {
      padre.insertBefore(vista, siguiente);
    } else {
      padre.appendChild(vista);
    }

    contenedor.hidden = true;
    cancelarTransiciones();
    animacion.etapa = 0;
    animacion.zonaSeleccionada = null;
    renderer.setAnimationLoop(null);
    navegando = false;

    document.title = vista.dataset.tituloDocumento || document.title;
    history.pushState(
      { medio: zona.medio },
      "",
      `${rutaComidas}?medio=${zona.medio}`,
    );
    enfocarTitulo(vista);
    window.scrollTo({ top: 0, behavior: "auto" });
  }

  function limpiarPortal() {
    window.clearTimeout(temporizadorPortal);
    temporizadorPortal = 0;
    if (!portalActivo) return;

    const { vista, padre, siguiente, estiloOriginal, portal } = portalActivo;
    portalActivo = null;
    portal.remove();
    if (estiloOriginal === null) {
      vista.removeAttribute("style");
    } else {
      vista.setAttribute("style", estiloOriginal);
    }
    vista.classList.remove("vista-comidas--asentada");
    vista.hidden = true;
    if (siguiente && siguiente.parentNode === padre) {
      padre.insertBefore(vista, siguiente);
    } else {
      padre.appendChild(vista);
    }
    experiencia.style.minHeight = "";
  }

  function mostrarPortada({ actualizarHistorial }) {
    limpiarPortal();
    experiencia.style.minHeight = "";
    cancelarTransiciones();
    document.querySelectorAll("[data-vista-medio]").forEach((vista) => {
      vista.hidden = true;
      vista.classList.remove("vista-comidas--entrando");
    });
    contenedor.hidden = false;
    contenedor.classList.remove("portada-heladera--saliendo");
    contenedor.classList.add("portada-heladera--volviendo");
    animacion.etapa = 0;
    animacion.zonaSeleccionada = null;
    navegando = false;
    ajustarCamara();
    punteroX = 0;
    punteroY = 0;
    ultimoFrame = performance.now();
    renderer.setAnimationLoop(animar);
    renderer.render(escena, camara);
    temporizadorVuelta = window.setTimeout(() => {
      contenedor.classList.remove("portada-heladera--volviendo");
      temporizadorVuelta = 0;
    }, 450);
    zonas.forEach((zona) => {
      zona.hover = false;
    });
    zonaActiva = null;
    lienzo.style.cursor = "grab";
    document.title = tituloDocumentoPortada;
    const tituloPortada = document.querySelector("[data-titulo-portada]");
    if (tituloPortada) tituloPortada.focus({ preventScroll: true });
    if (actualizarHistorial) {
      history.pushState({}, "", rutaComidas);
    }
    window.scrollTo({ top: 0, behavior: "auto" });
  }

  function enfocarTitulo(vista) {
    const titulo = vista.querySelector("[data-titulo-vista]");
    if (titulo) titulo.focus({ preventScroll: true });
  }

  document.querySelectorAll("[data-volver-portada]").forEach((enlace) => {
    enlace.addEventListener("click", (evento) => {
      evento.preventDefault();
      mostrarPortada({ actualizarHistorial: true });
    });
  });

  document.querySelectorAll("[data-abrir-medio]").forEach((enlace) => {
    enlace.addEventListener("click", (evento) => {
      evento.preventDefault();
      const zona = zonas.find((candidata) => candidata.medio === enlace.dataset.abrirMedio);
      if (!zona) return;
      abrirMedio(zona);
    });
  });

  document.querySelectorAll("[data-cambiar-medio]").forEach((enlace) => {
    enlace.addEventListener("click", (evento) => {
      evento.preventDefault();
      mostrarVista(enlace.dataset.cambiarMedio, { actualizarHistorial: true });
    });
  });

  window.addEventListener("popstate", () => {
    const medio = new URLSearchParams(window.location.search).get("medio");
    if (medio) {
      mostrarVista(medio, { actualizarHistorial: false });
    } else {
      mostrarPortada({ actualizarHistorial: false });
    }
  });

  lienzo.addEventListener("webglcontextlost", (evento) => {
    evento.preventDefault();
    renderer.setAnimationLoop(null);
    mostrarAvisoSinWebgl();
  });

  function crearTexturaSombra() {
    const canvas = document.createElement("canvas");
    canvas.width = 256;
    canvas.height = 256;
    const contexto = canvas.getContext("2d");
    const degradado = contexto.createRadialGradient(128, 128, 8, 128, 128, 124);
    degradado.addColorStop(0, "rgba(58, 47, 38, 0.3)");
    degradado.addColorStop(0.5, "rgba(58, 47, 38, 0.14)");
    degradado.addColorStop(1, "rgba(58, 47, 38, 0)");
    contexto.fillStyle = degradado;
    contexto.fillRect(0, 0, canvas.width, canvas.height);
    const textura = new THREE.CanvasTexture(canvas);
    textura.colorSpace = THREE.SRGBColorSpace;
    return textura;
  }

  function agregarCuerpo() {
    const { ancho, alto, profundidad, grosor } = MEDIDAS;

    agregarCaja(ancho, alto, grosor, materialCuerpo, 0, alto / 2, -profundidad / 2 + grosor / 2);
    agregarCaja(grosor, alto, profundidad, materialCuerpo, -ancho / 2 + grosor / 2, alto / 2, 0);
    agregarCaja(grosor, alto, profundidad, materialCuerpo, ancho / 2 - grosor / 2, alto / 2, 0);
    agregarCaja(ancho, grosor, profundidad, materialCuerpo, 0, alto - grosor / 2, 0);
    agregarCaja(ancho, grosor, profundidad, materialCuerpo, 0, grosor / 2, 0);

    const separacion =
      MEDIDAS.margenSuperior +
      MEDIDAS.altoPuertaHeladera +
      MEDIDAS.separacionPuertas / 2;
    agregarCaja(ancho - grosor * 2, 0.12, 0.2, materialCuerpo, 0, separacion, profundidad / 2 - 0.1);

    const fondoMarco = profundidad / 2 - 0.1;
    agregarCaja(ancho, 0.24, 0.12, materialCuerpo, 0, alto - 0.12, fondoMarco);
    agregarCaja(ancho, 0.24, 0.12, materialCuerpo, 0, 0.12, fondoMarco);
    agregarCaja(0.16, alto, 0.12, materialCuerpo, -ancho / 2 + 0.08, alto / 2, fondoMarco);
    agregarCaja(0.16, alto, 0.12, materialCuerpo, ancho / 2 - 0.08, alto / 2, fondoMarco);

    [-1, 1].forEach((sentidoX) => {
      [-1, 1].forEach((sentidoZ) => {
        const pata = new THREE.Mesh(
          new THREE.CylinderGeometry(0.055, 0.055, 0.1, 12),
          materialPata,
        );
        pata.position.set(sentidoX * 0.85, 0.05, sentidoZ * 0.55);
        pata.castShadow = true;
        heladera.add(pata);
      });
    });
  }

  function agregarInterior() {
    const { ancho, alto, profundidad, grosor } = MEDIDAS;

    // Interior vacío: solo el fondo. Sin estantes ni objetos, la lista puede
    // aparecer dentro del compartimiento sin que nada interrumpa la lectura.
    agregarCaja(
      ancho - grosor * 2,
      alto - grosor * 2,
      0.02,
      materialInterior,
      0,
      alto / 2,
      -profundidad / 2 + grosor + 0.01,
    );
  }

  function agregarCaja(ancho, alto, profundidad, material, x, y, z) {
    const malla = new THREE.Mesh(new THREE.BoxGeometry(ancho, alto, profundidad), material);
    malla.position.set(x, y, z);
    malla.castShadow = true;
    malla.receiveShadow = true;
    heladera.add(malla);
    return malla;
  }

  function crearPuerta({
    alto,
    centroY,
    material,
    texto,
    medio,
    destino,
    apertura,
    aperturaAbierta,
  }) {
    const anchoPuerta = MEDIDAS.ancho - 0.16;
    const grupo = new THREE.Group();
    grupo.position.set(
      -MEDIDAS.ancho / 2 + 0.08,
      centroY,
      MEDIDAS.profundidad / 2 + MEDIDAS.profundidadPuerta / 2,
    );
    heladera.add(grupo);

    const puerta = new THREE.Mesh(
      crearCajaRedondeada(
        anchoPuerta,
        alto,
        MEDIDAS.profundidadPuerta,
        MEDIDAS.radioPuerta,
      ),
      material,
    );
    puerta.position.x = anchoPuerta / 2;
    puerta.castShadow = true;
    puerta.receiveShadow = true;
    grupo.add(puerta);

    const largoManija = alto * 0.32;
    const manija = new THREE.Mesh(
      new THREE.CapsuleGeometry(0.035, largoManija, 6, 12),
      materialManija,
    );
    manija.position.set(
      anchoPuerta - 0.2,
      0,
      MEDIDAS.profundidadPuerta / 2 + 0.09,
    );
    manija.castShadow = true;
    grupo.add(manija);

    [-1, 1].forEach((sentido) => {
      const soporte = new THREE.Mesh(
        new THREE.CylinderGeometry(0.02, 0.02, 0.09, 10),
        materialManija,
      );
      soporte.rotation.x = Math.PI / 2;
      soporte.position.set(
        anchoPuerta - 0.2,
        sentido * (largoManija / 2),
        MEDIDAS.profundidadPuerta / 2 + 0.045,
      );
      grupo.add(soporte);

      const bisagra = new THREE.Mesh(
        new THREE.CylinderGeometry(0.035, 0.035, 0.18, 12),
        materialBisagra,
      );
      bisagra.position.set(0, sentido * (alto / 2 - 0.18), 0);
      grupo.add(bisagra);
    });

    const etiqueta = crearEtiqueta(texto);
    etiqueta.position.set(
      anchoPuerta / 2,
      -alto / 2 + 0.22,
      MEDIDAS.profundidadPuerta / 2 + 0.05,
    );
    grupo.add(etiqueta);

    const zona = {
      grupo,
      medio,
      destino,
      apertura,
      aperturaAbierta,
      hover: false,
    };
    grupo.traverse((objeto) => {
      if (objeto.isMesh) {
        objeto.userData.zona = zona;
        objetosClickables.push(objeto);
      }
    });
    zonas.push(zona);

    return grupo;
  }

  function crearCajaRedondeada(ancho, alto, profundidad, radio) {
    const forma = new THREE.Shape();
    const x = -ancho / 2;
    const y = -alto / 2;

    forma.moveTo(x + radio, y);
    forma.lineTo(x + ancho - radio, y);
    forma.quadraticCurveTo(x + ancho, y, x + ancho, y + radio);
    forma.lineTo(x + ancho, y + alto - radio);
    forma.quadraticCurveTo(x + ancho, y + alto, x + ancho - radio, y + alto);
    forma.lineTo(x + radio, y + alto);
    forma.quadraticCurveTo(x, y + alto, x, y + alto - radio);
    forma.lineTo(x, y + radio);
    forma.quadraticCurveTo(x, y, x + radio, y);

    const geometria = new THREE.ExtrudeGeometry(forma, {
      depth: profundidad,
      bevelEnabled: true,
      bevelSegments: 3,
      bevelSize: 0.02,
      bevelThickness: 0.02,
      curveSegments: 8,
    });
    geometria.center();
    return geometria;
  }

  function crearEtiqueta(texto) {
    const canvas = document.createElement("canvas");
    canvas.width = 512;
    canvas.height = 128;
    const contexto = canvas.getContext("2d");
    contexto.clearRect(0, 0, canvas.width, canvas.height);
    contexto.fillStyle = paletaActual().etiqueta;
    contexto.font = "700 46px Georgia, serif";
    contexto.textAlign = "center";
    contexto.textBaseline = "middle";
    contexto.fillText(texto, canvas.width / 2, canvas.height / 2 + 4);

    const textura = new THREE.CanvasTexture(canvas);
    textura.colorSpace = THREE.SRGBColorSpace;
    textura.anisotropy = renderer.capabilities.getMaxAnisotropy();

    const malla = new THREE.Mesh(
      new THREE.PlaneGeometry(1.1, 0.275),
      new THREE.MeshBasicMaterial({
        map: textura,
        transparent: true,
        depthWrite: false,
      }),
    );
    etiquetas.push({ canvas, contexto, texto, textura });
    return malla;
  }

  function aplicarPaleta(tema) {
    const colores = PALETAS[tema === "oscuro" ? "oscuro" : "claro"];
    materialCuerpo.color.setHex(colores.cuerpo);
    materialPuertaHeladera.color.setHex(colores.puertaHeladera);
    materialPuertaFreezer.color.setHex(colores.puertaFreezer);
    materialInterior.color.setHex(colores.interior);
    materialManija.color.setHex(colores.manija);
    materialBisagra.color.setHex(colores.bisagra);
    materialPata.color.setHex(colores.pata);
    luzAmbiente.color.setHex(colores.cielo);
    luzAmbiente.groundColor.setHex(colores.suelo);
    luzPrincipal.color.setHex(colores.principal);
    luzRelleno.color.setHex(colores.relleno);
    luzCalida.color.setHex(colores.calida);
    luzInterior.color.setHex(colores.luzInterior);
    renderer.toneMappingExposure = colores.exposicion;

    etiquetas.forEach(({ canvas, contexto, texto, textura }) => {
      contexto.clearRect(0, 0, canvas.width, canvas.height);
      contexto.fillStyle = colores.etiqueta;
      contexto.font = "700 46px Georgia, serif";
      contexto.textAlign = "center";
      contexto.textBaseline = "middle";
      contexto.fillText(texto, canvas.width / 2, canvas.height / 2 + 4);
      textura.needsUpdate = true;
    });
  }

  function zonaEnEvento(evento) {
    const rect = lienzo.getBoundingClientRect();
    puntero.x = ((evento.clientX - rect.left) / rect.width) * 2 - 1;
    puntero.y = -((evento.clientY - rect.top) / rect.height) * 2 + 1;
    raycaster.setFromCamera(puntero, camara);
    const interseccion = raycaster.intersectObjects(objetosClickables, false)[0];
    return interseccion?.object.userData.zona || null;
  }

  function activarZona(zona) {
    if (zona === zonaActiva) return;
    zonaActiva = zona;
    lienzo.style.cursor = zona ? "pointer" : "grab";
    zonas.forEach((candidata) => {
      candidata.hover = candidata === zona;
    });
  }

  function distanciaParaApertura(altoApertura, anchoApertura) {
    const fovY = THREE.MathUtils.degToRad(camara.fov);
    const aspecto = camara.aspect > 0 ? camara.aspect : 1;
    const fovX = 2 * Math.atan(Math.tan(fovY / 2) * aspecto);
    const distanciaY =
      (altoApertura * MARGEN_APERTURA) / (2 * Math.tan(fovY / 2));
    const distanciaX =
      (anchoApertura * MARGEN_APERTURA) / (2 * Math.tan(fovX / 2));
    return Math.max(DISTANCIA_MINIMA_APERTURA, distanciaY, distanciaX);
  }

  function ajustarCamara() {
    const ancho = cajaLienzo.clientWidth;
    const alto = cajaLienzo.clientHeight;
    if (!ancho || !alto) return;

    renderer.setSize(ancho, alto, false);
    camara.aspect = ancho / alto;
    camara.updateProjectionMatrix();

    const escala = ancho < 640 ? 1.38 : 1;
    posicionBaseCamara.set(4.3 * escala, 3.2, 8.6 * escala);

    // Si la secuencia está en marcha, no pisamos la cámara.
    if (animacion.etapa === 0 && !navegando) {
      camara.position.copy(posicionBaseCamara);
      camara.lookAt(0, MEDIDAS.centroHeladera, 0);
    }
  }

  function animar() {
    const ahora = performance.now();
    const delta = Math.min((ahora - ultimoFrame) / 1000, 0.05);
    ultimoFrame = ahora;
    const transcurrido = ahora - animacion.tiempoInicio;

    // Las puertas que no están en secuencia vuelven suavemente a su posición.
    // En reposo, el hover las entreabre apenas para invitar al clic.
    const respuestaPuerta = 1 - Math.exp(-delta * 13);
    zonas.forEach((zona) => {
      const enSecuencia =
        animacion.etapa >= 2 && zona === animacion.zonaSeleccionada;
      if (enSecuencia) return;
      const objetivo =
        zona.hover && !movimientoReducido && animacion.etapa <= 1
          ? zona.apertura
          : 0;
      zona.grupo.rotation.y +=
        (objetivo - zona.grupo.rotation.y) * respuestaPuerta;
    });

    // Etapa 1 (420ms): encuadre frontal con leve acercamiento.
    if (animacion.etapa === 1) {
      const t = limitar01(transcurrido / DURACION_ALINEAR_MS);
      const e = easeInOutCubic(t);
      camara.position.lerpVectors(
        animacion.camaraInicio,
        animacion.camaraObjetivo,
        e,
      );
      camara.lookAt(
        animacion.miradaInicio.x +
          (animacion.miradaObjetivo.x - animacion.miradaInicio.x) * e,
        animacion.miradaInicio.y +
          (animacion.miradaObjetivo.y - animacion.miradaInicio.y) * e,
        animacion.miradaInicio.z +
          (animacion.miradaObjetivo.z - animacion.miradaInicio.z) * e,
      );

      if (t >= 1) {
        animacion.etapa = 2;
        animacion.tiempoInicio = ahora;
        animacion.rotacionInicio = animacion.zonaSeleccionada
          ? animacion.zonaSeleccionada.grupo.rotation.y
          : 0;
        animacion.luzInicio = luzInterior.intensity;
      }
    }

    // Etapa 2 (520ms): la puerta se abre con un leve rebote y la luz
    // interior se enciende como en una heladera real.
    if (animacion.etapa === 2) {
      const zona = animacion.zonaSeleccionada;
      if (!zona) {
        animacion.etapa = 3;
        animacion.tiempoInicio = ahora;
      } else {
        const t = limitar01(transcurrido / DURACION_ABRIR_MS);
        const e = easeOutBack(t);
        zona.grupo.rotation.y =
          animacion.rotacionInicio +
          (zona.aperturaAbierta - animacion.rotacionInicio) * e;

        const luzT = easeOutCubic(t);
        const alturaLuz =
          zona.medio === "congelada" ? ALTURA_LUZ_FREEZER : ALTURA_LUZ_HELADERA;
        luzInterior.intensity =
          animacion.luzInicio +
          (LUZ_INTERIOR_ABIERTA - animacion.luzInicio) * luzT;
        luzInterior.position.y =
          ALTURA_LUZ_CERRADA + (alturaLuz - ALTURA_LUZ_CERRADA) * luzT;

        // Micro dolly de anticipación mientras la puerta se abre.
        camara.position.z =
          animacion.camaraObjetivo.z - 0.25 * easeInOutCubic(t);

        if (t >= 1) {
          zona.grupo.rotation.y = zona.aperturaAbierta;
          luzInterior.intensity = LUZ_INTERIOR_ABIERTA;
          luzInterior.position.y = alturaLuz;
          animacion.etapa = 3;
          animacion.tiempoInicio = ahora;

          const esFreezer = zona.medio === "congelada";
          const altoApertura = esFreezer
            ? MEDIDAS.altoPuertaFreezer
            : MEDIDAS.altoPuertaHeladera;
          const anchoApertura = MEDIDAS.ancho - MEDIDAS.grosor * 2;
          const distancia = distanciaParaApertura(altoApertura, anchoApertura);
          const centroY = esFreezer
            ? MEDIDAS.alto - MEDIDAS.margenSuperior - MEDIDAS.altoPuertaFreezer / 2
            : MEDIDAS.margenSuperior + MEDIDAS.altoPuertaHeladera / 2;

          animacion.camaraInicio.copy(camara.position);
          animacion.camaraObjetivo.set(
            0,
            centroY,
            MEDIDAS.profundidad / 2 + distancia,
          );
          animacion.miradaInicio.set(0, MEDIDAS.centroHeladera, 0);
          animacion.miradaObjetivo.set(0, centroY, 0);
        }
      }
    }

    // Etapa 3 (760ms): la cámara encuadra el compartimiento completo.
    if (animacion.etapa === 3) {
      const zona = animacion.zonaSeleccionada;
      if (!zona) {
        animacion.etapa = 0;
        navegando = false;
        renderer.render(escena, camara);
        return;
      }

      const t = limitar01(transcurrido / DURACION_ACERCAR_MS);
      const e = easeInOutCubic(t);
      camara.position.lerpVectors(
        animacion.camaraInicio,
        animacion.camaraObjetivo,
        e,
      );
      camara.lookAt(
        animacion.miradaInicio.x +
          (animacion.miradaObjetivo.x - animacion.miradaInicio.x) * e,
        animacion.miradaInicio.y +
          (animacion.miradaObjetivo.y - animacion.miradaInicio.y) * e,
        animacion.miradaInicio.z +
          (animacion.miradaObjetivo.z - animacion.miradaInicio.z) * e,
      );

      if (t >= 1) {
        camara.position.copy(animacion.camaraObjetivo);
        camara.lookAt(animacion.miradaObjetivo);
        animacion.etapa = 4;
        portalPendiente = zona;
      }
    }

    // Etapa 4: la lista aparece dentro de la boca del compartimiento y crece
    // hasta ocupar la vista. La cámara queda quieta mientras dura el portal.
    // En reposo, la cámara vuelve sola a su posición base con parallax.
    if (animacion.etapa === 0) {
      const respuestaCamara = 1 - Math.exp(-delta * 3.2);
      if (!movimientoReducido) {
        camara.position.x +=
          (posicionBaseCamara.x + punteroX * 0.35 - camara.position.x) *
          respuestaCamara;
        camara.position.y +=
          (posicionBaseCamara.y - punteroY * 0.18 - camara.position.y) *
          respuestaCamara;
        camara.position.z +=
          (posicionBaseCamara.z - camara.position.z) * respuestaCamara;
      }
      camara.lookAt(0, MEDIDAS.centroHeladera, 0);
    }

    renderer.render(escena, camara);

    // El render actualiza las matrices de la cámara: recién ahora podemos
    // proyectar la boca del compartimiento con precisión.
    if (portalPendiente) {
      const zona = portalPendiente;
      portalPendiente = null;
      iniciarPortal(zona);
    }
  }

  function mostrarAvisoSinWebgl() {
    contenedor.classList.add("escena3d--sin-webgl");
    if (aviso) aviso.hidden = false;
  }
}