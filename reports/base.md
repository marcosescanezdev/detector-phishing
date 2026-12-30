# Modelo base: TF-IDF con regresión logística

Archivo generado por `informe_base.py`; no lo edites a mano.
Un guion significa que esa prueba solo contiene phishing y la métrica no se puede medir.

El detector da tres respuestas: *sin señales claras*, *sospechoso* y *phishing probable*. El
umbral más alto se eligió con datos de entrenamiento para limitar los falsos positivos al 5 % en
inglés (validando con fuentes no vistas) y al 1 % en español (validación cruzada).

## Inglés

| Prueba | Aviso | Precisión | Exhaustividad | F1 | Falsos positivos |
|---|---|---|---|---|---|
| Interna (mismas fuentes) | Sospechoso (≥ 0,50) | 98,6 % | 98,8 % | 98,7 % | 1,3 % |
| Interna (mismas fuentes) | Phishing probable (≥ 0,93) | 99,8 % | 92,8 % | 96,2 % | 0,2 % |
| Externa (SpamAssassin) | Sospechoso (≥ 0,50) | 80,3 % | 94,4 % | 86,8 % | 7,6 % |
| Externa (SpamAssassin) | Phishing probable (≥ 0,93) | 96,7 % | 77,0 % | 85,7 % | 0,9 % |
| Phishing de Nazario, sin haberlo visto | Sospechoso (≥ 0,50) | – | 51,1 % | – | – |
| Phishing de Nazario, sin haberlo visto | Phishing probable (≥ 0,93) | – | 18,6 % | – | – |

En CEAS_08, Enron y SpamAssassin, la clase positiva incluye spam corriente. Nazario es la única
fuente que solo contiene phishing.

## Español

| Prueba | Aviso | Precisión | Exhaustividad | F1 | Falsos positivos |
|---|---|---|---|---|---|
| Validación cruzada (SpaPhish) | Sospechoso (≥ 0,50) | 95,0 % | 87,6 % | 91,1 % | 3,5 % |
| Validación cruzada (SpaPhish) | Phishing probable (≥ 0,78) | 98,4 % | 76,3 % | 85,9 % | 0,9 % |
| Complementaria (SpearPhishMX) | Sospechoso (≥ 0,50) | – | 49,5 % | – | – |
| Complementaria (SpearPhishMX) | Phishing probable (≥ 0,78) | – | 13,3 % | – | – |

Validación cruzada de cinco partes repetida tres veces, con 1134 correos. Los de
una misma campaña van siempre juntos (911 grupos). No hay prueba externa
completa: los falsos positivos solo se han medido con correos de la misma fuente. Los de «phishing
probable» son algo optimistas, porque el umbral se eligió con esas mismas predicciones.

## Comparación de configuraciones (umbral 0,50)

### Inglés

| Prueba | Configuración | Precisión | Exhaustividad | F1 | Falsos positivos |
|---|---|---|---|---|---|
| Interna (mismas fuentes) | con marcas | 98,8 % | 98,7 % | 98,8 % | 1,1 % |
| Interna (mismas fuentes) | sin marcas | 98,3 % | 98,5 % | 98,4 % | 1,5 % |
| Interna (mismas fuentes) | **final** (con marcas, vocabulario limpio) | 98,6 % | 98,8 % | 98,7 % | 1,3 % |
| Externa (SpamAssassin) | con marcas | 79,0 % | 95,3 % | 86,3 % | 8,4 % |
| Externa (SpamAssassin) | sin marcas | 75,2 % | 92,2 % | 82,9 % | 10,0 % |
| Externa (SpamAssassin) | **final** (con marcas, vocabulario limpio) | 80,3 % | 94,4 % | 86,8 % | 7,6 % |
| Phishing de Nazario, sin haberlo visto | con marcas | – | 61,4 % | – | – |
| Phishing de Nazario, sin haberlo visto | sin marcas | – | 56,7 % | – | – |
| Phishing de Nazario, sin haberlo visto | **final** (con marcas, vocabulario limpio) | – | 51,1 % | – | – |

### Español

| Prueba | Configuración | Precisión | Exhaustividad | F1 | Falsos positivos |
|---|---|---|---|---|---|
| Validación cruzada (SpaPhish) | con marcas | 96,9 % | 89,6 % | 93,1 % | 2,2 % |
| Validación cruzada (SpaPhish) | sin marcas | 96,3 % | 88,6 % | 92,3 % | 2,7 % |
| Validación cruzada (SpaPhish) | **final** (sin marcas, vocabulario limpio) | 95,0 % | 87,6 % | 91,1 % | 3,5 % |
| Complementaria (SpearPhishMX) | con marcas | – | 20,3 % | – | – |
| Complementaria (SpearPhishMX) | sin marcas | – | 45,7 % | – | – |
| Complementaria (SpearPhishMX) | **final** (sin marcas, vocabulario limpio) | – | 49,5 % | – | – |

Limpiar el vocabulario tiene un coste: detecta menos phishing de Nazario. Se hace para no publicar
nombres de personas y para que el modelo no se apoye en pistas del archivo de origen.

## Dónde falla (umbral 0,50)

### Inglés, prueba externa

| Tipo de correo | Falsas alarmas | Phishing no detectado |
|---|---|---|
| Hasta 50 palabras | 19,9 % (106 de 533) | 4,5 % (4 de 88) |
| De 51 a 150 | 5,8 % (83 de 1433) | 3,4 % (13 de 381) |
| De 151 a 400 | 3,9 % (55 de 1426) | 7,4 % (35 de 470) |
| Más de 400 | 10,1 % (60 de 592) | 5,6 % (21 de 372) |
| Idioma no reconocido | 19,1 % (48 de 251) | 1,8 % (3 de 166) |
| Idioma reconocido | 6,9 % (256 de 3733) | 6,1 % (70 de 1145) |

### Español, validación cruzada

| Tipo de correo | Falsas alarmas | Phishing no detectado |
|---|---|---|
| Hasta 50 palabras | 13,0 % (6 de 46) | 7,8 % (8 de 102) |
| De 51 a 150 | 3,7 % (10 de 271) | 8,1 % (24 de 296) |
| De 151 a 400 | 1,6 % (4 de 256) | 28,6 % (22 de 77) |
| Más de 400 | 0,0 % (0 de 68) | 22,2 % (4 de 18) |
| Idioma no reconocido | 10,0 % (2 de 20) | 9,1 % (2 de 22) |
| Idioma reconocido | 2,9 % (18 de 621) | 11,9 % (56 de 471) |

Al revisar los errores uno a uno, antes de quitar los últimos nombres de personas, se vio que:

- En inglés, varias de las falsas alarmas más seguras son boletines en alemán. También confunde
  bromas y titulares cortos.
- En español confunde avisos reales de entrega, recibos de pago y códigos de seguridad con las
  estafas que los imitan.
- Se le escapan estafas con tono de conversación, sin urgencia ni enlaces, y las ofertas de
  crédito o inversión.
