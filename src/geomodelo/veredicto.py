"""El sitio 1 contra la verdad de la simulación: lo que la recomendación tiene que decir.

Nada de aquí cambia un cálculo ni entra a un modelo: son comparaciones entre cifras que ya existen
(``verdad.py``, ``incertidumbre.py``), juntas en un lugar para que el README, las figuras y el JSON
digan lo mismo.

* si la venta y el margen verdaderos del sitio 1 caen dentro de su intervalo jackknife+;
* en qué puesto del ranking del modelo está el mejor hexágono libre de verdad (o si no está);
* cuánto se deja de ganar con el sitio 1 frente al mejor de verdad **entre los sitios del ranking**
  (lo comparable con el arrepentimiento esperado, que también se calcula solo entre ellos), y
* cuánto se dejaría de ganar si se abriera el mejor de verdad del ranking: lo que queda por ganar
  fuera de la lista corta aunque la verificación de campo acertara.

Las comparaciones se hacen en Bs enteros, como el ranking: no dependen del último bit.
"""

from __future__ import annotations

from dataclasses import dataclass

from geomodelo.incertidumbre import Incertidumbre
from geomodelo.pipeline import Resultado
from geomodelo.verdad import Contraste, Verdad, libres


@dataclass(frozen=True)
class Veredicto:
    """El sitio 1 del ranking por margen contra la verdad de la simulación, en una ciudad."""

    sitio: int
    puesto: int  # puesto verdadero del sitio 1 entre los hexágonos libres (1 = el mejor)
    libres: int
    caida_venta: float  # 1 - venta verdadera / venta estimada (positivo: vende menos que lo estimado)
    venta_en_intervalo: bool  # la venta verdadera cae en el intervalo jackknife+ del sitio 1
    margen_en_intervalo: bool
    mejor_en_ranking: int | None  # puesto del mejor de verdad en el ranking del modelo; None si no está
    arrepentimiento: float  # frente al mejor hexágono libre de verdad (Bs al mes)
    arrepentimiento_ranking: float  # frente al mejor de verdad entre los sitios del ranking
    arrepentimiento_esperado: float  # el que estima la simulación de escenarios, entre los del ranking

    @property
    def arrepentimiento_lista(self) -> float:
        """Lo que se deja de ganar abriendo el mejor de verdad del ranking, frente al mejor libre."""
        return self.arrepentimiento - self.arrepentimiento_ranking

    @property
    def veces_esperado(self) -> float | None:
        """Arrepentimiento realizado entre los del ranking, en veces el esperado."""
        if self.arrepentimiento_esperado <= 0:
            return None
        return self.arrepentimiento_ranking / self.arrepentimiento_esperado


def _dentro(bajo: float, valor: float, alto: float) -> bool:
    return round(bajo) <= round(valor) <= round(alto)


def evaluar(res: Resultado, verdad: Verdad, contraste: Contraste, inc: Incertidumbre) -> Veredicto:
    """El veredicto del sitio 1 (``res.mejores_margen[0]``) con la verdad y los intervalos de la corrida."""
    ranking = list(res.mejores_margen)
    uno = ranking[0]
    mejor_del_ranking = max(float(verdad.margen[k]) for k in ranking)
    return Veredicto(
        sitio=uno,
        puesto=contraste.puesto["modelo"],
        libres=len(libres(res)),
        caida_venta=1.0 - float(verdad.venta[uno] / res.evaluacion.venta[uno]),
        venta_en_intervalo=_dentro(float(inc.venta_baja[uno]), float(verdad.venta[uno]), float(inc.venta_alta[uno])),
        margen_en_intervalo=_dentro(
            float(inc.margen_bajo[uno]), float(verdad.margen[uno]), float(inc.margen_alto[uno])
        ),
        mejor_en_ranking=ranking.index(contraste.oraculo) + 1 if contraste.oraculo in ranking else None,
        arrepentimiento=contraste.arrepentimiento("modelo"),
        arrepentimiento_ranking=mejor_del_ranking - float(verdad.margen[uno]),
        arrepentimiento_esperado=inc.arrepentimiento_esperado,
    )
