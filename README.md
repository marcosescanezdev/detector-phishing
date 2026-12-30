# Detector de phishing explicable

Clasifica un correo en **español o inglés** y señala qué palabras y frases lo hacen sospechoso. La demo funciona entera en el navegador, sin servidor: el texto que pegas no sale de tu equipo.

**[Probar la demo](https://marcosescanezdev.github.io/detector-phishing/)**

![Demo con un correo falso de un banco, marcado como phishing probable y con las palabras sospechosas señaladas](docs/captura.jpg)

## Resultados

Medidos con correos que el modelo no había visto al entrenar. El detector tiene dos niveles de aviso; esta tabla corresponde al primero, «sospechoso».

| Prueba | Precisión | Exhaustividad | F1 | Falsos positivos |
|---|---|---|---|---|
| Inglés, mismas fuentes | 98,6 % | 98,8 % | 98,7 % | 1,3 % |
| Inglés, otra fuente (SpamAssassin) | 80,3 % | 94,4 % | 86,8 % | 7,6 % |
| Inglés, phishing de una colección no vista (Nazario) | – | 51,1 % | – | – |
| Español, validación cruzada (SpaPhish) | 95,0 % | 87,6 % | 91,1 % | 3,5 % |
| Español, phishing dirigido (SpearPhishMX) | – | 49,5 % | – | – |

El guion indica que la prueba solo contiene phishing y esa métrica no se puede medir.

**En inglés, la clase positiva mezcla spam y phishing**, salvo en la prueba de Nazario. El 98,7 % mide sobre todo si reconoce correo no deseado; el 51,1 % es la mejor referencia para el phishing.

**La lectura importante es la caída entre la primera fila y las demás.** Con correos parecidos a los de entrenamiento casi acierta siempre; con phishing distinto, se le escapa cerca de la mitad.

El segundo nivel, «phishing probable», avisa menos y se equivoca menos: 0,9 % de falsos positivos con otra fuente en inglés y en la validación en español. Este último es algo optimista, porque el umbral se eligió con esas mismas predicciones. Todas las cifras, con ambos niveles, están en [reports/base.md](reports/base.md).

## Cómo funciona

1. **Limpieza.** Unifica el formato de todas las fuentes y sustituye enlaces, direcciones y números por marcas.
2. **Idioma.** Lo detecta con palabras muy frecuentes y elige el modelo correspondiente.
3. **Puntuación.** TF-IDF con regresión logística sobre palabras y parejas de palabras.
4. **Explicación.** La puntuación es una suma, así que se reparte de forma exacta entre las palabras del correo.

### Decisiones principales

| Decisión | Motivo |
|---|---|
| Quitar duplicados antes de separar entrenamiento y prueba | De 79.510 correos quedan 64.509. Si una copia cae en cada lado, el resultado parece mejor de lo que es |
| Validar con fuentes no vistas y agrupar campañas | Mide si reconoce phishing nuevo, no si recuerda el que ya vio |
| Un modelo por idioma | Hay muchos menos correos en español y sus señales son distintas |
| No usar las marcas de enlaces en español | En esos datos, un enlace parecía señal de correo legítimo: un defecto de la recopilación, fácil de explotar |
| Quitar nombres de personas del vocabulario | La demo publica sus palabras. Cuesta algo de detección: en Nazario, un 51,1 % frente al 61,4 % sin limpiar |
| Modelo sencillo en la demo | Un modelo de lenguaje pequeño no lo superó de forma consistente |

### Comparación con un modelo de lenguaje

Adapté `multilingual-e5-small` a esta tarea, recorté su vocabulario y lo reduje a 8 bits para que cupiera en una web.

| | Modelo base | Modelo de lenguaje |
|---|---|---|
| F1 en inglés, otra fuente | **86,8 %** | 85,8 % |
| Phishing de Nazario detectado | 51,1 % | **66,7 %** |
| F1 en español | **91,1 %** | 90,6 % |
| Phishing dirigido en español detectado | **49,5 %** | 22,5 % |
| Tamaño | **1,6 MB** | 33,0 MB |

Las cifras de acierto son del modelo completo; el tamaño, de la versión de 8 bits, que acierta algo menos. El modelo de lenguaje se entrenó una sola vez y sin buscar los mejores ajustes, así que tiene margen de mejora. Detalles en [reports/comparacion.md](reports/comparacion.md).

## Cómo engañarlo

El modelo reparte el peso entre todas las palabras, así que un atacante puede diluir su estafa añadiendo texto normal. Medí cuánto funciona y probé una defensa: puntuar el correo en fragmentos de 50 palabras y quedarse con el más sospechoso.

![Phishing detectado según las palabras añadidas, con y sin defensa, en inglés y en español](reports/evasion.svg)

- **El ataque funciona.** Con 100 palabras añadidas al final, la detección baja del 94,4 % al 44,8 % en inglés y del 87,4 % al 39,8 % en español.
- **La defensa frena el ataque sencillo, pero no a quien la conoce.** Con 400 palabras al final sigue detectando el 90,8 % en inglés. Si se reparten por todo el correo, el 52,8 %.
- **No la uso en la demo, porque empeora el uso normal.** En inglés, los falsos positivos suben del 7,6 % al 13,3 %. En español, el phishing dirigido detectado baja del 49,5 % al 13,7 %.

El método y todas las cifras están en [reports/evasion.md](reports/evasion.md).

## Limitaciones y errores

- **«Sin señales claras» no significa seguro.** Se le escapan estafas con tono de conversación, sin urgencia ni enlaces, y ofertas de crédito o inversión.
- **Se le puede engañar con texto normal.** Al pegar una vez un correo de trabajo al final del ejemplo en inglés, la puntuación baja de 99 a 14; en español, de 98 a 82. Es la debilidad más seria frente a un atacante, y está medida en [Cómo engañarlo](#cómo-engañarlo).
- **Falsas alarmas.** Confunde avisos reales de entrega, recibos y códigos de seguridad con las estafas que los imitan. En inglés falla más con mensajes cortos: marca por error el 19,9 % de los legítimos de hasta 50 palabras.
- **Correos largos en español.** No detecta el 28,6 % del phishing de entre 151 y 400 palabras.
- **Pocos datos en español.** Se entrena con 1.134 correos y no hay otra fuente completa para medir sus falsos positivos.
- **En inglés aprende también de spam.** Entre sus señales más fuertes hay términos como «replica watches» o «viagra». CEAS_08 y Enron, las dos fuentes principales, mezclan spam corriente y phishing.
- **Datos antiguos.** CEAS_08 es de 2008 y los correos de Enron son aún anteriores. No se ha probado con phishing reciente ni escrito con IA.
- **Solo lee texto.** No comprueba remitente, adjuntos ni destino de los enlaces.
- **La puntuación no es una probabilidad.** Ordena los correos por sospecha, pero no está calibrada.
- **La prueba externa ya no es del todo independiente.** La consulté varias veces durante el desarrollo.

Es un proyecto de aprendizaje, no una herramienta de seguridad.

## Uso

### Ver la demo

Solo hace falta Python. Desde la carpeta del proyecto:

```powershell
python -m http.server 8000 --bind 127.0.0.1 -d docs
```

Después abre <http://localhost:8000>. No funciona abriendo `index.html` directamente, porque el navegador bloquea la carga del modelo.

### Reproducir el entrenamiento

Necesita Python 3.11 o posterior. Los correos no están en el repositorio; [data/README.md](data/README.md) explica cómo obtenerlos.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"

python -m detector_phishing.datos.descarga
python -m detector_phishing.datos.preparar
python -m detector_phishing.datos.agrupar
python -m detector_phishing.modelos.entrenar_base en
python -m detector_phishing.modelos.entrenar_base es
python -m detector_phishing.modelos.informe_base
python -m detector_phishing.modelos.exportar_web
python -m detector_phishing.modelos.evasion
python -m detector_phishing.modelos.informe_evasion
```

El modelo de lenguaje es opcional. Necesita PyTorch, instalado según tu tarjeta gráfica, `pip install -e ".[lenguaje]"` y los archivos de [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small) en `models/e5-small-original/`.

```powershell
python -m detector_phishing.modelos.entrenar_lenguaje
python -m detector_phishing.modelos.exportar_lenguaje
python -m detector_phishing.modelos.informe_comparacion
```

### Pruebas

```powershell
pytest
ruff check .
```

Con Node.js instalado, `pytest` comprueba también que la demo en JavaScript da el mismo resultado que Python. Lo verifiqué además con 7.400 correos de los datos: mismo aviso y mismas palabras en todos.

## Estructura

```text
data/       Fuentes, licencias y cómo obtener los correos (no se incluyen)
docs/       Demo web, lista para GitHub Pages
reports/    Resultados generados por el código
src/        Limpieza, entrenamiento, evaluación y explicación
tests/      Pruebas
```

## Datos y licencias

El código tiene [licencia MIT](LICENSE). La fuente Archivo de la demo tiene su propia licencia, [OFL 1.1](docs/fuentes/OFL.txt).

Las tres recopilaciones de correos tienen licencia CC BY 4.0. El repositorio no incluye ningún correo: la demo solo publica palabras con su peso.

- Champa, Rabbi y Zibran, [*Phishing Email Curated Datasets*](https://doi.org/10.5281/zenodo.8339691)
- Bustio-Martínez et al., [*SpaPhish*](https://doi.org/10.17632/hz2d6gz7pc.5)
- Diaz, Martínez Cruz y Bustio Martinez, [*SpearPhishMX*](https://doi.org/10.17632/h4bxjk84jb.2)

El modelo de lenguaje de la comparación parte de [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small), con licencia MIT, y no se distribuye aquí.
