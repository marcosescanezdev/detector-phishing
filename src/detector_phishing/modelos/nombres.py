"""Detecta nombres de personas para no publicarlos en el vocabulario de la demo."""

import re
from collections.abc import Iterable

# Nombres de pila que casi nunca son otra cosa. No se incluyen los ambiguos ("will", "may").
NOMBRES_DE_PILA = frozenset(
    """
    aaron adam adrian aimee alan albert alberto alejandra alejandro alex alexander alexandra
    alfredo alice alicia allan allison alvaro amanda amy ana andre andrea andreas andres andrew
    andy angel angela anita ann anna anne anthony antonio armando arthur arturo ashley barbara
    barry beatriz ben benjamin bernard beth beverly bob bobby brad bradley brandon brenda brent
    brett brian bruce bryan carl carla carlos carmen carol carolina caroline carolyn catherine
    cathy cecilia cesar charles charlie charlotte chris christina christine christopher chuck
    cindy clara claudia colin connie craig cristina cynthia dan daniel daniela danny darren dave
    david dean deborah debra dennis derek diana diane diego donald donna doug douglas ed eddie
    eduardo edward eileen elaine elena elizabeth ellen emilio emily emma enrique eric erica erik
    ernesto esteban eugene eva evelyn federico felipe fernando frances francisco frank fred
    frederick gabriel gabriela gary geoff geoffrey george gerald gerardo gilbert gina glen glenn
    gloria gonzalo gordon greg gregg gregory guido guillermo gustavo hannah harold harry heather
    hector helen henry howard hugo ian ignacio irene isabel ivan jackie jacob jaime james jan
    jane janet janice jason javier jean jeff jeffery jeffrey jennifer jenny jeremy jerry jesse
    jessica jill jim jimmy joan joe joel john johnny jon jonathan jorge jose joseph josh joshua
    josé juan judith judy julia julian julie julio justin karen karl kate katherine kathleen
    kathryn kathy katie keith kelly ken kenneth kenny kevin kim kimberly kristen kurt kyle larry
    laura lauren laurie lawrence leonard leonardo leslie linda lisa liz lorena lorenzo louise
    lucas lucia luis lynn manuel marc marcela marcelo marcia marco marcos marcus margaret maria
    mariana marie marilyn marina mario marta martha martin martín mary matt matthew maureen
    megan melissa michael michelle miguel mike mitch monica mónica nancy natalia nathan neil
    nelson nicholas nick nicolas nicole nigel norma norman olivia oscar pablo pamela pat
    patricia patrick paul paula pedro peggy peter phil philip phillip rachel rafael ralph ramon
    randy raul raymond rebecca ricardo richard rick robert roberto rodrigo roger ron ronald rosa
    russell ruth ryan sally sam samantha samuel sandra santiago sara sarah scott sean sebastian
    sergio shannon sharon sheila shirley silvia simon sofia sonia sophia stacey stacy stanley
    stephanie stephen steve steven stuart susan suzanne sylvia ted teresa terry theresa thomas
    tim timothy tina todd tom tommy tony tracy valerie vanessa veronica verónica victor victoria
    vincent virginia walter wanda wayne wendy wes william zachary
    """.split()
)
_AMBIGUOS = frozenset({"bill", "don", "grant", "jay", "joy", "mark", "ray", "rob"})

# En Enron todo está en minúsculas, pero las cabeceras delatan los nombres.
_EN_CABECERAS = (
    re.compile(r"\b(?P<nombre>[a-z]{2,}) \. (?:[a-z] \. )?(?P<apellido>[a-z]{2,}) @ "),
    re.compile(
        r"\b(?P<nombre>[a-z]{2,}) (?:[a-z] \. )?(?P<apellido>[a-z]{2,}) / [a-z]+ / [a-z]+ @"
    ),
)


def personas_en_cabeceras(textos: Iterable[str]) -> set[tuple[str, str]]:
    """Parejas (nombre, apellido) que aparecen en direcciones y cabeceras de correo."""
    return {
        (e["nombre"], e["apellido"])
        for texto in textos
        for patron in _EN_CABECERAS
        for e in patron.finditer(texto)
    }


def es_nombre_completo(termino: str, personas: set[tuple[str, str]], apellidos: set[str]) -> bool:
    """Indica si dos palabras seguidas parecen el nombre completo de alguien."""
    if " " not in termino:
        return False
    a, b = termino.split()
    return (
        not NOMBRES_DE_PILA.isdisjoint((a, b))
        or (a, b) in personas
        or (b, a) in personas
        or (a in _AMBIGUOS and b in apellidos)
    )
