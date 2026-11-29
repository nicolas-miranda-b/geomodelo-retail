"""La decisión completa sobre una corrida: comparación, sensibilidad y línea base.

``decidir`` junta lo que se agrega al ranking por margen del pipeline:

1. sensibilidad del ganador a tres supuestos y quiebres (``sensibilidad.py``);
2. los tres mejores sitios lado a lado, con dos frases generadas (``comparacion.py``);
3. la regla simple de expansión contra el modelo (``linea_base.py``).

Es determinista: no usa el generador aleatorio.
"""

from __future__ import annotations

from dataclasses import dataclass

from geomodelo import linea_base, sensibilidad
from geomodelo.comparacion import Comparacion, Ficha, comparar, ficha
from geomodelo.linea_base import LineaBase
from geomodelo.pipeline import Resultado
from geomodelo.sensibilidad import Sensibilidad


@dataclass(frozen=True)
class Decision:
    comparacion: Comparacion
    sensibilidad: Sensibilidad
    linea_base: LineaBase | None  # None si ningún hexágono cumple la regla
    ficha_regla: Ficha | None


def decidir(res: Resultado) -> Decision:
    sitios = res.mejores_margen[: res.params.n_comparar]
    sens = sensibilidad.analizar(res, sitios)
    base = linea_base.evaluar(res)
    return Decision(
        comparacion=comparar(res, sens),
        sensibilidad=sens,
        linea_base=base,
        ficha_regla=ficha(res, base.sitio_regla) if base is not None else None,
    )
