"""Genera reports/evasion.md y su gráfica a partir de reports/evasion.json.

Uso: python -m detector_phishing.modelos.informe_evasion
"""

import json

from detector_phishing.modelos.entrenar_base import CARPETA_INFORMES
from detector_phishing.modelos.informe_base import _fila, porcentaje

PRUEBAS = {
    "externa_spamassassin": ("en", "Inglés, otra fuente"),
    "nazario_sin_haberlo_visto": ("en", "Inglés, solo phishing (Nazario)"),
    "validacion_cruzada": ("es", "Español, validación cruzada"),
    "complementaria_spearphishmx": ("es", "Español, solo phishing dirigido"),
}
ATAQUES = {"al_final": "al final", "intercalado": "intercalado"}
DEFENSAS = {"base": "Sin defensa", "fragmentos": "Por fragmentos"}
AVISOS = {"sospechoso": "Sospechoso", "phishing_probable": "Phishing probable"}

# Líneas de la gráfica: defensa, ataque, nombre y color.
_LINEAS = (
    ("base", "al_final", "Sin defensa, texto al final", "#257de0"),
    ("fragmentos", "al_final", "Por fragmentos, texto al final", "#f47230"),
    ("fragmentos", "intercalado", "Por fragmentos, texto intercalado", "#00b894"),
)
_PANELES = ("externa_spamassassin", "validacion_cruzada")
_ANCHO, _ALTO, _ARRIBA, _IZQUIERDA, _SEPARACION = 320, 250, 122, 56, 128


def _panel(datos: dict, prueba: str, origen: int) -> list[str]:
    idioma, titulo = PRUEBAS[prueba]
    palabras = datos["palabras"]

    def x(n: int) -> float:
        return origen + n / palabras[-1] * _ANCHO

    def y(tasa: float) -> float:
        return _ARRIBA + (1 - tasa) * _ALTO

    svg = [f'<text class="titulo" x="{origen}" y="{_ARRIBA - 16}">{titulo}</text>']
    for marca in (0, 25, 50, 75, 100):
        alto, clase = y(marca / 100), "eje" if marca == 0 else "guia"
        svg.append(f'<path class="{clase}" d="M{origen} {alto:.1f}h{_ANCHO}"/>')
        svg.append(f'<text class="fin" x="{origen - 8}" y="{alto + 4:.1f}">{marca} %</text>')
    for n in palabras:
        svg.append(f'<text class="medio" x="{x(n):.1f}" y="{_ARRIBA + _ALTO + 20}">{n}</text>')
    svg.append(
        f'<text class="medio" x="{origen + _ANCHO / 2}" y="{_ARRIBA + _ALTO + 42}">'
        "Palabras añadidas</text>"
    )
    for defensa, ataque, _, color in _LINEAS:
        medidas = datos[idioma][defensa][prueba]["sospechoso"][ataque]
        puntos = [(x(n), y(medidas[str(n)]["tasa"])) for n in palabras]
        trazo = " ".join(f"{a:.1f},{b:.1f}" for a, b in puntos)
        svg.append(f'<polyline points="{trazo}" stroke="{color}"/>')
        svg += [f'<circle cx="{a:.1f}" cy="{b:.1f}" r="4" fill="{color}"/>' for a, b in puntos]
        final = porcentaje(medidas[str(palabras[-1])]["tasa"])
        svg.append(f'<text class="valor" x="{puntos[-1][0] + 9:.1f}" y="{puntos[-1][1] + 4:.1f}">')
        svg.append(f"{final}</text>")
    return svg


def grafica(datos: dict) -> str:
    ancho = _IZQUIERDA + 2 * _ANCHO + _SEPARACION + 96
    alto = _ARRIBA + _ALTO + 58
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ancho} {alto}" role="img" '
        'aria-label="Phishing detectado según las palabras legítimas añadidas">',
        "<style>text{font:13px system-ui,-apple-system,'Segoe UI',sans-serif;fill:#666}"
        ".cabecera{font-size:17px;font-weight:600;fill:#191919}"
        ".titulo{font-size:14px;font-weight:600;fill:#191919}.valor{fill:#191919}"
        ".medio{text-anchor:middle}.fin{text-anchor:end}"
        "polyline{fill:none;stroke-width:2;stroke-linejoin:round;stroke-linecap:round}"
        "circle{stroke:#fff;stroke-width:2}.guia{stroke:#e7e7e7}.eje{stroke:#c2c2c2}</style>",
        f'<rect width="{ancho}" height="{alto}" fill="#fff"/>',
        '<text class="cabecera" x="16" y="30">Phishing detectado al añadir texto legítimo</text>',
    ]
    posicion = 16
    for *_, nombre, color in _LINEAS:
        svg.append(f'<path d="M{posicion} 56h18" stroke="{color}" stroke-width="3"/>')
        svg.append(f'<text x="{posicion + 25}" y="60">{nombre}</text>')
        posicion += 52 + round(6.7 * len(nombre))
    for i, prueba in enumerate(_PANELES):
        svg += _panel(datos, prueba, _IZQUIERDA + i * (_ANCHO + _SEPARACION))
    return "\n".join([*svg, "</svg>"]) + "\n"


def tabla_deteccion(datos: dict, aviso: str) -> str:
    palabras = datos["palabras"]
    lineas = [
        _fila("Prueba", "Texto añadido", "Defensa", *(f"{n} palabras" for n in palabras)),
        _fila(*["---"] * (3 + len(palabras))),
    ]
    for prueba, (idioma, titulo) in PRUEBAS.items():
        for ataque, nombre in ATAQUES.items():
            for defensa, etiqueta in DEFENSAS.items():
                medidas = datos[idioma][defensa][prueba][aviso][ataque]
                tasas = [porcentaje(medidas[str(n)]["tasa"]) for n in palabras]
                lineas.append(_fila(titulo, nombre, etiqueta, *tasas))
    return "\n".join(lineas)


def tabla_falsos_positivos(datos: dict) -> str:
    lineas = [_fila("Prueba", "Aviso", *DEFENSAS.values()), _fila(*["---"] * 4)]
    for prueba in _PANELES:
        idioma, titulo = PRUEBAS[prueba]
        for aviso, nombre in AVISOS.items():
            tasas = [
                porcentaje(datos[idioma][d][prueba][aviso]["falsos_positivos"]["tasa"])
                for d in DEFENSAS
            ]
            lineas.append(_fila(titulo, nombre, *tasas))
    return "\n".join(lineas)


def main() -> None:
    datos = json.loads((CARPETA_INFORMES / "evasion.json").read_text(encoding="utf-8"))
    conclusiones = (CARPETA_INFORMES / "evasion_conclusiones.md").read_text(encoding="utf-8")
    texto = f"""# Cómo engañarlo

Archivo generado por `informe_evasion.py`; no lo edites a mano.

El detector suma el peso de todas las palabras. Un atacante puede diluir su estafa añadiendo texto
normal. Aquí se mide cuánto funciona y si una defensa sencilla lo evita.

![Phishing detectado según las palabras añadidas, con y sin defensa](evasion.svg)

{conclusiones.strip()}

## Falsos positivos

{tabla_falsos_positivos(datos)}

## Phishing detectado, aviso «sospechoso»

{tabla_deteccion(datos, "sospechoso")}

## Phishing detectado, aviso «phishing probable»

{tabla_deteccion(datos, "phishing_probable")}
"""
    (CARPETA_INFORMES / "evasion.md").write_text(texto, encoding="utf-8", newline="\n")
    (CARPETA_INFORMES / "evasion.svg").write_text(grafica(datos), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
