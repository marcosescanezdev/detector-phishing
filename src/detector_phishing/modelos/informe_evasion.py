"""Genera reports/evasion.md y las gráficas a partir de reports/evasion.json.

Uso: python -m detector_phishing.modelos.informe_evasion
"""

import json
from typing import NamedTuple

from detector_phishing.datos.fuentes import RAIZ
from detector_phishing.modelos.entrenar_base import CARPETA_INFORMES
from detector_phishing.modelos.informe_base import _fila, porcentaje

CARPETA_GRAFICAS = RAIZ / "docs" / "graficas"
PRUEBAS = {
    "externa_spamassassin": ("en", "Inglés, otra fuente"),
    "nazario_sin_haberlo_visto": ("en", "Inglés, solo phishing (Nazario)"),
    "validacion_cruzada": ("es", "Español, validación cruzada"),
    "complementaria_spearphishmx": ("es", "Español, solo phishing dirigido"),
}
ATAQUES = {"al_final": "al final", "intercalado": "intercalado"}
DEFENSAS = {"base": "Sin defensa", "fragmentos": "Por fragmentos"}
AVISOS = {"sospechoso": "Sospechoso", "phishing_probable": "Phishing probable"}

# Líneas de la gráfica: defensa, ataque y nombre.
_LINEAS = (
    ("base", "al_final", "Sin defensa, texto al final"),
    ("fragmentos", "al_final", "Por fragmentos, texto al final"),
    ("fragmentos", "intercalado", "Por fragmentos, texto intercalado"),
)
_PANELES = ("externa_spamassassin", "validacion_cruzada")
_ALTO, _IZQUIERDA = 250, 56


class Tema(NamedTuple):
    fondo: str
    tinta: str
    secundaria: str
    guia: str
    eje: str
    lineas: tuple[str, str, str]  # se distinguen también con daltonismo


CLARO = Tema("#fff", "#191919", "#666", "#e7e7e7", "#c2c2c2", ("#257de0", "#f47230", "#00b894"))
OSCURO = Tema(
    "#07080b", "#e6edf5", "#a9afb6", "#24272c", "#474b51", ("#338ced", "#e76624", "#00a888")
)


def _panel(datos: dict, prueba: str, tema: Tema, origen: int, arriba: int, ancho: int) -> list[str]:
    idioma, titulo = PRUEBAS[prueba]
    palabras = datos["palabras"]

    def x(n: int) -> float:
        return origen + n / palabras[-1] * ancho

    def y(tasa: float) -> float:
        return arriba + (1 - tasa) * _ALTO

    svg = [f'<text class="titulo" x="{origen}" y="{arriba - 16}">{titulo}</text>']
    for marca in (0, 25, 50, 75, 100):
        alto, clase = y(marca / 100), "eje" if marca == 0 else "guia"
        svg.append(f'<path class="{clase}" d="M{origen} {alto:.1f}h{ancho}"/>')
        svg.append(f'<text class="fin" x="{origen - 8}" y="{alto + 4:.1f}">{marca} %</text>')
    for n in palabras:
        svg.append(f'<text class="medio" x="{x(n):.1f}" y="{arriba + _ALTO + 20}">{n}</text>')
    svg.append(
        f'<text class="medio" x="{origen + ancho / 2}" y="{arriba + _ALTO + 42}">'
        "Palabras añadidas</text>"
    )
    for (defensa, ataque, _), color in zip(_LINEAS, tema.lineas, strict=True):
        medidas = datos[idioma][defensa][prueba]["sospechoso"][ataque]
        puntos = [(x(n), y(medidas[str(n)]["tasa"])) for n in palabras]
        trazo = " ".join(f"{a:.1f},{b:.1f}" for a, b in puntos)
        svg.append(f'<polyline points="{trazo}" stroke="{color}"/>')
        svg += [f'<circle cx="{a:.1f}" cy="{b:.1f}" r="4" fill="{color}"/>' for a, b in puntos]
        final = porcentaje(medidas[str(palabras[-1])]["tasa"])
        svg.append(f'<text class="valor" x="{puntos[-1][0] + 9:.1f}" y="{puntos[-1][1] + 4:.1f}">')
        svg.append(f"{final}</text>")
    return svg


def _svg(ancho: int, alto: int, tema: Tema, contenido: list[str]) -> str:
    partes = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ancho} {alto}" role="img" '
        'aria-label="Phishing detectado según las palabras legítimas añadidas">',
        f"<style>text{{font:13px system-ui,-apple-system,'Segoe UI',sans-serif;"
        f"fill:{tema.secundaria}}}"
        f".cabecera{{font-size:17px;font-weight:600;fill:{tema.tinta}}}"
        f".titulo{{font-size:14px;font-weight:600;fill:{tema.tinta}}}.valor{{fill:{tema.tinta}}}"
        ".medio{text-anchor:middle}.fin{text-anchor:end}"
        "polyline{fill:none;stroke-width:2;stroke-linejoin:round;stroke-linecap:round}"
        f"circle{{stroke:{tema.fondo};stroke-width:2}}"
        f".guia{{stroke:{tema.guia}}}.eje{{stroke:{tema.eje}}}</style>",
        f'<rect width="{ancho}" height="{alto}" fill="{tema.fondo}"/>',
        *contenido,
        "</svg>",
    ]
    return "\n".join(partes) + "\n"


def grafica(datos: dict) -> str:
    """Los dos idiomas juntos y con leyenda, para el informe y el README."""
    arriba, panel, separacion = 122, 320, 128
    contenido = [
        '<text class="cabecera" x="16" y="30">Phishing detectado al añadir texto legítimo</text>'
    ]
    posicion = 16
    for (*_, nombre), color in zip(_LINEAS, CLARO.lineas, strict=True):
        contenido.append(f'<path d="M{posicion} 56h18" stroke="{color}" stroke-width="3"/>')
        contenido.append(f'<text x="{posicion + 25}" y="60">{nombre}</text>')
        posicion += 52 + round(6.7 * len(nombre))
    for i, prueba in enumerate(_PANELES):
        origen = _IZQUIERDA + i * (panel + separacion)
        contenido += _panel(datos, prueba, CLARO, origen, arriba, panel)
    ancho = _IZQUIERDA + 2 * panel + separacion + 68
    return _svg(ancho, arriba + _ALTO + 58, CLARO, contenido)


def graficas_web(datos: dict) -> dict[str, str]:
    """Una por idioma, oscuras y estrechas, para que se lean en el móvil. La leyenda es HTML."""
    arriba, panel = 36, 226
    return {
        f"evasion_{PRUEBAS[prueba][0]}.svg": _svg(
            _IZQUIERDA + panel + 62,
            arriba + _ALTO + 54,
            OSCURO,
            _panel(datos, prueba, OSCURO, _IZQUIERDA, arriba, panel),
        )
        for prueba in _PANELES
    }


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
    CARPETA_GRAFICAS.mkdir(exist_ok=True)
    for nombre, svg in graficas_web(datos).items():
        (CARPETA_GRAFICAS / nombre).write_text(svg, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
