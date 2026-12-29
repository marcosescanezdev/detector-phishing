"""Decide qué correos son casi iguales y cuáles se conservan."""

import pandas as pd


def fragmentos(texto: str, n: int = 3) -> set[str]:
    """Devuelve todos los grupos de n palabras seguidas que aparecen en el texto.

    "tu cuenta ha caducado" con n=3 -> {"tu cuenta ha", "cuenta ha caducado"}

    Si el texto tiene menos de n palabras, devuelve un conjunto con el texto entero.
    Si está vacío, devuelve un conjunto vacío.
    """
    palabras = texto.split()
    if not palabras:
        return set()
    # Con menos de n palabras, el rango quedaría vacío: se usa el texto entero.
    ultimo_inicio = max(len(palabras) - n, 0)
    return {" ".join(palabras[i : i + n]) for i in range(ultimo_inicio + 1)}


def similitud_jaccard(a: set[str], b: set[str]) -> float:
    """Mide cuánto se parecen dos conjuntos, de 0 (nada en común) a 1 (iguales).

    Es el número de elementos que comparten dividido entre el número de elementos
    distintos que suman los dos. Si ambos están vacíos, devuelve 0.
    """
    union = len(a | b)
    return len(a & b) / union if union else 0.0


def ids_a_conservar(grupo: pd.DataFrame) -> list[str]:
    """Recibe un grupo de correos casi iguales y devuelve los "id" que se conservan.

    El grupo tiene las columnas "id", "uso" y "etiqueta".

    Reglas:
    0. Los de uso "complementaria" se descartan si hay otros: su etiqueta es menos fiable.
    1. Si el grupo mezcla etiquetas (0 y 1), no nos fiamos: no se conserva ninguno.
    2. Si no, se conserva un solo correo.
    3. Si alguno es de uso "externa", se conserva el primero de esos.
       Si se quedara en entrenamiento, el modelo ya habría visto parte de la prueba.
    """
    principales = grupo[grupo["uso"] != "complementaria"]
    if not principales.empty:
        grupo = principales
    if grupo["etiqueta"].nunique() > 1:
        return []
    externos = grupo[grupo["uso"] == "externa"]
    elegibles = grupo if externos.empty else externos
    return [elegibles["id"].iloc[0]]
