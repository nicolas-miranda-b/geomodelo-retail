"""Por qué el modelo estima lo que estima: importancia, dependencia parcial y la cascada de un sitio.

* **Importancia por permutación, dejando una tienda fuera.** Para cada atributo se baraja su
  columna entre las tiendas propias (``permutaciones`` veces, generador aparte
  ``default_rng([semilla, FLUJO_EXPLICACION])``) y cada tienda se vuelve a predecir con el modelo
  que no la vio (``Validacion.modelos_fuera``: no se reentrena nada). La importancia es cuánto sube
  el MAPE dejando una tienda fuera. Mide lo que el modelo usa para predecir tiendas que no vio, a
  diferencia de la importancia por reducción de impureza del boosting, que se mide sobre las
  mismas tiendas con que se entrenó y premia a los atributos con muchos cortes posibles.
* **Dependencia parcial.** La corrección media que predice el modelo final si a todas las tiendas
  se les pone el mismo valor de un atributo, contra el efecto que puso la simulación
  (``simulacion.efectos_ventas``). Las dos curvas se centran en la media sobre las tiendas: se
  comparan formas, no niveles. Se marca el rango de las tiendas y el de los hexágonos libres, para
  ver dónde el modelo extrapola.
* **Cascada de un sitio.** Del gasto en la categoría al alcance de un local nuevo hasta su venta
  neta, con el reparto de Huff después de abrir: lo que se compra en la competencia, lo que se
  fuga, lo que sigue en las tiendas propias, la venta de Huff del local, la corrección del modelo de
  ventas y la canibalización. Cada paso es una suma exacta: la cascada cierra al boliviano.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from geomodelo.config import FLUJO_EXPLICACION
from geomodelo.huff import utilidad
from geomodelo.pipeline import Resultado
from geomodelo.simulacion import (
    ANCHO_INGRESO,
    CENTRO_INGRESO,
    EFECTO_INGRESO,
    EFECTO_SATURACION,
    EFECTO_VISIBILIDAD,
    TOPE_SATURACION,
    UMBRAL_TRONCAL_KM,
)
from geomodelo.ventas import ATRIBUTOS, Metricas, columna
from geomodelo.verdad import libres

PERMUTACIONES = 30
# Atributos con un efecto en la simulación, y la grilla en que se dibuja su dependencia parcial.
DEPENDENCIA: dict[str, tuple[float, float, int]] = {
    "ingreso_1500m": (1.0, 5.0, 41),
    "troncal_km": (0.0, 1.5, 31),
    "competidores_1km": (0.0, 5.0, 6),
}
NOMBRE_ATRIBUTO = {
    "log_venta_huff": "Venta de Huff (log)",
    "poblacion_1500m": "Población a 1,5 km",
    "ingreso_1500m": "Ingreso del barrio a 1,5 km",
    "demanda_3km": "Gasto a 3 km",
    "competidores_1km": "Competidores a 1 km",
    "competidores_3km": "Competidores a 3 km",
    "propias_2km": "Tiendas propias a 2 km",
    "troncal_km": "Vía troncal en el hexágono (km)",
    "primaria_km": "Vía primaria en el hexágono (km)",
    "dist_centro_km": "Distancia al centro (km)",
}
CON_EFECTO = frozenset({"ingreso_1500m", "troncal_km", "competidores_1km"})  # los que usa la simulación
PASOS_CASCADA = (
    "gasto",  # gasto en la categoría al alcance del local nuevo
    "competencia",  # se compra en la competencia (después de abrir)
    "fuga",  # se compra fuera de las tiendas modeladas
    "propias",  # sigue en las tiendas propias
    "huff",  # = venta de Huff del local nuevo (subtotal)
    "correccion",  # corrección del modelo de ventas
    "venta",  # = venta nueva (subtotal)
    "canibalizacion",  # lo que pierden las tiendas propias, con su factor observado
    "neta",  # = venta neta (total)
)
NOMBRE_PASO = {
    "gasto": "Gasto en la categoría al alcance",
    "competencia": "Se compra en la competencia",
    "fuga": "Se fuga a otros canales",
    "propias": "Sigue en tus tiendas",
    "huff": "Venta de Huff del local",
    "correccion": "Corrección del modelo de ventas",
    "venta": "Venta nueva",
    "canibalizacion": "Canibalización",
    "neta": "Venta neta",
}
SUBTOTALES = frozenset({"gasto", "huff", "venta", "neta"})


@dataclass(frozen=True)
class Importancia:
    atributo: str
    aumento_mape: float  # cuánto sube el MAPE dejando una tienda fuera al barajar el atributo (fracción)
    desvio: float  # desvío de ese aumento entre permutaciones
    impureza: float | None  # importancia del boosting (None si el modelo no es un boosting)


@dataclass(frozen=True)
class Dependencia:
    atributo: str
    valores: NDArray[np.float64]
    modelo: NDArray[np.float64]  # corrección media del modelo final (log), centrada
    verdad: NDArray[np.float64]  # efecto de la simulación (log), centrado
    rango_tiendas: tuple[float, float]
    rango_libres: tuple[float, float]


@dataclass(frozen=True)
class Explicacion:
    mape_base: float
    importancia: tuple[Importancia, ...]  # de mayor a menor aumento del MAPE
    dependencia: tuple[Dependencia, ...]
    cascada: dict[str, float]  # por paso de ``PASOS_CASCADA``, Bs al mes (restas en negativo)
    sitio: int  # el sitio de la cascada (el 1 del ranking)


def efecto_simulado(atributo: str, valores: NDArray[np.float64]) -> NDArray[np.float64]:
    """El efecto (en logaritmo) que la simulación le pone a la venta según un atributo."""
    if atributo == "ingreso_1500m":
        return np.asarray(EFECTO_INGRESO * np.tanh((valores - CENTRO_INGRESO) / ANCHO_INGRESO), dtype=np.float64)
    if atributo == "troncal_km":
        return np.where(valores >= UMBRAL_TRONCAL_KM, EFECTO_VISIBILIDAD, 0.0)
    if atributo == "competidores_1km":
        return np.asarray(-np.minimum(EFECTO_SATURACION * np.maximum(valores - 1, 0), TOPE_SATURACION))
    return np.zeros_like(valores)


def importancia_permutacion(res: Resultado) -> tuple[float, tuple[Importancia, ...]]:
    """MAPE dejando una tienda fuera y cuánto sube al barajar cada atributo."""
    v = res.validacion
    modelos = v.modelos_fuera[v.elegido]
    x = res.atributos_propias
    n = len(x)
    rng = np.random.default_rng([res.params.semilla, FLUJO_EXPLICACION])
    # Filas a predecir: para cada atributo y permutación, cada tienda con ese atributo de otra tienda.
    ordenes = rng.permuted(np.tile(np.arange(n), (len(ATRIBUTOS), PERMUTACIONES, 1)), axis=2)
    predicho = np.empty((len(ATRIBUTOS), PERMUTACIONES, n))
    for i, modelo in enumerate(modelos):
        filas = np.repeat(x[[i]], len(ATRIBUTOS) * PERMUTACIONES, axis=0).reshape(len(ATRIBUTOS), PERMUTACIONES, -1)
        for a in range(len(ATRIBUTOS)):
            filas[a, :, a] = x[ordenes[a, :, i], a]
        log = modelo.predecir_log(filas.reshape(-1, len(ATRIBUTOS))).reshape(len(ATRIBUTOS), PERMUTACIONES)
        predicho[:, :, i] = v.venta_huff[i] * np.exp(log)
    base = v.metricas[v.elegido].mape
    impureza = res.modelo.importancia()
    salida = []
    for a, nombre in enumerate(ATRIBUTOS):
        aumentos = np.array([Metricas.calcular(v.observada, predicho[a, p]).mape - base for p in range(PERMUTACIONES)])
        salida.append(
            Importancia(
                atributo=nombre,
                aumento_mape=float(aumentos.mean()),
                desvio=float(aumentos.std(ddof=1)),
                impureza=impureza.get(nombre),
            )
        )
    salida.sort(key=lambda i: (-round(i.aumento_mape, 6), ATRIBUTOS.index(i.atributo)))
    return base, tuple(salida)


def dependencia_parcial(res: Resultado) -> tuple[Dependencia, ...]:
    """Dependencia parcial del modelo final en los atributos con efecto, contra el efecto simulado."""
    x = res.atributos_propias
    candidatos = libres(res)
    salida = []
    for atributo, (desde, hasta, puntos) in DEPENDENCIA.items():
        j = ATRIBUTOS.index(atributo)
        valores = np.round(np.linspace(desde, hasta, puntos), 6)
        filas = np.repeat(x[None, :, :], len(valores), axis=0)
        filas[:, :, j] = valores[:, None]
        pd = res.modelo.predecir_log(filas.reshape(-1, len(ATRIBUTOS))).reshape(len(valores), len(x)).mean(axis=1)
        # Centro: la media sobre las tiendas con su propio valor del atributo.
        centro_modelo = float(res.modelo.predecir_log(x).mean())
        verdad = efecto_simulado(atributo, valores)
        centro_verdad = float(efecto_simulado(atributo, x[:, j]).mean())
        propios, libres_j = x[:, j], columna(res.atributos_candidatos, atributo)[candidatos]
        salida.append(
            Dependencia(
                atributo=atributo,
                valores=valores,
                modelo=np.asarray(pd - centro_modelo, dtype=np.float64),
                verdad=np.asarray(verdad - centro_verdad, dtype=np.float64),
                rango_tiendas=(float(propios.min()), float(propios.max())),
                rango_libres=(float(libres_j.min()), float(libres_j.max())),
            )
        )
    return tuple(salida)


def cascada(res: Resultado, sitio: int) -> dict[str, float]:
    """Del gasto al alcance del sitio hasta su venta neta (Bs al mes; las restas, en negativo)."""
    p, r, e = res.params, res.reparto, res.evaluacion
    n = len(res.tiendas.propias)
    v = utilidad(res.grilla.distancias[:, sitio], 1.0, p.alcance_km, p.desfase_km, p.exponente_distancia)
    alcance = res.grilla.distancias[:, sitio] <= p.alcance_km
    d = np.where(alcance, r.demanda, 0.0)
    total = r.total + v
    propias = d @ (r.utilidades[:, :n].sum(axis=1) / total)
    competencia = d @ (r.utilidades[:, n:].sum(axis=1) / total)
    fuga = d @ (r.fuga / total)
    huff = float(e.venta_huff[sitio])
    venta = float(e.venta[sitio])
    canibalizacion = float(e.canibalizacion[sitio])
    return {
        "gasto": float(d.sum()),
        "competencia": -float(competencia),
        "fuga": -float(fuga),
        "propias": -float(propias),
        "huff": huff,
        "correccion": venta - huff,
        "venta": venta,
        "canibalizacion": -canibalizacion,
        "neta": venta - canibalizacion,
    }


def explicar(res: Resultado) -> Explicacion:
    base, importancia = importancia_permutacion(res)
    sitio = res.mejores_margen[0]
    return Explicacion(
        mape_base=base,
        importancia=importancia,
        dependencia=dependencia_parcial(res),
        cascada=cascada(res, sitio),
        sitio=sitio,
    )
