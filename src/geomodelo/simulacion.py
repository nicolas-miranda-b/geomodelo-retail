"""Simulación documentada de lo que en un proyecto real son datos del cliente.

**Todo lo de este módulo es simulado con semilla fija**: población, ingreso, gasto,
ubicación de las tiendas y ventas "observadas". Las reglas son explícitas para que se
pueda ver qué supuso el modelo y reemplazar cada pieza por el dato real (censo del INE,
ventas por punto de venta, competencia relevada). Las fórmulas están en ``docs/metodo.md``.

El orden de las extracciones del generador es el de la demo publicada, así que con la
misma semilla salen la misma población y las mismas tiendas.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from geomodelo.config import Parametros
from geomodelo.grilla import Grilla

# Población: densidad (hab/km²) que cae con la distancia al centro y sube con las vías.
DENSIDAD_CENTRO = 9500.0
ESCALA_DENSIDAD_KM = 6.0
TOPE_PESO_VIAL = 60.0
RUIDO_POBLACION = 0.30  # desvío del logaritmo
# Ingreso: índice de 1 a 5, más alto hacia el noroeste y dentro del cuarto anillo.
RUIDO_INGRESO = 0.12
# Gasto en la categoría, Bs por persona al mes: 38 + 34 x índice de ingreso.
GASTO_BASE, GASTO_POR_INGRESO = 38.0, 34.0

# Ventas "observadas" de las tiendas propias = Huff x efectos que la gravedad no ve x ruido.
EFECTO_VISIBILIDAD = 0.15  # en logaritmo (~ +16 %): local sobre una troncal
UMBRAL_TRONCAL_KM = 0.4  # km de troncal en la celda para contar como "sobre la avenida"
EFECTO_INGRESO = 0.20  # amplitud de la curva en S del ingreso del área
CENTRO_INGRESO, ANCHO_INGRESO = 2.5, 0.35
EFECTO_SATURACION = 0.08  # por cada competidor a 1 km más allá del primero
TOPE_SATURACION = 0.24
RUIDO_VENTAS = 0.07  # desvío del logaritmo: lo que ningún atributo explica


@dataclass(frozen=True)
class Poblacion:
    """Habitantes, índice de ingreso (1 a 5), gasto por persona y demanda mensual (Bs) por celda."""

    poblacion: NDArray[np.int64]
    ingreso: NDArray[np.float64]
    gasto_pc: NDArray[np.float64]
    demanda: NDArray[np.float64]


@dataclass(frozen=True)
class Tiendas:
    """Celdas (índices de la grilla) de las tiendas propias y de la competencia, y su atracción."""

    propias: NDArray[np.int64]
    competencia: NDArray[np.int64]
    atraccion_competencia: NDArray[np.float64]

    @property
    def todas(self) -> NDArray[np.int64]:
        """Propias primero, después la competencia (el orden de las columnas de Huff)."""
        return np.concatenate([self.propias, self.competencia])

    @property
    def atraccion(self) -> NDArray[np.float64]:
        return np.concatenate([np.ones(len(self.propias)), self.atraccion_competencia])


@dataclass(frozen=True)
class VentasObservadas:
    """Venta mensual simulada de cada tienda propia y el efecto (en logaritmo) que la produjo."""

    venta: NDArray[np.float64]
    efecto_visibilidad: NDArray[np.float64]
    efecto_ingreso: NDArray[np.float64]
    efecto_saturacion: NDArray[np.float64]
    ruido: NDArray[np.float64]

    @property
    def efecto_total(self) -> NDArray[np.float64]:
        return self.efecto_visibilidad + self.efecto_ingreso + self.efecto_saturacion + self.ruido


def simular_poblacion(grilla: Grilla, centro: tuple[float, float], rng: np.random.Generator) -> Poblacion:
    """Población e ingreso por hexágono. Consume dos extracciones por celda, en orden."""
    d = grilla.dist_centro_km
    # Una fila por celda: [ruido de población, ruido de ingreso], en el orden de la demo.
    ruido = rng.lognormal(0.0, [RUIDO_POBLACION, RUIDO_INGRESO], size=(len(grilla), 2))
    vial = 0.55 + np.minimum(grilla.peso_vial, TOPE_PESO_VIAL) / TOPE_PESO_VIAL
    densidad = DENSIDAD_CENTRO * np.exp(-d / ESCALA_DENSIDAD_KM) * vial * ruido[:, 0]
    poblacion = np.maximum(0, np.round(densidad * grilla.area_km2)).astype(np.int64)

    rumbo = np.degrees(np.arctan2(grilla.lon - centro[1], grilla.lat - centro[0]))
    noroeste = np.exp(-(((rumbo + 20) / 55) ** 2))
    ingreso = 1.6 + 2.2 * noroeste * np.exp(-d / 9) + 1.0 * np.exp(-d / 3.5)
    ingreso = np.clip(ingreso * ruido[:, 1], 1.0, 5.0)
    gasto = GASTO_BASE + GASTO_POR_INGRESO * ingreso
    return Poblacion(poblacion=poblacion, ingreso=ingreso, gasto_pc=gasto, demanda=poblacion * gasto)


def _ubicar(grilla: Grilla, n: int, separacion_km: float, sesgo_km: float, rng: np.random.Generator) -> list[int]:
    """Celdas para tiendas: sobre vías, separadas entre sí y con sesgo hacia el centro.

    Se sortea un orden de celdas con probabilidad proporcional a
    ``peso_vial^0,7 x exp(-distancia al centro / sesgo)`` y se acepta cada una si queda a
    ``separacion_km`` o más de las ya elegidas. Una celda sin vías no recibe tienda.
    """
    puntaje = grilla.peso_vial**0.7 * np.exp(-grilla.dist_centro_km / sesgo_km)
    usables = int((puntaje > 0).sum())
    orden = rng.choice(len(grilla), size=usables, replace=False, p=puntaje / puntaje.sum())
    elegidas: list[int] = []
    for i in orden:
        celda = int(i)
        if all(grilla.distancias[celda, otra] >= separacion_km for otra in elegidas):
            elegidas.append(celda)
        if len(elegidas) == n:
            return elegidas
    raise ValueError(f"no entran {n} tiendas separadas {separacion_km} km en la máscara urbana")


def ubicar_tiendas(grilla: Grilla, params: Parametros, rng: np.random.Generator) -> Tiendas:
    """Tiendas propias y de la competencia. La competencia no evita las celdas propias:
    en la ciudad real hay competidores en la misma cuadra."""
    propias = _ubicar(grilla, params.n_propias, params.separacion_propias_km, params.sesgo_centro_propias_km, rng)
    competencia = _ubicar(
        grilla, params.n_competencia, params.separacion_competencia_km, params.sesgo_centro_competencia_km, rng
    )
    bajo, alto = params.atraccion_competencia
    atraccion = rng.uniform(bajo, alto, size=len(competencia))
    return Tiendas(
        propias=np.array(propias, dtype=np.int64),
        competencia=np.array(competencia, dtype=np.int64),
        atraccion_competencia=atraccion,
    )


def efectos_ventas(
    troncal_km: NDArray[np.float64], ingreso_area: NDArray[np.float64], competidores_1km: NDArray[np.float64]
) -> tuple[NDArray[np.float64], NDArray[np.float64], NDArray[np.float64]]:
    """Los tres efectos (en logaritmo) que la simulación le pone a la venta de un local: visibilidad, ingreso
    del área y saturación. Es la regla con que se generan las ventas "observadas" y, en ``verdad.py``, la
    venta que tendría un local nuevo: una sola fórmula para las dos cosas.
    """
    visibilidad = np.where(troncal_km >= UMBRAL_TRONCAL_KM, EFECTO_VISIBILIDAD, 0.0)
    ingreso = EFECTO_INGRESO * np.tanh((ingreso_area - CENTRO_INGRESO) / ANCHO_INGRESO)
    saturacion = -np.minimum(EFECTO_SATURACION * np.maximum(competidores_1km - 1, 0), TOPE_SATURACION)
    return visibilidad, ingreso, saturacion


def simular_ventas_observadas(
    venta_huff: NDArray[np.float64],
    troncal_km: NDArray[np.float64],
    ingreso_area: NDArray[np.float64],
    competidores_1km: NDArray[np.float64],
    rng: np.random.Generator,
) -> VentasObservadas:
    """Venta "observada" = venta de Huff x exp(efectos no lineales + ruido).

    Los efectos son lo que la gravedad no ve y un modelo de ventas tendría que aprender:

    * visibilidad: un escalón de +0,15 (en logaritmo) si el local está sobre una troncal;
    * ingreso del área: una curva en S, ``0,20 x tanh((ingreso - 2,5) / 0,35)``;
    * saturación: -0,08 por cada competidor a 1 km más allá del primero, hasta -0,24
      (guerra de precios que el reparto de Huff no captura);
    * ruido normal de desvío 0,07: lo que ningún atributo explica.
    """
    visibilidad, ingreso, saturacion = efectos_ventas(troncal_km, ingreso_area, competidores_1km)
    ruido = rng.normal(0.0, RUIDO_VENTAS, size=len(venta_huff))
    venta = venta_huff * np.exp(visibilidad + ingreso + saturacion + ruido)
    return VentasObservadas(
        venta=venta,
        efecto_visibilidad=visibilidad,
        efecto_ingreso=ingreso,
        efecto_saturacion=saturacion,
        ruido=ruido,
    )
