"""Convierte el texto de cada correo a un formato común.

El objetivo es que todas las fuentes "se vean" igual. Enron, por ejemplo, viene en
minúsculas y con la puntuación separada ("don ' t"); si no se unifica, el modelo puede
aprender a reconocer el archivo de origen en vez del engaño.

SpearPhishMX tiene un problema parecido: oculta las direcciones como "<EMAIL>" casi solo en
los legítimos, y en el phishing las deja como "ana@correo[.]com". Ambas formas se igualan.
"""

import html
import re
import unicodedata

MARCA_URL = "marcaurl"
MARCA_EMAIL = "marcaemail"
MARCA_NUMERO = "marcanumero"

# Hay algún correo de millones de caracteres; el engaño no está tan lejos.
MAX_CARACTERES = 20_000
MIN_LETRAS = 20

# Invisibles que se usan para partir palabras y esquivar filtros ("pa\u200bypal").
_INVISIBLES = re.compile("[\u00ad\u200b-\u200f\u202a-\u202e\u2060\ufeff]")
_CONTROL = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\ufffd]")

_PUNTO_DESACTIVADO = re.compile(r"\[\.\]")
_OCULTOS = {
    re.compile(r"<EMAIL>"): f" {MARCA_EMAIL} ",
    re.compile(r"<(?:TELEFONO|RFC)>"): f" {MARCA_NUMERO} ",
}
_ETIQUETA_HTML = re.compile(
    r"</?(?:html|head|body|style|div|span|p|br|a|b|i|strong|ul|ol|li|table|tr|td|img|font)\b[^<>]*>",
    re.IGNORECASE,
)
_RESTOS_DE_CORREO = re.compile(r"\[cid:[^\]]*\]|mailto:", re.IGNORECASE)

# Cada patrón tiene la forma normal y la separada por espacios de Enron.
# "hxxp" es la forma habitual de desactivar un enlace peligroso.
_URL = re.compile(
    r"(?:h[tx]{2}ps?://|www\.)\S+"
    r"|(?:h[tx]{2}ps? : / / |www \. )[\w-]+(?: [./?=&%:-] [\w-]+)*"
)
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+|[\w.+-]+ @ [\w-]+(?: \. [\w-]+)+")
_NUMERO = re.compile(r"\d+(?: ?[.,:/-] ?\d+)*")
_MARCA_REPETIDA = re.compile(rf"\b({MARCA_URL}|{MARCA_EMAIL}|{MARCA_NUMERO})(?: \1\b)+")
_SIGNOS = re.compile(r"([!?$€£%])")
_RESTO = re.compile(r"[^\w\s!?$€£%]|_")


def texto_legible(asunto: str, cuerpo: str) -> str:
    """Une asunto y cuerpo y quita la basura técnica, pero conserva la redacción."""
    texto = html.unescape(f"{asunto}\n{cuerpo}"[:MAX_CARACTERES])
    texto = unicodedata.normalize("NFKC", texto)
    texto = _INVISIBLES.sub("", texto)
    texto = _CONTROL.sub(" ", texto)
    texto = _PUNTO_DESACTIVADO.sub(".", texto)
    for oculto, marca in _OCULTOS.items():
        texto = oculto.sub(marca, texto)
    texto = _RESTOS_DE_CORREO.sub(" ", texto)
    texto = _ETIQUETA_HTML.sub(" ", texto)
    return texto.strip()


def limpiar_texto(texto: str) -> str:
    """Deja solo palabras, marcas y signos con significado, separados por un espacio."""
    texto = " ".join(texto.lower().split())
    texto = _URL.sub(f" {MARCA_URL} ", texto)
    texto = _EMAIL.sub(f" {MARCA_EMAIL} ", texto)
    texto = _NUMERO.sub(f" {MARCA_NUMERO} ", texto)
    texto = _RESTO.sub(" ", texto)
    texto = _SIGNOS.sub(r" \1 ", texto)
    # Un teléfono con espacios ("55 12 34") cuenta como un solo número.
    return _MARCA_REPETIDA.sub(r"\1", " ".join(texto.split()))


def es_util(texto: str) -> bool:
    """Descarta correos casi vacíos o escritos en otro alfabeto."""
    letras = [c for c in texto if c.isalpha()]
    latinas = sum(c < "\u0250" for c in letras)
    return latinas >= MIN_LETRAS and latinas / len(letras) > 0.5
