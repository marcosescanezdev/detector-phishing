// Análisis de un correo en el navegador. Es la versión en JavaScript de limpieza.py, idioma.py
// y explicacion.py; tests/test_web.py comprueba que los dos dan el mismo resultado.

const MAX_CARACTERES = 20_000;
const MIN_LETRAS = 20;
const UMBRAL_SOSPECHA = 0.5;

const INVISIBLES = /[\u00ad\u200b-\u200f\u202a-\u202e\u2060\ufeff]/g;
// eslint-disable-next-line no-control-regex
const CONTROL = /[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\ufffd]/g;
const RESTOS_DE_CORREO = /\[cid:[^\]]*\]|mailto:/gi;
const ETIQUETA_HTML =
  /<\/?(?:html|head|body|style|div|span|p|br|a|b|i|strong|ul|ol|li|table|tr|td|img|font)\b[^<>]*>/gi;

// Letras y cifras de cualquier alfabeto: equivale a \w de Python.
const W = String.raw`\p{L}\p{N}_`;
const PIEZA = new RegExp(
  [
    String.raw`(?<url>(?:h[tx]{2}ps?:\/\/|www\.)\S+`,
    String.raw`|(?:h[tx]{2}ps? : \/ \/ |www \. )[${W}\-]+(?: [.\/?=&%:\-] [${W}\-]+)*)`,
    String.raw`|(?<email>[${W}.+\-]+@[${W}\-]+(?:\.[${W}\-]+)+`,
    String.raw`|[${W}.+\-]+ @ [${W}\-]+(?: \. [${W}\-]+)+)`,
    String.raw`|(?<numero>\p{Nd}+(?: ?[.,:\/\-] ?\p{Nd}+)*)`,
    String.raw`|(?<palabra>[\p{L}\p{Nl}\p{No}]+|[!?$€£%])`,
  ].join(""),
  "gu",
);
const MARCA_DE = { url: "marcaurl", email: "marcaemail", numero: "marcanumero" };
const MARCAS = new Set(Object.values(MARCA_DE));

const FRECUENTES = {
  en: new Set(
    ("the and of to you your is for this that with are we have be it on not from will our by " +
      "was if can all please my").split(" "),
  ),
  es: new Set(
    ("de la el que en y los las su del para por con una un se tu es al le lo como más ha este " +
      "esta sus nuestro usted si").split(" "),
  ),
};
const MINIMO_IDIOMA = 0.12;

// Cambios que hace el estándar HTML en los códigos numéricos 128-159 (y en el 0 y el 13).
const NUMERICOS = new Map([
  [0x00, "\ufffd"], [0x0d, "\r"], [0x80, "€"], [0x81, "\x81"], [0x82, "‚"], [0x83, "ƒ"],
  [0x84, "„"], [0x85, "…"], [0x86, "†"], [0x87, "‡"], [0x88, "ˆ"], [0x89, "‰"], [0x8a, "Š"],
  [0x8b, "‹"], [0x8c, "Œ"], [0x8d, "\x8d"], [0x8e, "Ž"], [0x8f, "\x8f"], [0x90, "\x90"],
  [0x91, "‘"], [0x92, "’"], [0x93, "“"], [0x94, "”"], [0x95, "•"], [0x96, "–"], [0x97, "—"],
  [0x98, "˜"], [0x99, "™"], [0x9a, "š"], [0x9b, "›"], [0x9c, "œ"], [0x9d, "\x9d"], [0x9e, "ž"],
  [0x9f, "Ÿ"],
]);

function simboloNumerico(codigo) {
  if (NUMERICOS.has(codigo)) return NUMERICOS.get(codigo);
  if ((codigo >= 0xd800 && codigo <= 0xdfff) || codigo > 0x10ffff) return "\ufffd";
  const sinSentido =
    (codigo >= 0x1 && codigo <= 0x8) || codigo === 0xb || (codigo >= 0xe && codigo <= 0x1f) ||
    (codigo >= 0x7f && codigo <= 0x9f) || (codigo >= 0xfdd0 && codigo <= 0xfdef) ||
    (codigo & 0xfffe) === 0xfffe;
  return sinSentido ? "" : String.fromCodePoint(codigo);
}

function traducirEntidades(texto, entidades) {
  return texto.replace(
    /&(#[0-9]+;?|#[xX][0-9a-fA-F]+;?|[^\t\n\f <&#;]{1,32};?)/g,
    (todo, codigo) => {
      if (codigo[0] === "#") {
        const hexadecimal = codigo[1] === "x" || codigo[1] === "X";
        return simboloNumerico(parseInt(codigo.slice(hexadecimal ? 2 : 1), hexadecimal ? 16 : 10));
      }
      if (Object.hasOwn(entidades, codigo)) return entidades[codigo];
      for (let i = codigo.length - 1; i > 1; i--) {
        const inicio = codigo.slice(0, i);
        if (Object.hasOwn(entidades, inicio)) return entidades[inicio] + codigo.slice(i);
      }
      return todo;
    },
  );
}

function recortar(texto) {
  // Python cuenta símbolos completos; JavaScript cuenta algunos (como los emojis) por dos.
  return texto.length > MAX_CARACTERES ? [...texto].slice(0, MAX_CARACTERES).join("") : texto;
}

export function textoLegible(asunto, cuerpo, entidades) {
  return traducirEntidades(recortar(`${asunto}\n${cuerpo}`), entidades)
    .normalize("NFKC")
    .replace(INVISIBLES, "")
    .replace(CONTROL, " ")
    .replace(/\[\.\]/g, ".")
    .replace(/<EMAIL>/g, " marcaemail ")
    .replace(/<(?:TELEFONO|RFC)>/g, " marcanumero ")
    .replace(RESTOS_DE_CORREO, " ")
    .replace(ETIQUETA_HTML, " ")
    .trim();
}

function minusculas(texto) {
  const resultado = texto.toLowerCase();
  if (resultado.length === texto.length) return resultado;
  return Array.from(texto, (c) => (c.toLowerCase().length === c.length ? c.toLowerCase() : c)).join("");
}

export function trocear(texto) {
  const piezas = [];
  for (const encontrado of minusculas(texto).matchAll(PIEZA)) {
    const tipo = Object.keys(MARCA_DE).find((t) => encontrado.groups[t] !== undefined);
    const termino = tipo ? MARCA_DE[tipo] : encontrado[0];
    let inicio = encontrado.index;
    const fin = inicio + encontrado[0].length;
    if (MARCAS.has(termino) && piezas.at(-1)?.termino === termino) inicio = piezas.pop().inicio;
    piezas.push({ termino, inicio, fin });
  }
  return piezas;
}

export function esUtil(texto) {
  const letras = texto.match(/\p{L}/gu) ?? [];
  const latinas = letras.filter((c) => c < "\u0250").length;
  return latinas >= MIN_LETRAS && latinas / letras.length > 0.5;
}

/** Devuelve "en", "es" o null si no parece ninguno de los dos. */
export function detectarIdioma(piezas) {
  const palabras = piezas
    .map((p) => p.termino)
    .filter((t) => /^\p{L}+$/u.test(t) && !t.startsWith("marca"));
  if (!palabras.length) return null;
  const proporcion = (idioma) =>
    palabras.filter((p) => FRECUENTES[idioma].has(p)).length / palabras.length;
  const mejor = proporcion("es") > proporcion("en") ? "es" : "en";
  return proporcion(mejor) >= MINIMO_IDIOMA ? mejor : null;
}

/** Prepara el JSON que genera exportar_web.py. */
export function crearModelo(datos) {
  const terminos = datos.terminos.split("\n");
  return {
    sinMarcas: datos.variante === "sin_marcas",
    umbralAlto: datos.umbral_alto,
    inicial: datos.inicial,
    indice: new Map(terminos.map((termino, i) => [termino, i])),
    idf: datos.idf.map((v) => v / datos.escala),
    pesos: datos.pesos.map((v) => v / datos.escala),
  };
}

function nivel(probabilidad, umbralAlto) {
  if (probabilidad >= umbralAlto) return "phishing probable";
  return probabilidad >= UMBRAL_SOSPECHA ? "sospechoso" : "sin señales claras";
}

/** Puntúa el texto y reparte la puntuación, de forma exacta, entre sus palabras. */
export function explicar(texto, modelo) {
  let piezas = trocear(texto);
  if (modelo.sinMarcas) piezas = piezas.filter((p) => !MARCAS.has(p.termino));

  const posiciones = new Map();
  const anotar = (termino, indices) => {
    const columna = modelo.indice.get(termino);
    if (columna === undefined) return;
    if (!posiciones.has(columna)) posiciones.set(columna, []);
    posiciones.get(columna).push(indices);
  };
  piezas.forEach((pieza, i) => {
    anotar(pieza.termino, [i]);
    if (i + 1 < piezas.length) anotar(`${pieza.termino} ${piezas[i + 1].termino}`, [i, i + 1]);
  });

  const valores = new Map();
  let suma = 0;
  for (const [columna, apariciones] of posiciones) {
    const valor = (1 + Math.log(apariciones.length)) * modelo.idf[columna];
    valores.set(columna, valor);
    suma += valor * valor;
  }
  const norma = Math.sqrt(suma) || 1;

  const aportes = new Array(piezas.length).fill(0);
  for (const [columna, apariciones] of posiciones) {
    const aporte = ((valores.get(columna) / norma) * modelo.pesos[columna]) / apariciones.length;
    for (const indices of apariciones) {
      for (const i of indices) aportes[i] += aporte / indices.length;
    }
  }

  const total = aportes.reduce((a, b) => a + b, modelo.inicial);
  const probabilidad = 1 / (1 + Math.exp(-total));
  const palabras = piezas.map(({ inicio, fin }, i) => ({
    texto: texto.slice(inicio, fin),
    inicio,
    fin,
    aporte: aportes[i],
  }));
  return {
    texto,
    probabilidad,
    nivel: nivel(probabilidad, modelo.umbralAlto),
    palabras,
    frases: frasesSospechosas(texto, palabras),
  };
}

function cambiaDeFrase(texto, anterior, siguiente) {
  const esSigno = (t) => t === "!" || t === "?";
  if (esSigno(anterior.texto)) return !esSigno(siguiente.texto);
  const hueco = texto.slice(anterior.fin, siguiente.inicio);
  const salto = hueco.includes("\n") && !/^\p{Lowercase}/u.test(siguiente.texto);
  return salto || /[.;:]|\n\s*\n/.test(hueco);
}

function frasesSospechosas(texto, palabras, maximo = 3) {
  const frases = [];
  for (const palabra of palabras) {
    const ultima = frases.at(-1);
    if (ultima && !cambiaDeFrase(texto, ultima.at(-1), palabra)) ultima.push(palabra);
    else frases.push([palabra]);
  }
  return frases
    .map((f) => ({
      texto: texto.slice(f[0].inicio, f.at(-1).fin),
      inicio: f[0].inicio,
      fin: f.at(-1).fin,
      aporte: f.reduce((a, p) => a + p.aporte, 0),
    }))
    .filter((f) => f.aporte > 0)
    .sort((a, b) => b.aporte - a.aporte)
    .slice(0, maximo);
}
