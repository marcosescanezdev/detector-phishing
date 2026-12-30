// Une el formulario con el análisis. Todo el texto del correo se escribe con textContent,
// nunca como HTML, para que un correo malicioso no pueda ejecutar nada en la página.
import { crearModelo, detectarIdioma, esUtil, explicar, textoLegible, trocear } from "./analisis.js";
import { EJEMPLOS } from "./ejemplos.js";

const $ = (id) => document.getElementById(id);
const NIVELES = {
  "phishing probable": {
    clase: "alto",
    titulo: "Phishing probable",
    consejo: "No pulses sus enlaces ni respondas. Contacta con la entidad por su web o teléfono oficiales.",
  },
  sospechoso: {
    clase: "medio",
    titulo: "Sospechoso",
    consejo: "Tiene rasgos habituales en el phishing. Comprueba quién lo envía antes de hacer nada.",
  },
  "sin señales claras": {
    clase: "bajo",
    titulo: "Sin señales claras",
    consejo: "El texto no se parece al phishing conocido, pero eso no garantiza que sea seguro.",
  },
};
// A partir de qué aporte se colorea una palabra, y con qué intensidad. En los correos largos el
// peso se reparte entre muchas palabras, así que los cortes bajan en proporción.
const CORTES = [0.15, 0.4, 0.9];
const APORTE_HABITUAL = 1.2;
const BLOQUES = 50; // cada bloque son dos puntos

const descargas = new Map();
function cargar(nombre) {
  if (!descargas.has(nombre)) {
    const descarga = fetch(new URL(`../modelo/${nombre}.json`, import.meta.url)).then((r) => {
      if (!r.ok) throw new Error(`${nombre}: ${r.status}`);
      return r.json();
    });
    descarga.catch(() => descargas.delete(nombre)); // permite reintentar
    descargas.set(nombre, descarga);
  }
  return descargas.get(nombre);
}
const modelos = new Map();
async function cargarModelo(idioma) {
  if (!modelos.has(idioma)) modelos.set(idioma, crearModelo(await cargar(idioma)));
  return modelos.get(idioma);
}

function crear(etiqueta, texto, clase) {
  const elemento = document.createElement(etiqueta);
  elemento.textContent = texto;
  if (clase) elemento.className = clase;
  return elemento;
}

function avisar(titulo, consejo) {
  $("resultado").className = "";
  $("nivel").textContent = titulo;
  $("consejo").textContent = consejo;
  $("detalle").hidden = true;
}

function anotar({ texto, palabras }) {
  const maximo = palabras.reduce((m, p) => Math.max(m, Math.abs(p.aporte)), 0);
  const escala = Math.min(1, maximo / APORTE_HABITUAL);
  const nodos = [];
  let posicion = 0;
  for (const { inicio, fin, aporte } of palabras) {
    const fuerza = CORTES.filter((corte) => aporte !== 0 && Math.abs(aporte) >= corte * escala).length;
    if (!fuerza) continue;
    nodos.push(texto.slice(posicion, inicio));
    nodos.push(crear("mark", texto.slice(inicio, fin), `${aporte > 0 ? "sube" : "baja"} n${fuerza}`));
    posicion = fin;
  }
  nodos.push(texto.slice(posicion));
  $("anotado").replaceChildren(...nodos);
  $("anotado").scrollTop = 0;
}

function dibujarBloques(probabilidad, umbralAlto) {
  const bloques = Array.from({ length: BLOQUES }, (_, i) => {
    const centro = (i + 0.5) / BLOQUES;
    const zona = centro >= umbralAlto ? "alto" : centro >= 0.5 ? "medio" : "";
    const bloque = crear("i", "", i < Math.ceil(probabilidad * BLOQUES) ? "lleno" : zona);
    bloque.style.height = `${18 + 82 * centro}%`;
    return bloque;
  });
  $("bloques").replaceChildren(...bloques);
}

function mostrar(resultado, idioma, umbralAlto) {
  const { clase, titulo, consejo } = NIVELES[resultado.nivel];
  $("resultado").className = clase;
  $("nivel").textContent = titulo;
  $("consejo").textContent = consejo;

  const puntos = Math.floor(resultado.probabilidad * 100);
  const nombre = idioma === "es" ? "español" : "inglés";
  dibujarBloques(resultado.probabilidad, umbralAlto);
  $("puntuacion").textContent =
    `Puntuación: ${puntos} de 100, con el modelo en ${nombre}. ` +
    `Avisa a partir de 50 y da el phishing por probable desde ${Math.round(umbralAlto * 100)}.`;

  $("bloque-frases").hidden = resultado.nivel === "sin señales claras" || !resultado.frases.length;
  $("frases").replaceChildren(
    ...resultado.frases.map((f) => crear("li", f.texto.replace(/\s+/g, " "))),
  );
  anotar(resultado);
  $("detalle").hidden = false;
}

let turno = 0;
async function analizar() {
  const miTurno = ++turno;
  const [asunto, cuerpo] = [$("asunto").value, $("correo").value];
  try {
    const texto = textoLegible(asunto, cuerpo, await cargar("entidades"));
    if (miTurno !== turno) return;
    if (!esUtil(texto)) {
      avisar("Falta texto", "Pega el correo completo: con tan pocas letras no se puede analizar.");
      return;
    }
    const idioma = $("idioma").value || detectarIdioma(trocear(texto));
    if (!idioma) {
      avisar("Idioma no reconocido", "Solo funciona con español e inglés. Si es uno de los dos, elígelo en Idioma.");
      return;
    }
    const modelo = await cargarModelo(idioma);
    if (miTurno === turno) mostrar(explicar(texto, modelo), idioma, modelo.umbralAlto);
  } catch (error) {
    console.error(error);
    if (miTurno === turno) {
      avisar("No se ha podido cargar el modelo", "Comprueba tu conexión y pulsa Analizar otra vez.");
    }
  }
}

function marcarEjemplo(elegido) {
  for (const boton of $("ejemplos").children) {
    boton.setAttribute("aria-pressed", String(boton === elegido));
  }
}

function ponerEjemplo(ejemplo, boton) {
  $("asunto").value = ejemplo.asunto;
  $("correo").value = ejemplo.cuerpo;
  $("idioma").value = "";
  marcarEjemplo(boton);
  return analizar();
}

const botones = EJEMPLOS.map((ejemplo) => {
  const boton = crear("button", ejemplo.nombre, "btn corto");
  boton.type = "button";
  boton.addEventListener("click", () => ponerEjemplo(ejemplo, boton));
  return boton;
});
$("ejemplos").replaceChildren(...botones);

$("formulario").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  await analizar();
  // En el móvil el resultado queda debajo del formulario.
  if (matchMedia("(max-width: 900px)").matches) $("resultado").scrollIntoView();
});
$("borrar").addEventListener("click", () => {
  turno++;
  $("formulario").reset();
  marcarEjemplo(null);
  avisar("Sin analizar", "Escribe o pega un correo y pulsa Analizar.");
  $("correo").focus();
});
for (const campo of ["asunto", "correo"]) {
  $(campo).addEventListener("input", () => marcarEjemplo(null));
}

async function mostrarCifras() {
  const porcentaje = (v) => `${(v * 100).toFixed(1).replace(".", ",")} %`;
  const celda = ({ detectado, falsas_alarmas: falsas }) => {
    const td = document.createElement("td");
    td.append(crear("b", porcentaje(detectado)), crear("span", "detectado"));
    if (falsas !== null) td.append(crear("span", `${porcentaje(falsas)} falsas alarmas`));
    return td;
  };
  const filas = (await cargar("resultados")).map((r) => {
    const fila = document.createElement("tr");
    const prueba = crear("th", r.prueba);
    prueba.scope = "row";
    fila.append(prueba, celda(r.sospechoso), celda(r.phishing_probable));
    return fila;
  });
  $("cifras").replaceChildren(...filas);
}

mostrarCifras().catch(console.error);
// Empieza con un ejemplo ya analizado para que se vea qué hace.
ponerEjemplo(EJEMPLOS[0], botones[0]);
