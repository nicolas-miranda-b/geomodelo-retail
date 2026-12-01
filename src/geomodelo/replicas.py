"""La decisión repetida en otras ciudades simuladas: cuánto se equivoca cada método, en promedio.

Una sola ciudad es un solo sorteo: el modelo puede acertar o fallar por suerte. Aquí se repite
todo el cálculo con otras semillas (``semilla + 1``, ``semilla + 2``, ...) sobre la misma grilla y la
misma población del censo: otras tiendas propias y de la competencia, otras ventas simuladas, otro
alquiler, otra validación que elige otro modelo. En cada ciudad se compara, contra la verdad de la
simulación (``verdad.py``), el sitio que elige cada método:

* el modelo que elige la validación dejando una tienda fuera (el método del README);
* cada modelo por su cuenta: solo gravedad, Ridge y gradient boosting;
* **conservador**: el sitio de mayor margen en el extremo bajo de su intervalo jackknife+;
* la regla simple de la línea base.

Para cada método se informa el arrepentimiento (cuánto margen se deja de ganar frente al mejor
hexágono libre de verdad) y en cuántas ciudades elige un sitio entre los tres mejores de verdad.
Además, la cobertura real del intervalo jackknife+ en cada ciudad, y la probabilidad de que el
sitio 1 sea el mejor del ranking según la simulación de la incertidumbre contra la fracción de
ciudades en que lo es de verdad.

Si con una semilla una tienda propia queda sin venta de Huff (no hay cociente que aprender), se
salta a la siguiente: el número de semillas probadas se informa.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from geomodelo import incertidumbre, verdad
from geomodelo.expansion import mejores_sitios
from geomodelo.pipeline import RedSinVenta, Resultado, con_otra_semilla

METODOS = ("modelo", "huff", "ridge", "gbm", "conservador", "regla")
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
    return Ciudad(
        semilla=res.params.semilla,
        elegido=res.validacion.elegido,
        arrepentimiento={m: mejor - margen[m] for m in METODOS if m in margen},
        relativo={m: (mejor - margen[m]) / mejor for m in METODOS if m in margen},
        puesto={m: puesto[m] for m in METODOS if m in puesto},
        cobertura=float(np.mean((cobertura.bajo <= verdadera) & (verdadera <= cobertura.alto))),
        prob_primero=inc.prob_primero[0],
        primero_acierta=mejor_del_ranking == sitios[0],
    )


def replicar(res: Resultado, replicas: int | None = None) -> Replicas:
    """La decisión en ``replicas`` ciudades simuladas más (por defecto, las de ``SupuestosAnalisis``)."""
    pedidas = res.params.analisis.replicas if replicas is None else replicas
    ciudades: list[Ciudad] = []
    probadas = 0
    while len(ciudades) < pedidas and probadas < TOPE_INTENTOS * pedidas:
        probadas += 1
        try:
            otra = con_otra_semilla(res, res.params.semilla + probadas)
        except RedSinVenta:
            continue
        ciudades.append(ciudad(otra))
    return Replicas(ciudades=tuple(ciudades), semillas_probadas=probadas)
