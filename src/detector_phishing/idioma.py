"""Detecta si un correo está en inglés, en español o en otro idioma.

Cuenta palabras muy frecuentes de cada idioma que casi no existen en el otro. Es muy simple,
pero basta para dos idiomas y se puede copiar tal cual a JavaScript.
"""

_FRECUENTES = {
    "en": frozenset(
        "the and of to you your is for this that with are we have be it on not from will our by "
        "was if can all please my".split()
    ),
    "es": frozenset(
        "de la el que en y los las su del para por con una un se tu es al le lo como más ha este "
        "esta sus nuestro usted si".split()
    ),
}
_MINIMO = 0.12  # en un texto normal, al menos una de cada ocho palabras es de estas


def detectar_idioma(texto_limpio: str) -> str | None:
    """Devuelve "en", "es" o None si no parece ninguno de los dos."""
    palabras = [p for p in texto_limpio.split() if p.isalpha() and not p.startswith("marca")]
    if not palabras:
        return None
    proporcion = {
        idioma: sum(p in frecuentes for p in palabras) / len(palabras)
        for idioma, frecuentes in _FRECUENTES.items()
    }
    mejor = max(proporcion, key=proporcion.get)
    return mejor if proporcion[mejor] >= _MINIMO else None
