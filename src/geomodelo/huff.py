"""Modelo de Huff vectorizado: cómo se reparte la demanda de cada hexágono entre las tiendas.

Utilidad de la tienda j para quien vive en la celda c::

    u[c, j] = A[j] / (d[c, j] + desfase)^exponente   si d[c, j] <= alcance, si no 0

El exponente de distancia es 2 (el de la demo); la sensibilidad lo mueve entre 1,5 y 2,5.

Cuota de j en c: ``u[c, j] / (sum_k u[c, k] + fuga)``. La fuga es lo que la gente de la
celda compra fuera de las tiendas modeladas (otros canales, otras zonas). La venta de una
tienda es la suma de demanda x cuota sobre todas las celdas. Todo son operaciones de
matrices de numpy: celdas x tiendas y celdas x candidatos.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray


def utilidad(
    distancia_km: NDArray[np.float64],
    atraccion: NDArray[np.float64] | float,
    alcance_km: float,
    desfase_km: float,
    exponente: float = 2.0,
) -> NDArray[np.float64]:
    """Atracción / (distancia + desfase)^exponente dentro del alcance. El desfase evita dividir por cero."""
    u = np.asarray(atraccion) / (distancia_km + desfase_km) ** exponente
    return np.where(distancia_km <= alcance_km, u, 0.0)


@dataclass(frozen=True)
class Reparto:
    """Resultado de Huff para una red de tiendas."""

    utilidades: NDArray[np.float64]  # celdas x tiendas
    total: NDArray[np.float64]  # celdas: suma de utilidades + fuga
    demanda: NDArray[np.float64]  # celdas
    fuga: float

    @property
    def cuotas(self) -> NDArray[np.float64]:
        """Probabilidad de que la demanda de cada celda vaya a cada tienda (celdas x tiendas)."""
        return self.utilidades / self.total[:, None]

    @property
    def cuota_fuga(self) -> NDArray[np.float64]:
        return self.fuga / self.total

    @property
    def ventas(self) -> NDArray[np.float64]:
        """Venta mensual de cada tienda (Bs)."""
        return self.demanda @ self.cuotas


def repartir(
    demanda: NDArray[np.float64],
    distancias: NDArray[np.float64],
    atraccion: NDArray[np.float64],
    alcance_km: float,
    desfase_km: float,
    fuga: float,
    exponente: float = 2.0,
) -> Reparto:
    """Huff sobre una red: ``distancias`` es celdas x tiendas."""
    u = utilidad(distancias, atraccion, alcance_km, desfase_km, exponente)
    return Reparto(utilidades=u, total=u.sum(axis=1) + fuga, demanda=demanda, fuga=fuga)


@dataclass(frozen=True)
class Apertura:
    """Qué pasa si se abre una tienda nueva en cada candidato."""

    venta: NDArray[np.float64]  # candidatos: venta de la tienda nueva
    perdidas: NDArray[np.float64]  # candidatos x tiendas propias: venta que cada una pierde


def evaluar_aperturas(
    reparto: Reparto,
    distancias_candidatos: NDArray[np.float64],
    propias: NDArray[np.int64],
    alcance_km: float,
    desfase_km: float,
    atraccion: float = 1.0,
    exponente: float = 2.0,
) -> Apertura:
    """Venta de una tienda nueva en cada candidato y lo que le quita a cada tienda propia.

    ``distancias_candidatos`` es celdas x candidatos; ``propias`` son las columnas de las
    tiendas propias en ``reparto``. Para la celda c y el candidato k, con ``T = total[c]``
    y ``v = u[c, k]``::

        venta[k]      = sum_c D[c] v / (T + v)
        perdida[k, i] = sum_c D[c] u[c, i] (1 / T - 1 / (T + v))   (nunca negativa)
    """
    v = utilidad(distancias_candidatos, atraccion, alcance_km, desfase_km, exponente)
    total = reparto.total[:, None]
    demanda = reparto.demanda[:, None]
    venta = (demanda * v / (total + v)).sum(axis=0)
    peso = demanda * (1 / total - 1 / (total + v))  # celdas x candidatos
    perdidas = peso.T @ reparto.utilidades[:, propias]
    return Apertura(venta=venta, perdidas=perdidas)
