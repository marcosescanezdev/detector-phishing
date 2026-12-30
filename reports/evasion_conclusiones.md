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
