## Conclusión

**Para la demo se elige el modelo base.** El de lenguaje no lo supera de forma consistente, ocupa unas
20 veces más y tarda más de diez veces más por correo.

- **Con correos de las mismas fuentes en inglés** quedan casi empatados.
- **Con correos de otra fuente (SpamAssassin)** el resultado es mixto. Con «phishing probable», el de
  lenguaje detecta más (81,5 % frente a 77,0 %), pero da casi el triple de falsos positivos (2,6 %
  frente a 0,9 %). Su versión de 8 bits, la que usaría la web, detecta menos que el base.
- **Con el phishing de Nazario, sin haberlo visto,** gana claramente el de lenguaje: 66,7 % frente a
  51,1 %. En el modelo base esta cifra cambió bastante según la configuración.
- **En español** gana el base, sobre todo con «phishing probable»: con la misma tasa de falsos
  positivos (0,9 %), detecta el 76,3 % frente al 59,6 %.
- **Pasarlo a 8 bits tiene un coste.** En la prueba complementaria en español, la detección baja del
  22,5 % al 16,2 %.

## Límites de esta comparación

- El modelo de lenguaje se entrenó una sola vez, con valores fijados de antemano y sin buscar los
  mejores, para acortar el entrenamiento. En el modelo base sí se eligió la configuración con
  validación. Con más ajuste, el de lenguaje podría mejorar.
- Su validación cruzada en español se hizo una vez; la del modelo base, tres.
- Lee como máximo 256 piezas de cada correo; el modelo base lee el texto entero.
- No recibe las marcas de enlaces, correos y números en ningún idioma. El modelo base en inglés sí.
- La prueba externa se ha consultado varias veces durante el proyecto, por lo que ya no es
  completamente independiente.
- Los tiempos son orientativos: varían de una ejecución a otra.
