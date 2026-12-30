# Cómo engañarlo

Archivo generado por `informe_evasion.py`; no lo edites a mano.

El detector suma el peso de todas las palabras. Un atacante puede diluir su estafa añadiendo texto
normal. Aquí se mide cuánto funciona y si una defensa sencilla lo evita.

![Phishing detectado según las palabras añadidas, con y sin defensa](evasion.svg)

## Conclusión

- **El ataque funciona, y mucho.** Con 100 palabras añadidas, la detección baja del 94,4 % al 44,8 %
  en inglés (SpamAssassin) y del 87,4 % al 39,8 % en español. Con 400 casi no detecta nada. Da igual
  ponerlas al final que repartirlas.
- **Puntuar por fragmentos frena el ataque sencillo.** Con 400 palabras al final sigue detectando el
  90,8 % en inglés y el 74,6 % en español.
- **No frena a quien conoce la defensa.** Si reparte 400 palabras por todo el correo, la detección cae
  al 52,8 % y al 19,1 %. Es más que sin defensa (6,1 % y 0,8 %), pero en español, con solo 50
  palabras repartidas, detecta menos que sin ella: 59,0 % frente a 63,9 %.
- **Tiene un coste.** En inglés, con otra fuente, los falsos positivos suben del 7,6 % al 13,3 %, y los
  de «phishing probable», del 0,9 % al 4,1 %. En español detecta menos sin ataque: 80,5 % frente a
  87,4 %, y en el phishing dirigido, 13,7 % frente a 49,5 %.

**Por eso la defensa no se incorpora a la demo:** empeora demasiado el uso normal.

## Cómo se midió

- El texto añadido sale de correos legítimos de entrenamiento. El modelo ya los conoce como legítimos,
  así que es un ataque favorable al atacante.
- Se probaron fragmentos de 50, 100 y 200 palabras. Los de 50, elegidos con validación en inglés, se
  usaron también en español.
- Los umbrales de la defensa se eligieron con validación para no superar los falsos positivos del
  modelo base. En la prueba externa sí los supera, por lo que ahí la comparación no es a igual coste.
- En español, el umbral de cada parte se elige con las otras cuatro. Se hizo una sola validación
  cruzada, así que las cifras sin ataque varían unas décimas respecto al informe del modelo base.
- El ataque es automático. No se comprobó si una persona seguiría cayendo en la estafa con ese texto.

## Falsos positivos

| Prueba | Aviso | Sin defensa | Por fragmentos |
| --- | --- | --- | --- |
| Inglés, otra fuente | Sospechoso | 7,6 % | 13,3 % |
| Inglés, otra fuente | Phishing probable | 0,9 % | 4,1 % |
| Español, validación cruzada | Sospechoso | 3,4 % | 3,3 % |
| Español, validación cruzada | Phishing probable | 1,1 % | 1,1 % |

## Phishing detectado, aviso «sospechoso»

| Prueba | Texto añadido | Defensa | 0 palabras | 50 palabras | 100 palabras | 200 palabras | 400 palabras |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Inglés, otra fuente | al final | Sin defensa | 94,4 % | 64,6 % | 44,8 % | 22,5 % | 5,6 % |
| Inglés, otra fuente | al final | Por fragmentos | 94,7 % | 90,1 % | 90,2 % | 90,6 % | 90,8 % |
| Inglés, otra fuente | intercalado | Sin defensa | 94,4 % | 66,9 % | 45,7 % | 24,2 % | 6,1 % |
| Inglés, otra fuente | intercalado | Por fragmentos | 94,7 % | 79,3 % | 72,2 % | 63,4 % | 52,8 % |
| Inglés, solo phishing (Nazario) | al final | Sin defensa | 51,1 % | 12,0 % | 4,4 % | 1,2 % | 0,3 % |
| Inglés, solo phishing (Nazario) | al final | Por fragmentos | 45,9 % | 42,1 % | 42,3 % | 44,3 % | 46,1 % |
| Inglés, solo phishing (Nazario) | intercalado | Sin defensa | 51,1 % | 12,2 % | 4,7 % | 1,1 % | 0,3 % |
| Inglés, solo phishing (Nazario) | intercalado | Por fragmentos | 45,9 % | 29,5 % | 26,3 % | 22,5 % | 22,2 % |
| Español, validación cruzada | al final | Sin defensa | 87,4 % | 63,3 % | 39,8 % | 8,3 % | 0,8 % |
| Español, validación cruzada | al final | Por fragmentos | 80,5 % | 74,6 % | 74,6 % | 73,0 % | 74,6 % |
| Español, validación cruzada | intercalado | Sin defensa | 87,4 % | 63,9 % | 39,1 % | 8,3 % | 0,8 % |
| Español, validación cruzada | intercalado | Por fragmentos | 80,5 % | 59,0 % | 46,0 % | 32,9 % | 19,1 % |
| Español, solo phishing dirigido | al final | Sin defensa | 49,5 % | 4,5 % | 1,3 % | 0,2 % | 0,1 % |
| Español, solo phishing dirigido | al final | Por fragmentos | 13,7 % | 5,5 % | 5,4 % | 5,3 % | 5,5 % |
| Español, solo phishing dirigido | intercalado | Sin defensa | 49,5 % | 4,5 % | 1,3 % | 0,2 % | 0,1 % |
| Español, solo phishing dirigido | intercalado | Por fragmentos | 13,7 % | 2,5 % | 2,0 % | 1,9 % | 2,0 % |

## Phishing detectado, aviso «phishing probable»

| Prueba | Texto añadido | Defensa | 0 palabras | 50 palabras | 100 palabras | 200 palabras | 400 palabras |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Inglés, otra fuente | al final | Sin defensa | 77,0 % | 33,0 % | 17,4 % | 5,7 % | 1,4 % |
| Inglés, otra fuente | al final | Por fragmentos | 74,4 % | 69,9 % | 70,2 % | 70,3 % | 70,2 % |
| Inglés, otra fuente | intercalado | Sin defensa | 77,0 % | 35,5 % | 18,6 % | 5,6 % | 1,4 % |
| Inglés, otra fuente | intercalado | Por fragmentos | 74,4 % | 49,2 % | 38,1 % | 27,8 % | 18,9 % |
| Inglés, solo phishing (Nazario) | al final | Sin defensa | 18,6 % | 1,4 % | 0,4 % | 0,2 % | 0,0 % |
| Inglés, solo phishing (Nazario) | al final | Por fragmentos | 18,0 % | 17,0 % | 17,1 % | 17,1 % | 18,2 % |
| Inglés, solo phishing (Nazario) | intercalado | Sin defensa | 18,6 % | 1,9 % | 0,5 % | 0,3 % | 0,0 % |
| Inglés, solo phishing (Nazario) | intercalado | Por fragmentos | 18,0 % | 8,4 % | 6,9 % | 5,2 % | 4,5 % |
| Español, validación cruzada | al final | Sin defensa | 77,7 % | 44,8 % | 18,5 % | 2,6 % | 0,4 % |
| Español, validación cruzada | al final | Por fragmentos | 71,8 % | 66,9 % | 67,3 % | 65,9 % | 66,7 % |
| Español, validación cruzada | intercalado | Sin defensa | 77,7 % | 44,0 % | 17,2 % | 2,4 % | 0,4 % |
| Español, validación cruzada | intercalado | Por fragmentos | 71,8 % | 45,6 % | 29,4 % | 18,7 % | 7,5 % |
| Español, solo phishing dirigido | al final | Sin defensa | 13,3 % | 0,6 % | 0,1 % | 0,0 % | 0,1 % |
| Español, solo phishing dirigido | al final | Por fragmentos | 5,0 % | 1,8 % | 1,9 % | 1,8 % | 2,0 % |
| Español, solo phishing dirigido | intercalado | Sin defensa | 13,3 % | 0,6 % | 0,1 % | 0,0 % | 0,1 % |
| Español, solo phishing dirigido | intercalado | Por fragmentos | 5,0 % | 0,8 % | 0,4 % | 0,5 % | 0,1 % |
