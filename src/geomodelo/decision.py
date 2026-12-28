"""La decisión completa sobre una corrida: comparación, sensibilidad, línea base y análisis.

``decidir`` junta lo que se agrega al ranking por margen del pipeline:

1. sensibilidad del ganador a tres supuestos y quiebres (``sensibilidad.py``);
2. los tres mejores sitios lado a lado, con dos frases generadas (``comparacion.py``);
3. la regla simple de expansión contra el modelo (``linea_base.py``);
4. la cobertura del censo en la grilla y la cota de lo que el INE no publica (``cobertura.py``);
5. intervalos de predicción y probabilidad de que cada sitio sea el mejor (``incertidumbre.py``);
6. el plan de varias aperturas con la canibalización entre ellas (``aperturas.py``);
7. importancia, dependencia parcial y la cascada del sitio 1 (``explicacion.py``);
8. el contraste con la verdad de la simulación (``verdad.py``), el veredicto del sitio 1 contra ella
   (``veredicto.py``) y la decisión repetida en otras ciudades simuladas (``replicas.py``).

Del 5 al 8 solo con el modelo de ventas (``corregido``). Es determinista: misma corrida, misma decisión.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from geomodelo import (
    aperturas,
    cobertura,
    explicacion,
    incertidumbre,
    linea_base,
    replicas,
    sensibilidad,
    verdad,
    veredicto,
)
from geomodelo.aperturas import Plan
from geomodelo.cobertura import Cobertura
from geomodelo.comparacion import Comparacion, Ficha, comparar, ficha
from geomodelo.explicacion import Explicacion
from geomodelo.incertidumbre import Incertidumbre
from geomodelo.linea_base import LineaBase
from geomodelo.pipeline import Resultado
from geomodelo.replicas import OtraGravedad, Replicas
from geomodelo.sensibilidad import Sensibilidad
from geomodelo.verdad import Contraste, Verdad
from geomodelo.veredicto import Veredicto


@dataclass(frozen=True)
class Analisis:
    """Lo que se suma a la decisión con el modelo de ventas."""

    verdad: Verdad
    contraste: Contraste
    incertidumbre: Incertidumbre
    plan: Plan
    explicacion: Explicacion
    replicas: Replicas
    otras_gravedades: tuple[OtraGravedad, ...]  # las réplicas con una verdad que el modelo no conoce
    veredicto: Veredicto


@dataclass(frozen=True)
class Decision:
    comparacion: Comparacion
    sensibilidad: Sensibilidad
    linea_base: LineaBase | None  # None si ningún hexágono cumple la regla
    ficha_regla: Ficha | None
    ficha_regla_gasto: Ficha | None = None
    cobertura: Cobertura | None = None  # None con la población simulada
    analisis: Analisis | None = None  # None solo con gravedad


def analizar(res: Resultado) -> Analisis:
    ver = verdad.calcular(res)
    contraste = verdad.contrastar(res, ver)
    inc = incertidumbre.estimar(res, ver)
    return Analisis(
        verdad=ver,
        contraste=contraste,
        incertidumbre=inc,
        plan=aperturas.planificar(res, np.exp(ver.log_correccion)),
        explicacion=explicacion.explicar(res),
        replicas=replicas.replicar(res),
        otras_gravedades=replicas.otras_gravedades(res),
        veredicto=veredicto.evaluar(res, ver, contraste, inc),
    )


def decidir(res: Resultado) -> Decision:
    sitios = res.mejores_margen[: res.params.n_comparar]
    sens = sensibilidad.analizar(res, sitios)
    base = linea_base.evaluar(res)
    return Decision(
        comparacion=comparar(res, sens),
        sensibilidad=sens,
        linea_base=base,
        ficha_regla=ficha(res, base.sitio_regla) if base is not None else None,
        ficha_regla_gasto=ficha(res, base.sitio_gasto) if base is not None else None,
        cobertura=cobertura.evaluar(res),
        analisis=analizar(res) if res.corregido else None,
    )
