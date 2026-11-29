"""Evaluación de cada hexágono como local nuevo y ranking de los mejores sitios.

Para cada candidato:

* venta nueva = venta de Huff de la tienda nueva x corrección del modelo de ventas;
* canibalización = lo que pierde cada tienda propia según Huff, escalado por el factor
  observado de esa tienda (venta observada / venta de Huff); nunca es negativa;
* venta neta = venta nueva - canibalización: cuánto crece la red, no cuánto vende el local.

El ranking toma los de mayor venta neta, saltando las celdas que ya tienen una tienda
(propia o de la competencia) y las que quedan a menos de la separación mínima de un sitio
ya elegido.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from geomodelo.grilla import Grilla
from geomodelo.huff import Apertura


@dataclass(frozen=True)
class Evaluacion:
    """Resultado por candidato (todas las celdas de la grilla, en su orden)."""

    venta_huff: NDArray[np.float64]
    correccion: NDArray[np.float64]  # factor multiplicativo sobre Huff (1 = solo gravedad)
    venta: NDArray[np.float64]
    perdidas: NDArray[np.float64]  # candidatos x tiendas propias
    competidores: NDArray[np.int64]
    afectadas: list[list[tuple[int, float]]]  # (tienda propia, pérdida), de mayor a menor

    @property
    def canibalizacion(self) -> NDArray[np.float64]:
        return np.asarray(self.perdidas.sum(axis=1), dtype=np.float64)

    @property
    def neta(self) -> NDArray[np.float64]:
        return self.venta - self.canibalizacion


def evaluar_sitios(
    apertura: Apertura,
    correccion: NDArray[np.float64],
    factor_propias: NDArray[np.float64],
    competidores: NDArray[np.int64],
    umbral_afectada_bs: float,
    n_afectadas: int,
) -> Evaluacion:
    """Combina Huff con las correcciones y arma la lista de tiendas más afectadas."""
    if np.any(factor_propias < 0) or np.any(correccion < 0):
        raise ValueError("los factores de corrección no pueden ser negativos")
    perdidas = apertura.perdidas * factor_propias[None, :]
    afectadas = []
    for fila in perdidas:
        # Mismo orden que la demo: pérdida de mayor a menor y, si empatan, la tienda de número mayor.
        golpe = sorted(((float(p), i) for i, p in enumerate(fila) if p > umbral_afectada_bs), reverse=True)
        afectadas.append([(i, p) for p, i in golpe[:n_afectadas]])
    return Evaluacion(
        venta_huff=apertura.venta,
        correccion=correccion,
        venta=apertura.venta * correccion,
        perdidas=perdidas,
        competidores=competidores,
        afectadas=afectadas,
    )


def mejores_sitios(
    grilla: Grilla, neta: NDArray[np.float64], ocupadas: set[int], separacion_km: float, n: int
) -> list[int]:
    """Índices de los ``n`` mejores candidatos libres y separados entre sí.

    Se ordena por venta neta redondeada a Bs (empate: identificador H3, como la demo).
    """
    orden = np.argsort(-np.round(neta), kind="stable")
    elegidos: list[int] = []
    for k in orden:
        sitio = int(k)
        if sitio in ocupadas or any(grilla.distancias[sitio, otro] < separacion_km for otro in elegidos):
            continue
        elegidos.append(sitio)
        if len(elegidos) == n:
            break
    return elegidos
