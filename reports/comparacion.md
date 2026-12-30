# Modelo base frente a modelo de lenguaje

Archivo generado por `informe_comparacion.py`; no lo edites a mano.

- **Base:** TF-IDF con regresión logística, un modelo por idioma.
- **Lenguaje:** `multilingual-e5-small` adaptado, uno solo para los dos idiomas.

Los dos usan los mismos correos, los mismos cortes y las mismas reglas para elegir el umbral. Un
guion significa que esa prueba solo contiene phishing y la métrica no se puede medir.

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

## Inglés

| Prueba | Aviso | Modelo | Precisión | Exhaustividad | F1 | Falsos positivos |
|---|---|---|---|---|---|---|
| Interna (mismas fuentes) | Sospechoso | Base | 98,6 % | 98,8 % | 98,7 % | 1,3 % |
| Interna (mismas fuentes) | Sospechoso | Lenguaje | 98,8 % | 98,4 % | 98,6 % | 1,1 % |
| Interna (mismas fuentes) | Phishing probable | Base | 99,8 % | 92,8 % | 96,2 % | 0,2 % |
| Interna (mismas fuentes) | Phishing probable | Lenguaje | 99,7 % | 94,1 % | 96,8 % | 0,3 % |
| Externa (SpamAssassin) | Sospechoso | Base | 80,3 % | 94,4 % | 86,8 % | 7,6 % |
| Externa (SpamAssassin) | Sospechoso | Lenguaje | 79,8 % | 92,9 % | 85,8 % | 7,8 % |
| Externa (SpamAssassin) | Sospechoso | Lenguaje (8 bits) | 82,0 % | 90,1 % | 85,9 % | 6,5 % |
| Externa (SpamAssassin) | Phishing probable | Base | 96,7 % | 77,0 % | 85,7 % | 0,9 % |
| Externa (SpamAssassin) | Phishing probable | Lenguaje | 91,1 % | 81,5 % | 86,1 % | 2,6 % |
| Externa (SpamAssassin) | Phishing probable | Lenguaje (8 bits) | 92,1 % | 72,9 % | 81,4 % | 2,1 % |
| Phishing de Nazario, sin haberlo visto | Sospechoso | Base | – | 51,1 % | – | – |
| Phishing de Nazario, sin haberlo visto | Sospechoso | Lenguaje | – | 66,7 % | – | – |
| Phishing de Nazario, sin haberlo visto | Phishing probable | Base | – | 18,6 % | – | – |
| Phishing de Nazario, sin haberlo visto | Phishing probable | Lenguaje | – | 38,2 % | – | – |

## Español

| Prueba | Aviso | Modelo | Precisión | Exhaustividad | F1 | Falsos positivos |
|---|---|---|---|---|---|---|
| Validación cruzada (SpaPhish) | Sospechoso | Base | 95,0 % | 87,6 % | 91,1 % | 3,5 % |
| Validación cruzada (SpaPhish) | Sospechoso | Lenguaje | 90,5 % | 90,7 % | 90,6 % | 7,3 % |
| Validación cruzada (SpaPhish) | Phishing probable | Base | 98,4 % | 76,3 % | 85,9 % | 0,9 % |
| Validación cruzada (SpaPhish) | Phishing probable | Lenguaje | 98,0 % | 59,6 % | 74,1 % | 0,9 % |
| Complementaria (SpearPhishMX) | Sospechoso | Base | – | 49,5 % | – | – |
| Complementaria (SpearPhishMX) | Sospechoso | Lenguaje | – | 22,5 % | – | – |
| Complementaria (SpearPhishMX) | Sospechoso | Lenguaje (8 bits) | – | 16,2 % | – | – |
| Complementaria (SpearPhishMX) | Phishing probable | Base | – | 13,3 % | – | – |
| Complementaria (SpearPhishMX) | Phishing probable | Lenguaje | – | 6,3 % | – | – |
| Complementaria (SpearPhishMX) | Phishing probable | Lenguaje (8 bits) | – | 3,7 % | – | – |

## Coste en el navegador

| | Base | Lenguaje (8 bits) |
|---|---|---|
| Tamaño en disco | 1,6 MB (los dos idiomas) | 33,0 MB |
| Tiempo por correo en este procesador | 1,2 ms | 18,8 ms |

El vocabulario del modelo de lenguaje se recortó de 250.037 a 23054
piezas. Pasarlo a 8 bits conserva el mismo aviso en el 97,9 % de los
correos de la prueba externa en inglés y en el 92,3 % de la
complementaria en español.
