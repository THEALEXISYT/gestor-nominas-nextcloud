const LETRAS = "TRWAGMYFPDXBNJZSQVHLCKE";
const MAXIMO_ARCHIVOS = 20;
const MAXIMO_MB = 200;

// Avisar al escribir un documento con la letra mal. Quien decide es el servidor; esto solo ayuda.
function revisarDocumento(texto) {
  const doc = texto.toUpperCase().replace(/[^A-Z0-9]/g, "").replace(/^(\d{7}[A-Z])$/, "0$1");
  if (!doc) return ["", ""];
  const partes = doc.match(/^(?:(\d{8})|([XYZ])(\d{7}))([A-Z])$/);
  if (partes) {
    const [, dni, inicial, resto, letra] = partes;
    const buena = LETRAS[Number(dni ?? "XYZ".indexOf(inicial) + resto) % 23];
    if (letra === buena) return ["ok", `${dni ? "DNI" : "NIE"} correcto ✓`];
    return ["mal", `La letra no cuadra: con ese número sería «${buena}». Revisa el número.`];
  }
  if (/^[XYZ]?\d{1,8}$/.test(doc)) return ["mal", "Falta la letra del final."];
  if (/^[A-Z0-9]{6,15}$/.test(doc) && /\d/.test(doc)) return ["ok", "Se tratará como pasaporte"];
  return ["mal", "No parece un documento válido."];
}

for (const campo of document.querySelectorAll("[data-documento]")) {
  const ayuda = document.querySelector(`[data-ayuda="${campo.id}"]`);
  campo.addEventListener("input", () => {
    const [clase, texto] = revisarDocumento(campo.value);
    ayuda.className = `ayuda ${clase}`;
    ayuda.textContent = texto;
  });
}

// Vuelve a pedir una lista, con los filtros puestos, y la cambia sin recargar la página
const filtro = document.querySelector("form[data-filtro]");
const lista = document.querySelector("[data-lista]");
let pedidos = 0;
async function ponerAlDia(zona, url) {
  const pedido = ++pedidos;
  const envio = filtro ? { method: "POST", body: new URLSearchParams(new FormData(filtro)) } : {};
  try {
    const respuesta = await fetch(url, { credentials: "same-origin", ...envio });
    if (!respuesta.ok || respuesta.redirected) return;
    const pagina = new DOMParser().parseFromString(await respuesta.text(), "text/html");
    if (pedido === pedidos) zona.innerHTML = (pagina.querySelector("[data-lista]") ?? pagina.body).innerHTML;
  } catch {
    // se vuelve a pedir con el siguiente cambio
  }
}

if (filtro) {
  const buscar = () => ponerAlDia(lista, lista.dataset.actividad ?? filtro.action);
  let pausa;
  filtro.addEventListener("input", () => {
    clearTimeout(pausa);
    pausa = setTimeout(buscar, 400);
  });
  // El historial que se refresca solo no tiene página propia: «Buscar» lo cambia aquí mismo
  filtro.addEventListener("submit", (e) => {
    if (lista.dataset.actividad && !e.submitter?.hasAttribute("formaction")) {
      e.preventDefault();
      buscar();
    }
  });
}

// El contador y el historial se ponen al día solos: seguido mientras hay algo en marcha
const actividad = document.querySelector("[data-actividad]");
if (actividad) {
  const otraVez = () => setTimeout(poner, actividad.querySelector("[data-en-marcha]") ? 3000 : 15000);
  const poner = async () => {
    if (!document.hidden) await ponerAlDia(actividad, actividad.dataset.actividad);
    otraVez();
  };
  otraVez();
}

document.getElementById("copiar")?.addEventListener("click", async () => {
  const mensaje = document.getElementById("mensaje");
  mensaje.select();
  try {
    await navigator.clipboard.writeText(mensaje.value);
  } catch {
    document.execCommand("copy"); // dentro de la nube puede no haber permiso para lo de arriba
  }
  document.getElementById("copiado").textContent = "Copiado. Ahora pégalo en WhatsApp.";
});

for (const zona of document.querySelectorAll("[data-zona]")) {
  const entrada = zona.querySelector("input");
  const pintar = () => {
    zona.querySelector(".elegidos").textContent = [...entrada.files].map((f) => f.name).join(", ");
  };
  const al = (eventos, hacer) => eventos.forEach((t) => zona.addEventListener(t, (e) => { e.preventDefault(); hacer(e); }));
  entrada.addEventListener("change", pintar);
  al(["dragenter", "dragover"], () => zona.classList.add("encima"));
  al(["dragleave", "drop"], () => zona.classList.remove("encima"));
  zona.addEventListener("drop", (e) => { entrada.files = e.dataTransfer.files; pintar(); });
}

// Mientras se trabaja se va preguntando cómo va; un fallo suelto de la conexión no corta la espera
const espera = document.querySelector("[data-espera]");
if (espera) {
  const preguntar = async () => {
    try {
      const respuesta = await fetch(location.href, { credentials: "same-origin" });
      if (respuesta.redirected) return location.replace(respuesta.url);
      if (respuesta.status === 404) return location.reload();
      if (respuesta.ok) {
        const pagina = new DOMParser().parseFromString(await respuesta.text(), "text/html");
        const nueva = pagina.querySelector("[data-espera]");
        if (!nueva) return location.reload(); // ha terminado con un error: que se vea
        espera.innerHTML = nueva.innerHTML;
      }
    } catch {
      // se vuelve a preguntar
    }
    setTimeout(preguntar, 3000);
  };
  setTimeout(preguntar, 3000);
}

document.addEventListener("submit", (e) => {
  const formulario = e.target;
  const { confirmar, enviando, unoAUno, sinBloqueo } = formulario.dataset;
  if (sinBloqueo !== undefined) return; // solo busca: repetirlo no hace nada, y bloquear el botón perdería su valor
  if (confirmar && !confirm(confirmar)) {
    e.preventDefault();
    return;
  }
  const liberar = ocupar(formulario, enviando);
  if (unoAUno !== undefined) {
    e.preventDefault();
    enviarArchivos(formulario, liberar);
  }
});

// Un doble clic no puede enviarlo dos veces: haría dos contraseñas y solo valdría una
function ocupar(formulario, texto) {
  const boton = formulario.querySelector("button");
  const antes = boton.textContent;
  boton.disabled = true;
  boton.textContent = texto ?? antes;
  const liberar = () => { boton.disabled = false; boton.textContent = antes; };
  addEventListener("pageshow", liberar, { once: true }); // si se vuelve atrás
  return liberar;
}

// Cada archivo va con su propio nombre de campo: el proxy de Nextcloud solo deja pasar uno por nombre
async function enviarArchivos(formulario, liberar) {
  const archivos = [...formulario.querySelector("input[type=file]").files];
  const avisar = (texto) => { liberar(); alert(texto); };
  const megas = archivos.reduce((suma, archivo) => suma + archivo.size, 0) / 1024 / 1024;
  if (archivos.length > MAXIMO_ARCHIVOS || megas > MAXIMO_MB) {
    avisar(`Como mucho ${MAXIMO_ARCHIVOS} archivos y ${MAXIMO_MB} MB cada vez. Para más, suéltalos en la carpeta «Subir nominas aqui» de la nube.`);
    return;
  }
  const datos = new FormData(formulario);
  datos.delete("archivos");
  archivos.forEach((archivo, i) => datos.append(`archivo_${i}`, archivo, archivo.name));
  const carga = barraDeCarga(formulario);
  try {
    const envio = await subir(formulario.action, datos, carga.poner);
    if (envio.responseURL !== formulario.action) { // lo ha recibido: a ver cómo va
      location.assign(envio.responseURL);
      return;
    }
    carga.quitar();
    const pagina = new DOMParser().parseFromString(envio.responseText, "text/html"); // dice por qué no
    avisar(pagina.querySelector("[data-motivo]")?.textContent.trim() ?? "No se pudo enviar. Vuelve a intentarlo.");
  } catch {
    carga.quitar();
    avisar("No se pudo enviar. Comprueba la conexión y vuelve a intentarlo.");
  }
}

// Cuánto lleva subido. Cuando llega entero, la barra se queda en movimiento hasta que responde
function barraDeCarga(formulario) {
  const caja = document.createElement("div");
  const texto = document.createElement("strong");
  const barra = document.createElement("progress");
  const quitar = () => caja.remove();
  const poner = (parte) => {
    if (parte < 1) {
      barra.value = parte;
      texto.textContent = `Subiendo los archivos: ${Math.floor(parte * 100)} %`;
    } else {
      barra.removeAttribute("value");
      texto.textContent = "Archivos subidos. Empezando…";
    }
  };
  caja.className = "msg aviso";
  caja.append(texto, barra);
  formulario.append(caja);
  poner(0);
  addEventListener("pageshow", quitar, { once: true }); // si se vuelve atrás
  return { poner, quitar };
}

// Con XMLHttpRequest porque fetch no dice cuánto lleva subido
function subir(url, datos, alAvanzar) {
  return new Promise((bien, mal) => {
    const envio = new XMLHttpRequest();
    envio.upload.onprogress = (e) => e.lengthComputable && alAvanzar(e.loaded / e.total);
    envio.onload = () => bien(envio);
    envio.onerror = envio.onabort = () => mal(new Error("sin conexión"));
    envio.open("POST", url);
    envio.send(datos);
  });
}
