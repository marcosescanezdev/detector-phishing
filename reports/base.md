# Modelo base: TF-IDF con regresión logística

Archivo generado por `informe_base.py`; no lo edites a mano.
Un guion significa que esa prueba solo contiene phishing y la métrica no se puede medir.

El detector da tres respuestas: *sin señales claras*, *sospechoso* y *phishing probable*. El
umbral más alto se eligió con datos de entrenamiento para limitar los falsos positivos al 5 % en
inglés (validando con fuentes no vistas) y al 1 % en español (validación cruzada).

## Inglés

| Prueba | Aviso | Precisión | Exhaustividad | F1 | Falsos positivos |
|---|---|---|---|---|---|
| Interna (mismas fuentes) | Sospechoso (≥ 0,50) | 98,3 % | 98,6 % | 98,5 % | 1,5 % |
| Interna (mismas fuentes) | Phishing probable (≥ 0,95) | 99,8 % | 89,9 % | 94,6 % | 0,2 % |
| Externa (SpamAssassin) | Sospechoso (≥ 0,50) | 82,1 % | 95,0 % | 88,0 % | 6,8 % |
| Externa (SpamAssassin) | Phishing probable (≥ 0,95) | 97,5 % | 80,1 % | 87,9 % | 0,7 % |
| Phishing de Nazario, sin haberlo visto | Sospechoso (≥ 0,50) | – | 58,9 % | – | – |
| Phishing de Nazario, sin haberlo visto | Phishing probable (≥ 0,95) | – | 21,8 % | – | – |

En CEAS_08, Enron y SpamAssassin, la clase positiva incluye spam corriente. Nazario es la única
fuente que solo contiene phishing.

## Español

| Prueba | Aviso | Precisión | Exhaustividad | F1 | Falsos positivos |
|---|---|---|---|---|---|
| Validación cruzada (SpaPhish) | Sospechoso (≥ 0,50) | 95,3 % | 87,9 % | 91,5 % | 3,3 % |
| Validación cruzada (SpaPhish) | Phishing probable (≥ 0,77) | 98,4 % | 77,4 % | 86,6 % | 1,0 % |
| Complementaria (SpearPhishMX) | Sospechoso (≥ 0,50) | – | 49,6 % | – | – |
| Complementaria (SpearPhishMX) | Phishing probable (≥ 0,77) | – | 13,8 % | – | – |

Validación cruzada de cinco partes repetida tres veces, con 1134 correos. Los de
una misma campaña van siempre juntos (911 grupos). No hay prueba externa
completa: los falsos positivos solo se han medido con correos de la misma fuente.

## Comparación de configuraciones (umbral 0,50)

### Inglés

| Prueba | Configuración | Precisión | Exhaustividad | F1 | Falsos positivos |
|---|---|---|---|---|---|
| Interna (mismas fuentes) | con marcas | 98,8 % | 98,7 % | 98,8 % | 1,1 % |
| Interna (mismas fuentes) | sin marcas | 98,3 % | 98,5 % | 98,4 % | 1,5 % |
| Interna (mismas fuentes) | **final** (con marcas, vocabulario limpio) | 98,3 % | 98,6 % | 98,5 % | 1,5 % |
| Externa (SpamAssassin) | con marcas | 79,0 % | 95,3 % | 86,3 % | 8,4 % |
| Externa (SpamAssassin) | sin marcas | 75,2 % | 92,2 % | 82,9 % | 10,0 % |
| Externa (SpamAssassin) | **final** (con marcas, vocabulario limpio) | 82,1 % | 95,0 % | 88,0 % | 6,8 % |
| Phishing de Nazario, sin haberlo visto | con marcas | – | 61,4 % | – | – |
| Phishing de Nazario, sin haberlo visto | sin marcas | – | 56,7 % | – | – |
| Phishing de Nazario, sin haberlo visto | **final** (con marcas, vocabulario limpio) | – | 58,9 % | – | – |

### Español

| Prueba | Configuración | Precisión | Exhaustividad | F1 | Falsos positivos |
|---|---|---|---|---|---|
| Validación cruzada (SpaPhish) | con marcas | 96,9 % | 89,6 % | 93,1 % | 2,2 % |
| Validación cruzada (SpaPhish) | sin marcas | 96,3 % | 88,6 % | 92,3 % | 2,7 % |
| Validación cruzada (SpaPhish) | **final** (sin marcas, vocabulario limpio) | 95,3 % | 87,9 % | 91,5 % | 3,3 % |
| Complementaria (SpearPhishMX) | con marcas | – | 20,3 % | – | – |
| Complementaria (SpearPhishMX) | sin marcas | – | 45,7 % | – | – |
| Complementaria (SpearPhishMX) | **final** (sin marcas, vocabulario limpio) | – | 49,6 % | – | – |

Limpiar el vocabulario no mejora la validación. Se hace para no publicar nombres de personas y
para que el modelo no se apoye en pistas del archivo de origen.

## Dónde falla (umbral 0,50)

### Inglés, prueba externa

| Tipo de correo | Falsas alarmas | Phishing no detectado |
|---|---|---|
| Hasta 50 palabras | 14,6 % (78 de 533) | 9,1 % (8 de 88) |
| De 51 a 150 | 4,6 % (66 de 1433) | 3,9 % (15 de 381) |
| De 151 a 400 | 4,2 % (60 de 1426) | 6,2 % (29 de 470) |
| Más de 400 | 11,5 % (68 de 592) | 3,8 % (14 de 372) |
| Idioma no reconocido | 13,1 % (33 de 251) | 2,4 % (4 de 166) |
| Idioma reconocido | 6,4 % (239 de 3733) | 5,4 % (62 de 1145) |

### Español, validación cruzada

| Tipo de correo | Falsas alarmas | Phishing no detectado |
|---|---|---|
| Hasta 50 palabras | 10,9 % (5 de 46) | 7,8 % (8 de 102) |
| De 51 a 150 | 3,3 % (9 de 271) | 8,1 % (24 de 296) |
| De 151 a 400 | 1,6 % (4 de 256) | 27,3 % (21 de 77) |
| Más de 400 | 0,0 % (0 de 68) | 22,2 % (4 de 18) |
| Idioma no reconocido | 5,0 % (1 de 20) | 9,1 % (2 de 22) |
| Idioma reconocido | 2,7 % (17 de 621) | 11,7 % (55 de 471) |

Al revisar los errores uno a uno se ve que:

- En inglés, varias de las falsas alarmas más seguras son boletines en alemán. También confunde
  bromas y titulares cortos.
- En español confunde avisos reales de entrega, recibos de pago y códigos de seguridad con las
  estafas que los imitan.
- Se le escapan estafas con tono de conversación, sin urgencia ni enlaces, y las ofertas de
  crédito o inversión.
