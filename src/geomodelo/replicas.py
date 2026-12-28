"""La decisión repetida en otras ciudades simuladas: cuánto se equivoca cada método, en promedio.

Una sola ciudad es un solo sorteo: el modelo puede acertar o fallar por suerte. Aquí se repite
todo el cálculo con otras semillas (``semilla + 1``, ``semilla + 2``, ...) sobre la misma grilla y la
misma población del censo: otras tiendas propias y de la competencia, otras ventas simuladas, otro
alquiler, otra validación que elige otro modelo. En cada ciudad se compara, contra la verdad de la
simulación (``verdad.py``), el sitio que elige cada método:

* el modelo que elige la validación dejando una tienda fuera (el método del README);
* cada modelo por su cuenta: solo gravedad, Ridge y gradient boosting;
* **conservador**: el sitio de mayor margen en el extremo bajo de su intervalo jackknife+;
* las dos reglas simples de la línea base.

Para cada método se informa el arrepentimiento (cuánto margen se deja de ganar frente al mejor
hexágono libre de verdad) y en cuántas ciudades elige un sitio entre los tres mejores de verdad.
Además, la cobertura real del intervalo jackknife+ en cada ciudad, y la probabilidad de que el
sitio 1 sea el mejor del ranking según la simulación de la incertidumbre contra la fracción de
ciudades en que lo es de verdad.

Y lo que hace falta para leer con honestidad una sola ciudad (``veredicto.py``): si el intervalo del
sitio 1 cubrió su venta verdadera, si el mejor hexágono de verdad está en el ranking del modelo,
cuánto se dejaría de ganar abriendo el mejor de verdad del ranking (la lista corta con una
verificación de campo perfecta) y el arrepentimiento esperado contra el realizado. ``Replicas.duelo``
cuenta, ciudad por ciudad, cuándo un método deja de ganar menos, lo mismo o más que otro.

**Con otra gravedad.** En las réplicas de arriba el modelo conoce la gravedad que generó las ventas (el
mismo alcance y el mismo exponente). ``otras_gravedades`` las repite en las mismas semillas con una
verdad de otro alcance u otro exponente, sin decírselo al modelo: es la prueba que un caso real
siempre tiene, porque ahí nadie conoce la regla.

Si con una semilla una tienda propia queda sin venta de Huff (no hay cociente que aprender), se
salta a la siguiente: el número de semillas probadas se informa.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from geomodelo import incertidumbre, verdad, veredicto
from geomodelo.expansion import mejores_sitios
from geomodelo.pipeline import RedSinVenta, Resultado, con_otra_semilla

METODOS = ("modelo", "huff", "ridge", "gbm", "conservador", "regla", "regla_gasto")
NOMBRE_METODO = {**verdad.NOMBRE_METODO, "conservador": "Conservador (extremo bajo del intervalo)"}
TOPE_INTENTOS = 3  # semillas probadas por cada réplica pedida, como máximo


@dataclass(frozen=True)
class Ciudad:
    """Lo que pasa en una ciudad simulada."""

    semilla: int
    elegido: str  # el modelo que elige la validación
    arrepentimiento: dict[str, float]  # por método, Bs al mes (0 = eligió el mejor de verdad)
    relativo: dict[str, float]  # arrepentimiento / margen verdadero del mejor libre
    puesto: dict[str, int]  # puesto verdadero del sitio que elige cada método entre los libres
    cobertura: float  # fracción de libres cuya corrección verdadera cae en su intervalo jackknife+
    prob_primero: float  # probabilidad estimada de que el sitio 1 sea el mejor del ranking
    primero_acierta: bool  # el sitio 1 es de verdad el mejor del ranking
    mejor_en_ranking: int | None  # puesto del mejor hexágono de verdad en el ranking del modelo; None si no está
    arrepentimiento_lista: float  # lo que se deja de ganar abriendo el mejor de verdad del ranking (Bs al mes)
    arrepentimiento_ranking: float  # el del sitio 1 frente al mejor de verdad del ranking
    arrepentimiento_esperado: float  # el que estima la simulación de escenarios, entre los del ranking
    venta_en_intervalo: bool  # la venta verdadera del sitio 1 cae en su intervalo jackknife+


@dataclass(frozen=True)
class Replicas:
    ciudades: tuple[Ciudad, ...]
    semillas_probadas: int

    def de(self, metodo: str) -> list[float]:
        return [c.arrepentimiento[metodo] for c in self.ciudades if metodo in c.arrepentimiento]

    def relativos(self, metodo: str) -> list[float]:
        return [c.relativo[metodo] for c in self.ciudades if metodo in c.relativo]

    def entre_primeros(self, metodo: str, primeros: int = 3) -> int:
        """Ciudades en que el método elige un sitio entre los ``primeros`` de verdad."""
        return sum(1 for c in self.ciudades if metodo in c.puesto and c.puesto[metodo] <= primeros)

    def duelo(self, metodo: str, rival: str) -> tuple[int, int, int]:
        """Ciudades en que ``metodo`` deja de ganar menos, lo mismo o más que ``rival``: (gana, empata, pierde).

        Solo cuentan las ciudades en que los dos eligen. Se compara en Bs enteros: si los dos eligen el
        mismo hexágono, es un empate.
        """
        pares = [
            (round(c.arrepentimiento[metodo]), round(c.arrepentimiento[rival]))
            for c in self.ciudades
            if metodo in c.arrepentimiento and rival in c.arrepentimiento
        ]
        gana = sum(1 for a, b in pares if a < b)
        pierde = sum(1 for a, b in pares if a > b)
        return gana, len(pares) - gana - pierde, pierde

    def peores_que(self, arrepentimiento: float, metodo: str = "modelo") -> int:
        """Ciudades en que ``metodo`` deja de ganar más que ``arrepentimiento`` (Bs enteros)."""
        return sum(1 for x in self.de(metodo) if round(x) > round(arrepentimiento))

    def con_el_mejor_en_ranking(self) -> int:
        """Ciudades en que el mejor hexágono de verdad está entre los sitios del ranking del modelo."""
        return sum(1 for c in self.ciudades if c.mejor_en_ranking is not None)

    def de_lista(self) -> list[float]:
        """Por ciudad, lo que se deja de ganar abriendo el mejor de verdad del ranking."""
        return [c.arrepentimiento_lista for c in self.ciudades]


@dataclass(frozen=True)
class OtraGravedad:
    """Las réplicas con una verdad de otra gravedad. El modelo sigue con la suya."""

    alcance_km: float
    exponente: float
    aqui: Ciudad  # la ciudad de la corrida, con esa verdad
    replicas: Replicas


def ciudad(res: Resultado) -> Ciudad:
    """Todos los métodos de una ciudad contra su verdad."""
    ver = verdad.calcular(res)
    contraste = verdad.contrastar(res, ver)
    inc = incertidumbre.estimar(res, ver)
    conservador = mejores_sitios(res.grilla, inc.margen_bajo, res.ocupadas, res.params.separacion_ranking_km, 1)[0]
    margen = {**contraste.margen, "conservador": float(ver.margen[conservador])}
    candidatos = verdad.libres(res)
    orden = sorted((int(k) for k in candidatos), key=lambda k: (-round(float(ver.margen[k])), k))
    puesto = {**contraste.puesto, "conservador": orden.index(conservador) + 1}
    mejor = contraste.margen_oraculo
    sitios = list(inc.sitios)
    mejor_del_ranking = max(sitios, key=lambda k: (round(float(ver.margen[k])), -sitios.index(k)))
    cobertura = incertidumbre.jackknife_mas(
        incertidumbre.correcciones_fuera(res, candidatos), incertidumbre.residuos_fuera(res), inc.nivel
    )
    verdadera = ver.log_correccion[candidatos]
    uno = veredicto.evaluar(res, ver, contraste, inc)
    return Ciudad(
        semilla=res.params.semilla,
        elegido=res.validacion.elegido,
        arrepentimiento={m: mejor - margen[m] for m in METODOS if m in margen},
        relativo={m: (mejor - margen[m]) / mejor for m in METODOS if m in margen},
        puesto={m: puesto[m] for m in METODOS if m in puesto},
        cobertura=float(np.mean((cobertura.bajo <= verdadera) & (verdadera <= cobertura.alto))),
        prob_primero=inc.prob_primero[0],
        primero_acierta=mejor_del_ranking == sitios[0],
        mejor_en_ranking=uno.mejor_en_ranking,
        arrepentimiento_lista=uno.arrepentimiento_lista,
        arrepentimiento_ranking=uno.arrepentimiento_ranking,
        arrepentimiento_esperado=uno.arrepentimiento_esperado,
        venta_en_intervalo=uno.venta_en_intervalo,
    )


def replicar(
    res: Resultado, replicas: int | None = None, gravedad_verdad: tuple[float, float] | None = None
) -> Replicas:
    """La decisión en ``replicas`` ciudades simuladas más (por defecto, las de ``SupuestosAnalisis``).

    ``gravedad_verdad`` = (alcance, exponente): las ventas y la verdad salen de esa gravedad.
    """
    pedidas = res.params.analisis.replicas if replicas is None else replicas
    ciudades: list[Ciudad] = []
    probadas = 0
    while len(ciudades) < pedidas and probadas < TOPE_INTENTOS * pedidas:
        probadas += 1
        try:
            otra = con_otra_semilla(res, res.params.semilla + probadas, gravedad_verdad)
        except RedSinVenta:
            continue
        ciudades.append(ciudad(otra))
    return Replicas(ciudades=tuple(ciudades), semillas_probadas=probadas)


def otras_gravedades(res: Resultado) -> tuple[OtraGravedad, ...]:
    """Las réplicas repetidas con cada gravedad de ``SupuestosAnalisis.otras_gravedades``."""
    if not res.params.analisis.replicas:
        return ()
    return tuple(
        OtraGravedad(
            alcance_km=alcance,
            exponente=exponente,
            aqui=ciudad(con_otra_semilla(res, res.params.semilla, (alcance, exponente))),
            replicas=replicar(res, gravedad_verdad=(alcance, exponente)),
        )
        for alcance, exponente in res.params.analisis.otras_gravedades
    )
