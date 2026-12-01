"""Cuánto creerle a la venta estimada de cada sitio: intervalos de predicción y probabilidad de ganar.

**Intervalos (jackknife+, Barber y otros, 2021).** La validación dejando una tienda fuera ya
entrenó n modelos, cada uno sin una tienda (``Validacion.modelos_fuera``). Para un candidato k,
cada modelo i da una corrección ``mu_i(k)`` y deja un residuo ``R_i = |y_i - mu_i(x_i)|`` en la
tienda que no vio. El intervalo de nivel ``1 - a`` de la corrección (en logaritmo) va del
``floor(a (n + 1))``-ésimo menor de ``mu_i(k) - R_i`` al ``ceil((1 - a)(n + 1))``-ésimo menor de
``mu_i(k) + R_i``. No supone normalidad ni que el modelo esté bien especificado; solo que las
tiendas y el candidato son intercambiables. La garantía teórica es ``1 - 2a`` (80 % para un 90 %
nominal); en la práctica suele dar cerca de ``1 - a``. Con pocas tiendas el rango de órdenes se
recorta a ``[1, n]``: con n < 1/a - 1 el intervalo es el más ancho disponible, sin garantía.

La venta nueva se multiplica por ``exp`` de los extremos. La canibalización y el alquiler quedan
fijos (en la ciudad simulada la canibalización es exacta; ver ``verdad.py``), así que el margen
tiene su intervalo con la misma cuenta lineal de siempre.

**Probabilidad de ganar.** Se sortean ``simulaciones`` escenarios con un generador aparte
(``default_rng([semilla, FLUJO_INCERTIDUMBRE])``). En cada uno, un modelo dejando una tienda fuera
al azar da la corrección de todos los sitios del ranking (el error del modelo, común a todos), y a
cada sitio se le suma un residuo dejando una tienda fuera, con signo, sorteado aparte (lo propio de
cada local). Con eso se cuenta en qué fracción de los escenarios cada sitio del ranking es el de
mayor margen y en cuál queda entre los tres primeros.

**Calibración fuera de muestra.** Contra la verdad de la simulación se mide qué fracción de los
hexágonos libres cae de verdad dentro de su intervalo, a varios niveles, y se compara con un
intervalo normal de la corrección del modelo final ± z x el desvío de los residuos dejando una
tienda fuera (la línea base).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from statistics import NormalDist

import numpy as np
from numpy.typing import NDArray

from geomodelo.config import FLUJO_INCERTIDUMBRE
from geomodelo.pipeline import Resultado
from geomodelo.ventas import objetivo
from geomodelo.verdad import Verdad, libres

CUANTILES = (0.05, 0.25, 0.5, 0.75, 0.95)  # del margen simulado de cada sitio del ranking
PRIMEROS = 3  # «entre los tres mejores»


@dataclass(frozen=True)
class Intervalo:
    """Intervalo de la corrección (en logaritmo) de cada candidato, a un nivel."""

    nivel: float
    bajo: NDArray[np.float64]
    alto: NDArray[np.float64]


@dataclass(frozen=True)
class Cobertura:
    """Fracción de hexágonos libres cuya corrección verdadera cae en el intervalo."""

    nivel: float
    jackknife: float  # jackknife+
    normal: float  # línea base: corrección del modelo final ± z x desvío de los residuos
    ancho_jackknife: float  # ancho mediano del intervalo de la venta, en fracción de la venta estimada
    ancho_normal: float


@dataclass(frozen=True)
class Incertidumbre:
    nivel: float
    venta_baja: NDArray[np.float64]  # por candidato (Bs al mes)
    venta_alta: NDArray[np.float64]
    margen_bajo: NDArray[np.float64]
    margen_alto: NDArray[np.float64]
    sitios: tuple[int, ...]  # el ranking por margen
    prob_primero: tuple[float, ...]  # por sitio del ranking
    prob_primeros: tuple[float, ...]  # de quedar entre los ``PRIMEROS``
    cuantiles: tuple[tuple[float, ...], ...]  # margen simulado de cada sitio en ``CUANTILES``
    arrepentimiento_esperado: float  # Bs al mes: E[mejor margen del escenario - margen del sitio 1]
    cobertura: tuple[Cobertura, ...]  # vacía sin la verdad de la simulación


def correcciones_fuera(res: Resultado, filas: NDArray[np.int64] | None = None) -> NDArray[np.float64]:
    """Corrección (log) que da cada modelo dejando una tienda fuera a cada candidato: n x candidatos."""
    x = res.atributos_candidatos if filas is None else res.atributos_candidatos[filas]
    modelos = res.validacion.modelos_fuera[res.validacion.elegido]
    return np.array([m.predecir_log(x) for m in modelos], dtype=np.float64)


def residuos_fuera(res: Resultado) -> NDArray[np.float64]:
    """Residuo con signo de cada tienda con el modelo que no la vio: y_i - mu_i(x_i), en logaritmo."""
    v = res.validacion
    modelos = v.modelos_fuera[v.elegido]
    y = objetivo(v.observada, v.venta_huff)
    loo = np.array([m.predecir_log(res.atributos_propias[[i]])[0] for i, m in enumerate(modelos)])
    return np.asarray(y - loo, dtype=np.float64)


def _orden(k: int, n: int) -> int:
    """Índice (desde 0) del k-ésimo menor, recortado a [1, n]."""
    return min(max(k, 1), n) - 1


def jackknife_mas(mu: NDArray[np.float64], residuos: NDArray[np.float64], nivel: float) -> Intervalo:
    """Intervalo jackknife+ de nivel ``nivel`` para cada columna de ``mu`` (n modelos x candidatos)."""
    n = len(residuos)
    if mu.shape[0] != n:
        raise ValueError("hace falta una fila de predicciones por modelo dejando una tienda fuera")
    a = 1.0 - nivel
    r = np.abs(residuos)[:, None]
    bajo = np.sort(mu - r, axis=0)[_orden(math.floor(a * (n + 1)), n)]
    alto = np.sort(mu + r, axis=0)[_orden(math.ceil((1 - a) * (n + 1)), n)]
    return Intervalo(nivel=nivel, bajo=bajo, alto=alto)


def _ancho(
    intervalo_bajo: NDArray[np.float64], intervalo_alto: NDArray[np.float64], centro: NDArray[np.float64]
) -> float:
    """Ancho mediano del intervalo de la venta, como fracción de la venta estimada."""
    return float(np.median(np.exp(intervalo_alto - centro) - np.exp(intervalo_bajo - centro)))


def coberturas(
    res: Resultado, verdad: Verdad, mu: NDArray[np.float64], residuos: NDArray[np.float64]
) -> tuple[Cobertura, ...]:
    """Cobertura real de los intervalos en los hexágonos libres, a cada nivel de ``niveles_cobertura``."""
    candidatos = libres(res)
    verdadera = verdad.log_correccion[candidatos]
    centro = np.log(res.evaluacion.correccion[candidatos])
    desvio = float(np.std(residuos, ddof=1))
    salida = []
    for nivel in res.params.analisis.niveles_cobertura:
        jk = jackknife_mas(mu[:, candidatos], residuos, nivel)
        z = NormalDist().inv_cdf(0.5 + nivel / 2)
        bajo_n, alto_n = centro - z * desvio, centro + z * desvio
        salida.append(
            Cobertura(
                nivel=nivel,
                jackknife=float(np.mean((jk.bajo <= verdadera) & (verdadera <= jk.alto))),
                normal=float(np.mean((bajo_n <= verdadera) & (verdadera <= alto_n))),
                ancho_jackknife=_ancho(jk.bajo, jk.alto, centro),
                ancho_normal=_ancho(bajo_n, alto_n, centro),
            )
        )
    return tuple(salida)


def simular_margenes(
    res: Resultado, mu_sitios: NDArray[np.float64], residuos: NDArray[np.float64], sitios: list[int]
) -> NDArray[np.float64]:
    """Margen de cada sitio en cada escenario sorteado: simulaciones x sitios (Bs al mes)."""
    a = res.params.analisis
    rng = np.random.default_rng([res.params.semilla, FLUJO_INCERTIDUMBRE])
    n = len(residuos)
    modelo = rng.integers(n, size=a.simulaciones)
    propio = rng.integers(n, size=(a.simulaciones, len(sitios)))
    log_correccion = mu_sitios[modelo] + residuos[propio]
    e, c = res.evaluacion, res.costos
    venta = e.venta_huff[sitios] * np.exp(log_correccion)
    neta = venta - e.canibalizacion[sitios]
    return np.asarray(neta * c.margen_bruto - c.alquiler_mes[sitios] - c.costo_fijo, dtype=np.float64)


def estimar(res: Resultado, verdad: Verdad | None = None) -> Incertidumbre:
    """Intervalos de todos los candidatos, probabilidad de ganar de los sitios del ranking y calibración."""
    nivel = res.params.analisis.nivel_intervalo
    mu = correcciones_fuera(res)
    residuos = residuos_fuera(res)
    intervalo = jackknife_mas(mu, residuos, nivel)
    e, c = res.evaluacion, res.costos
    venta_baja, venta_alta = e.venta_huff * np.exp(intervalo.bajo), e.venta_huff * np.exp(intervalo.alto)
    sitios = list(res.mejores_margen)
    margenes = simular_margenes(res, mu[:, sitios], residuos, sitios)
    # Puesto de cada sitio en cada escenario (0 = el mejor); empate: el de mejor puesto en el ranking.
    puesto = np.argsort(np.argsort(-margenes, axis=1, kind="stable"), axis=1, kind="stable")
    return Incertidumbre(
        nivel=nivel,
        venta_baja=venta_baja,
        venta_alta=venta_alta,
        margen_bajo=c.margen(venta_baja - e.canibalizacion),
        margen_alto=c.margen(venta_alta - e.canibalizacion),
        sitios=tuple(sitios),
        prob_primero=tuple(float(p) for p in (puesto == 0).mean(axis=0)),
        prob_primeros=tuple(float(p) for p in (puesto < PRIMEROS).mean(axis=0)),
        cuantiles=tuple(tuple(float(q) for q in np.quantile(margenes[:, j], CUANTILES)) for j in range(len(sitios))),
        arrepentimiento_esperado=float(np.mean(margenes.max(axis=1) - margenes[:, 0])),
        cobertura=coberturas(res, verdad, mu, residuos) if verdad is not None else (),
    )
