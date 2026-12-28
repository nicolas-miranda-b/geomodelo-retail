"""Línea base: las reglas simples que usaría una cadena sin modelo, contra el modelo.

La regla: **abrir en el hexágono libre con más población a 2 km, sin ninguna tienda propia
a menos de X km.** Libre quiere decir sin tienda propia ni de la competencia en el
hexágono, como en el ranking.

Cómo se elige X: la mediana de la distancia de cada tienda propia a su tienda propia más
cercana, redondeada a 0,1 km. Es el espaciado que la cadena ya usa: la regla abre «tan
lejos de las propias como están hoy entre sí». Sale de la red, no de mirar qué X le
conviene al modelo.

La regla no ve la competencia, el ingreso del barrio, la canibalización más allá de X ni el
alquiler. Se compara su sitio con el del modelo (el primero por margen) en venta,
canibalización, venta neta y margen, y se ubica en el ranking del modelo.

**Una segunda regla, más exigente.** La primera no mira a la competencia, y ganarle dice poco. La
segunda sí: **abrir en el hexágono libre con más gasto a 3 km por tienda**, ``gasto a 3 km / (1 +
tiendas a 3 km)``, contando las propias, las de la competencia y la nueva. Usa el gasto por hexágono,
que en este caso es un supuesto, y el mismo radio que el alcance de la gravedad del modelo.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from geomodelo.formato import decimal
from geomodelo.pipeline import Resultado

CRITERIO_DISTANCIA = (
    "mediana de la distancia de cada tienda propia a su tienda propia más cercana, redondeada a 0,1 km: "
    "el espaciado que la cadena ya usa"
)


@dataclass(frozen=True)
class LineaBase:
    radio_poblacion_km: float
    distancia_minima_km: float  # X: ninguna tienda propia más cerca que esto
    sitio_regla: int
    sitio_modelo: int
    poblacion_regla: int  # habitantes a radio_poblacion_km del sitio de la regla
    poblacion_modelo: int
    puesto_regla: int  # puesto del sitio de la regla entre los hexágonos libres, por margen
    libres: int  # hexágonos libres evaluados
    perdida_mes: float  # margen del modelo - margen de la regla (Bs al mes)
    # La segunda regla: gasto por tienda
    radio_gasto_km: float
    sitio_gasto: int
    puesto_gasto: int
    perdida_gasto_mes: float


def distancia_regla(distancias_propias: NDArray[np.float64]) -> float:
    """Mediana de la distancia de cada tienda propia a la propia más cercana, redondeada a 0,1 km."""
    d = distancias_propias.astype(np.float64, copy=True)
    np.fill_diagonal(d, np.inf)
    return round(float(np.median(d.min(axis=1))), 1)


def poblacion_cerca(res: Resultado, radio_km: float) -> NDArray[np.float64]:
    """Habitantes a ``radio_km`` o menos del centro de cada hexágono (el propio incluido)."""
    return np.asarray((res.grilla.distancias <= radio_km) @ res.poblacion.poblacion, dtype=np.float64)


def cumple_regla(res: Resultado, distancia_minima_km: float) -> NDArray[np.bool_]:
    """Hexágonos libres sin ninguna tienda propia a menos de ``distancia_minima_km``."""
    libres = np.ones(len(res.grilla), dtype=bool)
    libres[list(res.ocupadas)] = False
    lejos = (res.grilla.distancias[:, res.tiendas.propias] >= distancia_minima_km).all(axis=1)
    return np.asarray(libres & lejos, dtype=np.bool_)


def sitio_regla(res: Resultado, distancia_minima_km: float, radio_km: float) -> int | None:
    """El hexágono que elige la regla: el de más población cerca entre los que la cumplen.

    Empate: el de menor identificador H3 (el orden de la grilla). None si ninguno la cumple.
    """
    validos = cumple_regla(res, distancia_minima_km)
    if not validos.any():
        return None
    poblacion = np.where(validos, poblacion_cerca(res, radio_km), -1.0)
    return int(np.argmax(poblacion))


def gasto_por_tienda(res: Resultado, radio_km: float) -> NDArray[np.float64]:
    """Gasto (Bs al mes, redondeado) a ``radio_km`` de cada hexágono / (1 + tiendas a ``radio_km``)."""
    cerca = res.grilla.distancias <= radio_km
    gasto = np.round(cerca @ res.poblacion.demanda)
    return np.asarray(gasto / (1 + cerca[:, res.tiendas.todas].sum(axis=1)), dtype=np.float64)


def sitio_regla_gasto(res: Resultado, radio_km: float) -> int:
    """El hexágono libre con más gasto por tienda (empate: el de menor identificador H3)."""
    puntaje = gasto_por_tienda(res, radio_km)
    puntaje[list(res.ocupadas)] = -1.0
    return int(np.argmax(puntaje))


def puesto_entre_libres(res: Resultado, margen: NDArray[np.float64], celda: int) -> int:
    """Puesto de ``celda`` entre todos los hexágonos libres ordenados por margen (1 = el mejor).

    Mismo orden que el ranking: margen redondeado a Bs y, si empatan, identificador H3.
    """
    ocupadas = res.ocupadas
    libres = [k for k in range(len(res.grilla)) if k not in ocupadas]
    orden = sorted(libres, key=lambda k: (-round(float(margen[k])), k))
    return orden.index(celda) + 1


def evaluar(res: Resultado) -> LineaBase | None:
    """Sitio de la regla, sitio del modelo y cuánto se pierde por mes siguiendo la regla."""
    radio = res.params.radio_poblacion_regla_km
    distancia = distancia_regla(res.grilla.distancias[np.ix_(res.tiendas.propias, res.tiendas.propias)])
    regla = sitio_regla(res, distancia, radio)
    if regla is None:
        return None
    modelo = res.mejores_margen[0]
    margen = res.margen
    poblacion = poblacion_cerca(res, radio)
    gasto = sitio_regla_gasto(res, res.params.radio_regla_gasto_km)
    return LineaBase(
        radio_poblacion_km=radio,
        distancia_minima_km=distancia,
        sitio_regla=regla,
        sitio_modelo=modelo,
        poblacion_regla=int(poblacion[regla]),
        poblacion_modelo=int(poblacion[modelo]),
        puesto_regla=puesto_entre_libres(res, margen, regla),
        libres=len(res.grilla) - len(res.ocupadas),
        perdida_mes=float(margen[modelo] - margen[regla]),
        radio_gasto_km=res.params.radio_regla_gasto_km,
        sitio_gasto=gasto,
        puesto_gasto=puesto_entre_libres(res, margen, gasto),
        perdida_gasto_mes=float(margen[modelo] - margen[gasto]),
    )


def texto_regla_gasto(base: LineaBase) -> str:
    """La segunda regla en palabras."""
    radio = decimal(base.radio_gasto_km)
    return f"el hexágono libre con más gasto a {radio} km / (1 + tiendas a {radio} km)"


def texto_regla(base: LineaBase) -> str:
    """La regla en palabras, con sus dos distancias."""
    return (
        f"el hexágono libre con más población a {decimal(base.radio_poblacion_km)} km "
        f"y sin tienda propia a menos de {decimal(base.distancia_minima_km)} km"
    )
