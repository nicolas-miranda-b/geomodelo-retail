"""Costo de ocupación de un local nuevo y su margen de contribución mensual.

**El alquiler es simulado y los costos son supuestos** (``SupuestosCosto`` en
``config.py``): órdenes de magnitud para Santa Cruz, a confirmar con corredores
inmobiliarios y con el negocio. Todo va en Bs al mes.

Alquiler de cada hexágono, en Bs por m² al mes: sube con el ingreso del barrio (el índice
medio a 1,5 km, ponderado por población, el mismo que usa la simulación de ventas), con la
cercanía al centro y si el hexágono está sobre una troncal (la misma regla de 0,4 km que la
visibilidad de las ventas), con un ruido lognormal de un generador aparte.

Margen de contribución de abrir en el hexágono k::

    margen[k] = venta_neta[k] x margen_bruto - alquiler[k] x m² - costo_fijo

La venta neta ya descuenta la canibalización, así que el margen bruto que dejan de ganar
las otras tiendas propias queda restado. El margen es lineal en el alquiler y en la venta.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from geomodelo.config import FLUJO_ALQUILER, SupuestosCosto
from geomodelo.grilla import Grilla
from geomodelo.simulacion import UMBRAL_TRONCAL_KM


@dataclass(frozen=True)
class Costos:
    """Alquiler por hexágono y los supuestos del local tipo."""

    alquiler_m2: NDArray[np.float64]  # Bs por m² al mes, una por celda de la grilla
    local_m2: float
    margen_bruto: float
    costo_fijo: float  # Bs al mes: personal y servicios

    @property
    def alquiler_mes(self) -> NDArray[np.float64]:
        """Alquiler del local tipo en cada hexágono (Bs al mes)."""
        return self.alquiler_m2 * self.local_m2

    def margen(self, neta: NDArray[np.float64], mult_alquiler: float = 1.0) -> NDArray[np.float64]:
        """Margen de contribución mensual de abrir en cada hexágono (Bs al mes).

        ``mult_alquiler`` multiplica el alquiler de todos los hexágonos (sensibilidad).
        """
        return neta * self.margen_bruto - mult_alquiler * self.alquiler_mes - self.costo_fijo


def simular_alquiler(
    grilla: Grilla, ingreso_barrio: NDArray[np.float64], supuestos: SupuestosCosto, semilla: int
) -> NDArray[np.float64]:
    """Alquiler en Bs por m² al mes de cada hexágono (simulado; ver el docstring del módulo).

    Usa un generador propio, ``default_rng([semilla, FLUJO_ALQUILER])``: una extracción por
    celda, en orden de identificador H3, sin tocar las de la población y las tiendas.
    """
    s = supuestos
    rng = np.random.default_rng([semilla, FLUJO_ALQUILER])
    ruido = rng.lognormal(0.0, s.alquiler_ruido, size=len(grilla))
    ingreso = np.exp(s.alquiler_por_ingreso * (ingreso_barrio - 1.0))
    centro = 1.0 + s.alquiler_centro * np.exp(-grilla.dist_centro_km / s.alquiler_escala_centro_km)
    troncal = np.where(grilla.vias_km["trunk"] >= UMBRAL_TRONCAL_KM, 1.0 + s.alquiler_troncal, 1.0)
    return np.asarray(s.alquiler_base_bs_m2 * ingreso * centro * troncal * ruido, dtype=np.float64)


def calcular_costos(
    grilla: Grilla, ingreso_barrio: NDArray[np.float64], supuestos: SupuestosCosto, semilla: int
) -> Costos:
    """Alquiler simulado de cada hexágono más los supuestos del local tipo."""
    if len(ingreso_barrio) != len(grilla):
        raise ValueError("hace falta el ingreso del barrio de cada hexágono de la grilla")
    return Costos(
        alquiler_m2=simular_alquiler(grilla, ingreso_barrio, supuestos, semilla),
        local_m2=supuestos.local_m2,
        margen_bruto=supuestos.margen_bruto,
        costo_fijo=supuestos.costo_fijo_bs_mes,
    )
