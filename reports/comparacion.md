# Modelo base frente a modelo de lenguaje

Archivo generado por `informe_comparacion.py`; no lo edites a mano.

- **Base:** TF-IDF con regresión logística, un modelo por idioma.
- **Lenguaje:** `multilingual-e5-small` adaptado, uno solo para los dos idiomas.

Los dos usan los mismos correos, los mismos cortes y las mismas reglas para elegir el umbral. Un
guion significa que esa prueba solo contiene phishing y la métrica no se puede medir.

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

## Inglés

| Prueba | Aviso | Modelo | Precisión | Exhaustividad | F1 | Falsos positivos |
|---|---|---|---|---|---|---|
| Interna (mismas fuentes) | Sospechoso | Base | 98,3 % | 98,6 % | 98,5 % | 1,5 % |
| Interna (mismas fuentes) | Sospechoso | Lenguaje | 98,8 % | 98,4 % | 98,6 % | 1,1 % |
| Interna (mismas fuentes) | Phishing probable | Base | 99,8 % | 89,9 % | 94,6 % | 0,2 % |
| Interna (mismas fuentes) | Phishing probable | Lenguaje | 99,7 % | 94,1 % | 96,8 % | 0,3 % |
| Externa (SpamAssassin) | Sospechoso | Base | 82,1 % | 95,0 % | 88,0 % | 6,8 % |
| Externa (SpamAssassin) | Sospechoso | Lenguaje | 79,8 % | 92,9 % | 85,8 % | 7,8 % |
| Externa (SpamAssassin) | Sospechoso | Lenguaje (8 bits) | 82,0 % | 90,1 % | 85,9 % | 6,5 % |
| Externa (SpamAssassin) | Phishing probable | Base | 97,5 % | 80,1 % | 87,9 % | 0,7 % |
| Externa (SpamAssassin) | Phishing probable | Lenguaje | 91,1 % | 81,5 % | 86,1 % | 2,6 % |
| Externa (SpamAssassin) | Phishing probable | Lenguaje (8 bits) | 92,1 % | 72,9 % | 81,4 % | 2,1 % |
| Phishing de Nazario, sin haberlo visto | Sospechoso | Base | – | 58,9 % | – | – |
| Phishing de Nazario, sin haberlo visto | Sospechoso | Lenguaje | – | 66,7 % | – | – |
| Phishing de Nazario, sin haberlo visto | Phishing probable | Base | – | 21,8 % | – | – |
| Phishing de Nazario, sin haberlo visto | Phishing probable | Lenguaje | – | 38,2 % | – | – |

## Español

| Prueba | Aviso | Modelo | Precisión | Exhaustividad | F1 | Falsos positivos |
|---|---|---|---|---|---|---|
| Validación cruzada (SpaPhish) | Sospechoso | Base | 95,3 % | 87,9 % | 91,5 % | 3,3 % |
| Validación cruzada (SpaPhish) | Sospechoso | Lenguaje | 90,5 % | 90,7 % | 90,6 % | 7,3 % |
| Validación cruzada (SpaPhish) | Phishing probable | Base | 98,4 % | 77,4 % | 86,6 % | 1,0 % |
| Validación cruzada (SpaPhish) | Phishing probable | Lenguaje | 98,0 % | 59,6 % | 74,1 % | 0,9 % |
| Complementaria (SpearPhishMX) | Sospechoso | Base | – | 49,6 % | – | – |
| Complementaria (SpearPhishMX) | Sospechoso | Lenguaje | – | 22,5 % | – | – |
| Complementaria (SpearPhishMX) | Sospechoso | Lenguaje (8 bits) | – | 16,2 % | – | – |
| Complementaria (SpearPhishMX) | Phishing probable | Base | – | 13,8 % | – | – |
| Complementaria (SpearPhishMX) | Phishing probable | Lenguaje | – | 6,3 % | – | – |
| Complementaria (SpearPhishMX) | Phishing probable | Lenguaje (8 bits) | – | 3,7 % | – | – |

## Coste en el navegador

| | Base | Lenguaje (8 bits) |
|---|---|---|
| Tamaño en disco | 1,7 MB (los dos idiomas) | 33,0 MB |
| Tiempo por correo en este procesador | 0,7 ms | 18,8 ms |

El vocabulario del modelo de lenguaje se recortó de 250.037 a 23054
piezas. Pasarlo a 8 bits conserva el mismo aviso en el 97,9 % de los
correos de la prueba externa en inglés y en el 92,3 % de la
complementaria en español.
