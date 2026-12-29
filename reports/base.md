# Modelo base: TF-IDF con regresión logística

Archivo generado por `informe_base.py`; no lo edites a mano. Umbral de aviso: 0,5.
Un guion significa que esa prueba solo contiene phishing y la métrica no se puede medir.

## Inglés

| Prueba | Variante | Precisión | Exhaustividad | F1 | Falsos positivos |
|---|---|---|---|---|---|
| Interna (mismas fuentes) | **Con marcas** (elegida) | 98,8 % | 99,0 % | 98,9 % | 1,1 % |
| Interna (mismas fuentes) | Sin marcas | 98,8 % | 98,9 % | 98,9 % | 1,1 % |
| Externa (SpamAssassin) | **Con marcas** (elegida) | 76,7 % | 95,0 % | 84,9 % | 9,5 % |
| Externa (SpamAssassin) | Sin marcas | 76,8 % | 95,5 % | 85,1 % | 9,5 % |
| Phishing de Nazario, sin haberlo visto | **Con marcas** (elegida) | – | 64,3 % | – | – |
| Phishing de Nazario, sin haberlo visto | Sin marcas | – | 64,1 % | – | – |

Los ajustes se eligieron entrenando con una fuente y validando con otra. La prueba externa no
intervino. En CEAS_08, Enron y SpamAssassin, la clase positiva incluye spam corriente.

## Español

| Prueba | Variante | Precisión | Exhaustividad | F1 | Falsos positivos |
|---|---|---|---|---|---|
| Validación cruzada (SpaPhish) | Con marcas | 96,2 % | 88,4 % | 92,2 % | 2,7 % |
| Validación cruzada (SpaPhish) | **Sin marcas** (elegida) | 95,6 % | 87,9 % | 91,6 % | 3,1 % |
| Complementaria (SpearPhishMX) | Con marcas | – | 22,5 % | – | – |
| Complementaria (SpearPhishMX) | **Sin marcas** (elegida) | – | 45,2 % | – | – |

Media de tres validaciones cruzadas de cinco partes, con 1134 correos. Los de una
misma campaña van siempre juntos (910 grupos). No hay prueba externa completa:
los falsos positivos solo se han medido con correos de la misma fuente.
