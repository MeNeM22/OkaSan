// Heladera 3D de OkaSan con transición de inmersión mejorada.
// Al apretar una puerta, esta se inclina/derecha y "entra" al compartimiento,
// mostrando la lista de forma fluida sin parpadeo.

import * as THREE from "/web/estatico/vendor/three.module.js";

const contenedor = document.querySelector("[data-heladera-3d]");
const lienzo = contenedor?.querySelector(".escena3d__lienzo");
const aviso = contenedor?.querySelector(".escena3d__aviso");

const ESPERA_APERTURA_MS = 420;
const ESPERA_SALIDA_MS = 320;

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
    estante: 0xd6c6b2,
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
    estante: 0x6b5c4b,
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
  const materialEstante = new THREE.MeshStandardMaterial({
    color: paletaActual().estante,
    roughness: 0.8,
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
  agregarAlimentos();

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
    apertura: -0.5,
    aperturaAbierta: -0.8, // ligero apertura a la derecha (derecha = positivo en pantalla)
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
    apertura: -0.55,
    aperturaAbierta: -0.6, // abertura suave hacia la derecha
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
  let temporizadorApertura = 0;
  let temporizadorSalida = 0;
  let temporizadorVuelta = 0;
  // Estado de la animación inmersiva coordinada
  const animacion = {
    etapa: 0, // 1=alinear, 2=abrir, 3=acercar, 4=transformar, 0=inactiva
    tiempoInicio: 0,
    zonaSeleccionada: null,
    puertaAbierta: false,
    modoReducido: false,
  };
  // Flag para saber si la animación ya empezó este ciclo
  let animacionIniciadaEnEsteFrame = false;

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
    navegando = true;
    abrirMedio(zona);
  });

  // --- Nuevas funciones de inmersión ---

  function iniciarInmersion(zona) {
    inmersioneando = true;
    // La puerta ya rotará en animar(); aquí solo activamos flags
    // Aumentar intensidad de luz interior para efecto "dentro"
    intensidadBaseLuzInterior = luzInterior.intensity;
    luzInterior.intensity = intensidadBaseLuzInterior * 1.5;
    // Mover cámara hacia adentro suavemente
    const objetivoPos = new THREE.Vector3(
      camara.position.x * 0.6,
      camara.position.y * 0.6,
      camara.position.z * 0.6
    );
    // Guardamos posición original para volver después
    zona.posicionCamaraOriginal = { ...camara.position };
    zona.objetivoCamara = objetivoPos;
  }

  function finalizarInmersion(zona) {
    inmersioneando = false;
    luzInterior.intensity = intensidadBaseLuzInterior;
    // Restablecer cámara
    if (zona.posicionCamaraOriginal) {
      camara.position.set(
        zona.posicionCamaraOriginal.x,
        zona.posicionCamaraOriginal.y,
        zona.posicionCamaraOriginal.z
      );
      delete zona.posicionCamaraOriginal;
    }
    delete zona.objetivoCamara;
  }

  function animacionReiniciar(zona) {
    // Detener cualquier animación previa reiniciando el estado
    animacion.etapa = 1;
    animacion.tiempoInicio = performance.now();
    animacion.zonaSeleccionada = zona;
    animacion.puertaAbierta = false;
    animacionIniciadaEnEsteFrame = false;

    // Configurar modo reducido
    animacion.modoReducido = movimientoReducido;

    // CRITICAL: Resetear los estados de hover/abriendo de todas las zonas
    // para que el mouse pueda interactuar de nuevo después de la animación
    zonas.forEach((z) => {
      z.hover = false;
      z.abriendo = false;
    });

    // Cancelar timers viejos
    cancelarTimersViejos();
  }

  function cancelarTimersViejos() {
    window.clearTimeout(temporizadorApertura);
    window.clearTimeout(temporizadorSalida);
    window.clearTimeout(temporizadorVuelta);
    temporizadorApertura = 0;
    temporizadorSalida = 0;
    temporizadorVuelta = 0;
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
    animacionReiniciar(zona);

    // Marcar todas las zonas como no-hover antes de empezar
    zonas.forEach((candidata) => {
      candidata.hover = candidata === zona;
      candidata.abriendo = candidata === zona;
    });

    // Si movimiento reducido, saltar directamente al mostrarVista
    if (movimientoReducido) {
      mostrarVista(zona.medio, { actualizarHistorial: true });
      navegando = false;
      return;
    }

    // Resetear navegando para que nuevos clics funcionen después de la transición
    setTimeout(() => { navegando = false; }, ESPERA_APERTURA_MS + ESPERA_SALIDA_MS + 50);
  }

  function cancelarTransiciones() {
    window.clearTimeout(temporizadorApertura);
    window.clearTimeout(temporizadorSalida);
    window.clearTimeout(temporizadorVuelta);
    temporizadorApertura = 0;
    temporizadorSalida = 0;
    temporizadorVuelta = 0;
    inmersioneando = false;
    luzInterior.intensity = paletaActual().luzInterior; // restaura
    contenedor.classList.remove("portada-heladera--volviendo");
    // Resetear rotaciones de puertas
    zonas.forEach((z) => {
      z.abriendo = false;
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
    const vista = document.querySelector(`[data-vista-medio="${medio}"]`);
    if (!vista || !vista.hidden) return;

    cancelarTransiciones();
    navegando = true;
    document.querySelectorAll("[data-vista-medio]").forEach((candidata) => {
      candidata.hidden = candidata !== vista;
      candidata.classList.remove("vista-comidas--entrando");
    });
    vista.classList.add("vista-comidas--entrando");
    contenedor.hidden = true;
    document.title = vista.dataset.tituloDocumento || document.title;
    if (actualizarHistorial) {
      history.pushState({ medio }, "", `${rutaComidas}?medio=${medio}`);
    }
    enfocarTitulo(vista);
    window.scrollTo({ top: 0, behavior: "auto" });
  }

  function mostrarPortada({ actualizarHistorial }) {
    cancelarTransiciones();
    document.querySelectorAll("[data-vista-medio]").forEach((vista) => {
      vista.hidden = true;
      vista.classList.remove("vista-comidas--entrando");
    });
    contenedor.hidden = false;
    contenedor.classList.remove("portada-heladera--saliendo");
    contenedor.classList.add("portada-heladera--volviendo");
    temporizadorVuelta = window.setTimeout(() => {
      contenedor.classList.remove("portada-heladera--volviendo");
      temporizadorVuelta = 0;
    }, 450);
    zonas.forEach((zona) => {
      zona.hover = false;
      zona.abriendo = false;
    });
    zonaActiva = null;
    navegando = false;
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
      navegando = true;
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
    agregarCaja(
      ancho - grosor * 2,
      alto - grosor * 2,
      0.02,
      materialInterior,
      0,
      alto / 2,
      -profundidad / 2 + grosor + 0.01,
    );

    [0.8, 1.5, 2.2, 3.7].forEach((altura) => {
      agregarCaja(
        ancho - grosor * 2 - 0.06,
        0.035,
        profundidad - 0.35,
        materialEstante,
        0,
        altura,
        0.03,
      );
    });
  }

  function agregarAlimentos() {
    const materiales = {
      leche: new THREE.MeshStandardMaterial({ color: 0xf1eadc, roughness: 0.55 }),
      frasco: new THREE.MeshStandardMaterial({ color: 0xc77b4e, roughness: 0.5 }),
      manzana: new THREE.MeshStandardMaterial({ color: 0x9caf6a, roughness: 0.65 }),
      queso: new THREE.MeshStandardMaterial({ color: 0xe0b45a, roughness: 0.6 }),
      botella: new THREE.MeshStandardMaterial({ color: 0x6f8fa8, roughness: 0.4 }),
      caja: new THREE.MeshStandardMaterial({ color: 0xd7c3a1, roughness: 0.7 }),
      fruta: new THREE.MeshStandardMaterial({ color: 0xc46a5a, roughness: 0.6 }),
      yogur: new THREE.MeshStandardMaterial({ color: 0xf0e4d0, roughness: 0.5 }),
      verdura: new THREE.MeshStandardMaterial({ color: 0x7f9b6d, roughness: 0.7 }),
      helado: new THREE.MeshStandardMaterial({ color: 0xb8cfd8, roughness: 0.5 }),
    };

    agregarAlimento(new THREE.BoxGeometry(0.22, 0.34, 0.18), materiales.leche, -0.65, 0.99, 0.15);
    agregarAlimento(
      new THREE.CylinderGeometry(0.075, 0.075, 0.24, 16),
      materiales.frasco,
      -0.15,
      0.94,
      0.1,
    );
    agregarAlimento(new THREE.SphereGeometry(0.11, 16, 12), materiales.manzana, 0.35, 0.93, 0.2);
    agregarAlimento(new THREE.BoxGeometry(0.26, 0.12, 0.2), materiales.queso, 0.75, 0.88, 0.1);

    agregarAlimento(
      new THREE.CylinderGeometry(0.06, 0.07, 0.38, 16),
      materiales.botella,
      -0.55,
      1.71,
      0.05,
    );
    agregarAlimento(new THREE.BoxGeometry(0.28, 0.22, 0.2), materiales.caja, -0.05, 1.63, 0.15);
    agregarAlimento(new THREE.SphereGeometry(0.1, 16, 12), materiales.fruta, 0.4, 1.62, 0.1);

    agregarAlimento(
      new THREE.CylinderGeometry(0.07, 0.08, 0.16, 16),
      materiales.yogur,
      0.75,
      1.6,
      0.15,
    );

    agregarAlimento(
      new THREE.CylinderGeometry(0.07, 0.07, 0.24, 16),
      materiales.frasco,
      -0.55,
      2.34,
      0.1,
    );
    agregarAlimento(new THREE.BoxGeometry(0.26, 0.2, 0.2), materiales.caja, 0.0, 2.32, 0.1);
    agregarAlimento(new THREE.SphereGeometry(0.1, 16, 12), materiales.manzana, 0.45, 2.32, 0.1);

    agregarAlimento(new THREE.BoxGeometry(0.26, 0.18, 0.2), materiales.helado, -0.55, 3.81, 0.1);
    agregarAlimento(new THREE.BoxGeometry(0.26, 0.18, 0.2), materiales.verdura, 0.0, 3.81, 0.1);
    agregarAlimento(new THREE.BoxGeometry(0.26, 0.18, 0.2), materiales.fruta, 0.55, 3.81, 0.1);
  }

  function agregarCaja(ancho, alto, profundidad, material, x, y, z) {
    const malla = new THREE.Mesh(new THREE.BoxGeometry(ancho, alto, profundidad), material);
    malla.position.set(x, y, z);
    malla.castShadow = true;
    malla.receiveShadow = true;
    heladera.add(malla);
    return malla;
  }

  function agregarAlimento(geometria, material, x, y, z) {
    const malla = new THREE.Mesh(geometria, material);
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
      abriendo: false,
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
    materialEstante.color.setHex(colores.estante);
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

  function ajustarCamara() {
    const ancho = cajaLienzo.clientWidth;
    const alto = cajaLienzo.clientHeight;
    if (!ancho || !alto) return;

    renderer.setSize(ancho, alto, false);
    camara.aspect = ancho / alto;
    camara.updateProjectionMatrix();

    const escala = ancho < 640 ? 1.38 : 1;
    posicionBaseCamara.set(4.3 * escala, 3.2, 8.6 * escala);
    camara.position.copy(posicionBaseCamara);
    camara.lookAt(0, MEDIDAS.centroHeladera, 0);
  }

  function animar() {
    if (!animacionIniciadaEnEsteFrame) {
      // Primera vez que animar() corre después de Reiniciar
      animacionIniciadaEnEsteFrame = true;
      if (animacion.etapa > 0) {
        // Si ya teníamos una animación en progreso y alguien nuevo hizo clic,
        // reiniciamos con la nueva zona
        animacionReiniciar(animacion.zonaSeleccionada);
      }
    }

    const ahora = performance.now();
    const progresoEtapa = (ahora - animacion.tiempoInicio) / 16; // ~60 fps normalizado a 0-1 en ~16ms por frame, pero usaremos una duración objetivo
    const DURACION_ETAPA = 400; // ms por etapa aproximada, ajustaremos después
    const progresoTotal = Math.min(progresoEtapa / (DURACION_ETAPA / 16), 1);

    // --- Etapas de animación coordinadas ---

    // Etapa 1: Alineación frontal (duración ~400ms)
    // Durante esta etapa, el hover del mouse debe funcionar normalmente
    if (animacion.etapa === 1) {
      // Reiniciar flags que puedan estar bloqueando la interacción
      navegando = false;
      // Asegurar que el hover pueda activarse en cualquier zona
      zonas.forEach((z) => {
        z.hover = false;
        z.abriendo = false;
      });

      // Mover cámara a posición frontal centrada suavemente
      const targetX = 4.3 * (cajaLienzo.clientWidth < 640 ? 1.38 : 1);
      const targetY = 3.2;
      const targetZ = 8.6 * (cajaLienzo.clientWidth < 640 ? 1.38 : 1);

      camara.position.x += (targetX - camara.position.x) * 0.1;
      camara.position.y += (targetY - camara.position.y) * 0.1;
      camara.position.z += (targetZ - camara.position.z) * 0.1;

      // Si ya llegamos al objetivo, pasar a la Etapa 2
      const aDistancia = Math.hypot(
        targetX - camara.position.x,
        targetY - camara.position.y,
        targetZ - camara.position.z
      );
      if (aDistancia < 0.1 && progresoEtapa > DURACION_ETAPA) {
        // Etapa 2: Abrir la puerta seleccionada
        animacion.etapa = 2;
        animacion.tiempoInicio = performance.now();
        animacion.puertaAbierta = false;
      }
      // Si movimiento reducido, acelerar pasadas
      if (animacion.modoReducido && aDistancia < 0.1) {
        animacion.etapa = 2;
        animacion.tiempoInicio = performance.now();
      }
    }

    // Etapa 2: Apertura de puerta seleccionada (duración ~400ms)
    if (animacion.etapa === 2) {
      // Rotar la puerta correspondiente
      const zona = animacion.zonaSeleccionada;
      if (zona) {
        // Determinar qué puerta abrir: índice 0 = Freezer (superior), índice 1 = Heladera (inferior)
        const indicePuerta = zonas.indexOf(zona);
        if (indicePuerta >= 0 && zonas[indicePuerta]) {
          const puerta = zonas[indicePuerta];
          // Abrir solo la puerta correspondiente: ya tiene aperturaAbierta definida
          // -0.8 para Freezer (superior), -0.6 para Heladera (inferior)
          if (!puerta.abriendo) {
            puerta.abriendo = true;
          }
          // Interpolar la rotación de la puerta
          const targetRot = puerta.aperturaAbierta; // ya es negativo, hacia atrás/derecha
          puerta.grupo.rotation.y += (targetRot - puerta.grupo.rotation.y) * 0.1;

          // Si la puerta llegó a su posición final, pasar a la Etapa 3
          const puertaProgreso = Math.abs(puerta.grupo.rotation.y - targetRot);
          if (puertaProgreso < 0.02) {
            puerta.abriendo = false;
            animacion.puertaAbierta = true;
            animacion.etapa = 3;
            animacion.tiempoInicio = performance.now();
          }
        }
      } else {
        // Si ya determinamos el progreso suficiente, pasar adelante
        if (progresoTotal > 0.5) {
          animacion.etapa = 3;
          animacion.tiempoInicio = performance.now();
        }
      }

      // Luz interior intensificándose durante la apertura
      const luzTarget = animacion.puertaAbierta ? 1.4 : 0.7;
      luzInterior.intensity += (luzTarget - luzInterior.intensity) * 0.08;
    }

    // Etapa 3: Acercamiento progresivo al compartimiento (duración ~800ms)
    if (animacion.etapa === 3) {
      const zona = animacion.zonaSeleccionada;
      if (!zona) {
        // Error: zona seleccionada desapareció, reiniciar
        animacion.etapa = 0;
        return;
      }

      // Determinar el objetivo de cámara basado en el compartimiento
      // Freezer = compartimiento superior (índice 0 en zonas), Heladera = compartimiento inferior (índice 1)
      const esFreezer = zona.medio === "congelada";
      const centroCompartimientoY = esFreezer
        ? posicionBaseCamara.y + 0.8   // un poco más alto
        : posicionBaseCamara.y - 0.8;  // un poco más bajo

      // Objetivo de cámara: mirar al centro del compartimiento
      // La heladera mira a (0, MEDIDAS.centroHeladera, 0) = (0, 2.2, 0)
      // Para entrar al compartimiento, mover z hacia adentro y y al centro correspondiente

      // Objetivo de posición de cámara:
      // x: mantenerse o mover un poco hacia el compartimiento
      // y: centro del compartimiento (más alto para freezer, más bajo para heladera)
      // z: mover hacia adentro (desde ~8.6 hacia ~4.0 para freezer, ~3.0 para heladera)
      const targetZ = esFreezer ? 4.0 : 3.0; // más cerca para freezer si es alto, o heladera

      // Movimiento suave de cámara hacia el objetivo
      const suavizado = animacion.modoReducido ? 1 : 0.1;
      camara.position.x += (camara.position.x - camara.position.x) * suavizado; // mantener x
      camara.position.y += (centroCompartimientoY - camara.position.y) * suavizado;
      camara.position.z += (targetZ - camara.position.z) * suavizado;

      // Look at al centro del compartimiento
      const yObjetivo = esFreezer ? 2.8 : 1.6; // un poco arriba o abajo del centro
      camara.lookAt(0, yObjetivo, 0);

      // Verificar si llegamos al interior (progreso basado en distancia z)
      const distanciaRecorrida = 8.6 - camara.position.z; // desde 8.6 hacia targetZ
      const distanciaTotal = 8.6 - targetZ;
      const progresoEntrada = distanciaRecorrida / distanciaTotal;

      if (progresoEntrada > 0.95 && progresoTotal > 1.0) {
        // Etapa 4: Transformación a lista
        animacion.etapa = 4;
        // No llamar inmediatamente a mostrarVista - esperar a que el frame actual termine
        // para evitar parpadeo
        setTimeout(() => {
          if (animacion.etapa === 4) {
            mostrarVista(zona.medio, { actualizarHistorial: true });
            animacion.etapa = 0;
            navegando = false;
          }
        }, 200);
      }
    }

    // Luz ambiental: si hay puerta abierta o estamos en etapas avanzadas, mantener intensidad
    const hayPuertaAbierta = animacion.puertaAbierta;
    luzInterior.intensity += ((hayPuertaAbierta ? 1.4 : 0.7) - luzInterior.intensity) * 0.08;

    // Movimiento de cámara relacionado con mouse SOLO si no estamos en animación activa
    if (animacion.etapa === 0 || animacion.etapa === 4) {
      // Modo normal: seguir mouse
      if (!movimientoReducido) {
        camara.position.x +=
          (posicionBaseCamara.x + punteroX * 0.35 - camara.position.x) * 0.05;
        camara.position.y +=
          (posicionBaseCamara.y - punteroY * 0.18 - camara.position.y) * 0.05;
      }
      camara.lookAt(0, MEDIDAS.centroHeladera, 0);
    } else {
      // Durante animación: congelar movimiento de mouse, usar posición objetivo fija
      camara.lookAt(0, MEDIDAS.centroHeladera, 0);
    }

    renderer.render(escena, camara);
  }

  function mostrarAvisoSinWebgl() {
    contenedor.classList.add("escena3d--sin-webgl");
    if (aviso) aviso.hidden = false;
  }
}