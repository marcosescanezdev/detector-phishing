// Lee correos por la entrada estándar y devuelve lo que calcula la demo, para compararlo.
// Uso: node analizar.mjs <modelo.json> <entidades.json>
import { readFileSync } from "node:fs";

import {
  crearModelo, detectarIdioma, esUtil, explicar, textoLegible, trocear,
} from "../../docs/js/analisis.js";

const leer = (ruta) => JSON.parse(readFileSync(ruta, "utf8"));
const modelo = crearModelo(leer(process.argv[2]));
const entidades = leer(process.argv[3]);

const salida = JSON.parse(readFileSync(0, "utf8")).map(([asunto, cuerpo]) => {
  const texto = textoLegible(asunto, cuerpo, entidades);
  const piezas = trocear(texto);
  const { probabilidad, nivel, palabras, frases } = explicar(texto, modelo);
  return {
    texto,
    limpio: piezas.map((p) => p.termino).join(" "),
    util: esUtil(texto),
    idioma: detectarIdioma(piezas),
    probabilidad,
    nivel,
    palabras: palabras.map((p) => [p.texto, p.aporte]),
    frases: frases.map((f) => f.texto),
  };
});
process.stdout.write(JSON.stringify(salida));
