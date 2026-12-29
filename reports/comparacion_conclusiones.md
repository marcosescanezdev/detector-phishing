## Conclusión

**Para la demo se recomienda el modelo base.** El de lenguaje no lo supera de forma consistente, ocupa
unas 20 veces más y tarda unas 26 veces más por correo.

- **Con correos de las mismas fuentes en inglés** quedan casi empatados en el aviso «sospechoso».
  Con «phishing probable», el de lenguaje detecta más (94,1 % frente a 89,9 %).
- **Con correos de otra fuente (SpamAssassin)** gana el base. Con «phishing probable», ambos detectan
  alrededor del 80 %, pero el de lenguaje da casi cuatro veces más falsos positivos (2,6 % frente a
  0,7 %).
- **Con el phishing de Nazario, sin haberlo visto,** gana el de lenguaje: 66,7 % frente a 58,9 %. En el
  modelo base esta cifra cambió bastante según la configuración, así que conviene tomarla con cautela.
- **En español** gana el base, sobre todo con «phishing probable»: a igual tasa de falsos positivos
  (alrededor del 1 %), detecta el 77,4 % frente al 59,6 %.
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
