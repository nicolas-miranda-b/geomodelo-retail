"""El cálculo completo, de las vías al ranking. Determinista: misma semilla, mismo resultado.

Orden de los pasos (y de las extracciones del generador aleatorio):

1. grilla H3 y atributos de cada hexágono (datos reales de OSM, sin azar);
2. población e ingreso: del Censo 2024 (``censo.py``) o simulados; dos extracciones por celda en
   los dos casos, así las tiendas caen en las mismas celdas;
3. tiendas propias y de la competencia, y la atracción de cada competidor;
4. Huff reparte la demanda entre las tiendas;
5. ventas "observadas" de las tiendas propias (simuladas: Huff x efectos x ruido). Por defecto es el
   mismo Huff del modelo; con ``params.gravedad_verdad``, uno con otro alcance u otro exponente;
6. modelos de ventas validados dejando una tienda fuera; se elige el de menor MAPE;
7. cada hexágono como local nuevo: venta, canibalización, venta neta;
8. alquiler simulado (generador aparte) y margen de contribución; ranking por margen.

El ranking por venta neta se conserva (``mejores``): es el de la demo publicada.
La línea base, la sensibilidad y la comparación de sitios están en ``decision.py``.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
from numpy.typing import NDArray

from geomodelo.censo import Censo, cargar_censo, poblacion_censo
from geomodelo.config import RUTA_CENSO, Parametros
from geomodelo.costos import Costos, calcular_costos
from geomodelo.expansion import Evaluacion, evaluar_sitios, mejores_sitios
from geomodelo.grilla import Grilla, construir_grilla
from geomodelo.huff import Apertura, Reparto, evaluar_aperturas, repartir
from geomodelo.simulacion import (
    Poblacion,
    Tiendas,
    VentasObservadas,
    simular_poblacion,
    simular_ventas_observadas,
    ubicar_tiendas,
)
from geomodelo.ventas import ModeloVentas, Validacion, ajustar_final, atributos, columna, validar_dejando_una_fuera
from geomodelo.vias import ResumenVias, Via, resumen_vias


@dataclass(frozen=True)
class Resultado:
    """Todo lo que calcula una corrida."""

    params: Parametros
    corregido: bool  # False: solo gravedad, como la demo publicada
    censo: Censo | None  # la tabla del censo si la población es la real
    resumen_vias: ResumenVias
    grilla: Grilla
    poblacion: Poblacion
    tiendas: Tiendas
    reparto: Reparto
    observadas: VentasObservadas
    atributos_propias: NDArray[np.float64]
    validacion: Validacion
    modelo: ModeloVentas
    atributos_candidatos: NDArray[np.float64]
    evaluacion: Evaluacion
    mejores: list[int]  # ranking por venta neta (el de la demo publicada)
    costos: Costos
    mejores_margen: list[int]  # ranking principal: por margen de contribución
    huff_verdad_propias: NDArray[np.float64]  # venta de Huff de cada tienda propia con la gravedad de la verdad
    apertura_verdad: Apertura  # cada hexágono como local nuevo, con la gravedad de la verdad

    @property
    def venta_huff_propias(self) -> NDArray[np.float64]:
        return self.reparto.ventas[: len(self.tiendas.propias)]

    @property
    def venta_propias(self) -> NDArray[np.float64]:
        """Venta de cada tienda propia: la observada, o la de Huff si se corre solo gravedad."""
        return self.observadas.venta if self.corregido else self.venta_huff_propias

    @property
    def factor_propias(self) -> NDArray[np.float64]:
        return self.venta_propias / self.venta_huff_propias

    @property
    def margen(self) -> NDArray[np.float64]:
        """Margen de contribución mensual de abrir en cada hexágono (Bs al mes)."""
        return self.costos.margen(self.evaluacion.neta)

    @property
    def ocupadas(self) -> set[int]:
        """Celdas que ya tienen una tienda, propia o de la competencia."""
        return {int(i) for i in self.tiendas.todas}


class RedSinVenta(ValueError):
    """Una tienda propia quedó donde Huff no le asigna venta: no hay cociente que aprender."""


def ejecutar(params: Parametros, vias: list[Via], corregir: bool = True, censo: Censo | None = None) -> Resultado:
    """Corre el geomodelo. Con ``corregir=False``, solo Huff (como la demo publicada).

    Con ``params.poblacion == "censo"`` usa ``censo`` o, si no se pasa, lo lee de ``RUTA_CENSO``.
    """
    return _calcular(params, construir_grilla(vias, params), resumen_vias(vias), corregir, censo)


def reejecutar(res: Resultado, censo: Censo) -> Resultado:
    """La misma corrida con otra tabla del censo: misma grilla, misma semilla, mismas tiendas."""
    return _calcular(res.params, res.grilla, res.resumen_vias, res.corregido, censo)


def con_otra_semilla(res: Resultado, semilla: int, gravedad_verdad: tuple[float, float] | None = None) -> Resultado:
    """Otra ciudad simulada sobre la misma grilla y el mismo censo: otras tiendas, otras ventas, otro alquiler.

    Con ``gravedad_verdad`` = (alcance, exponente), las ventas observadas y la verdad salen de esa gravedad y
    el modelo sigue usando la suya. Las tiendas, los efectos y los ruidos son los mismos de esa semilla.

    Lanza :class:`RedSinVenta` si con esa semilla una tienda propia cae donde no vive nadie a su alcance.
    """
    params = replace(res.params, semilla=semilla, gravedad_verdad=gravedad_verdad)
    return _calcular(params, res.grilla, res.resumen_vias, res.corregido, res.censo)


def _calcular(params: Parametros, grilla: Grilla, vias: ResumenVias, corregir: bool, censo: Censo | None) -> Resultado:
    rng = np.random.default_rng(params.semilla)
    if params.poblacion == "censo":
        censo = censo if censo is not None else cargar_censo(RUTA_CENSO)
        poblacion = poblacion_censo(grilla, censo, rng)
    else:
        censo = None
        poblacion = simular_poblacion(grilla, params.centro, rng)
    tiendas = ubicar_tiendas(grilla, params, rng)

    reparto = repartir(
        poblacion.demanda,
        grilla.distancias[:, tiendas.todas],
        tiendas.atraccion,
        params.alcance_km,
        params.desfase_km,
        params.fuga,
        params.exponente_distancia,
    )
    n_propias = len(tiendas.propias)
    huff_propias = reparto.ventas[:n_propias]
    if not np.all(huff_propias > 0):
        raise RedSinVenta(
            f"con la semilla {params.semilla} una tienda propia queda sin población a su alcance: Huff no le "
            "asigna venta y no hay cociente que aprender; prueba con otra semilla"
        )
    reparto_verdad = reparto
    if not params.conoce_la_gravedad:
        alcance, exponente = params.gravedad_verdad or (params.alcance_km, params.exponente_distancia)
        reparto_verdad = repartir(
            poblacion.demanda,
            grilla.distancias[:, tiendas.todas],
            tiendas.atraccion,
            alcance,
            params.desfase_km,
            params.fuga,
            exponente,
        )
    huff_verdad = reparto_verdad.ventas[:n_propias]
    if not np.all(huff_verdad > 0):
        raise RedSinVenta(f"con la semilla {params.semilla} una tienda propia queda sin venta en la verdad")
    x_propias = atributos(tiendas.propias, huff_propias, grilla, poblacion, tiendas, son_propias=True)
    observadas = simular_ventas_observadas(
        huff_verdad,
        columna(x_propias, "troncal_km"),
        columna(x_propias, "ingreso_1500m"),
        columna(x_propias, "competidores_1km"),
        rng,
    )
    validacion = validar_dejando_una_fuera(x_propias, huff_propias, observadas.venta, params.semilla)
    modelo = ajustar_final(validacion.elegido, x_propias, huff_propias, observadas.venta, params.semilla)

    candidatos = np.arange(len(grilla), dtype=np.int64)
    apertura = evaluar_aperturas(
        reparto,
        grilla.distancias,
        np.arange(n_propias, dtype=np.int64),
        params.alcance_km,
        params.desfase_km,
        exponente=params.exponente_distancia,
    )
    apertura_verdad = apertura
    if not params.conoce_la_gravedad:
        apertura_verdad = evaluar_aperturas(
            reparto_verdad,
            grilla.distancias,
            np.arange(n_propias, dtype=np.int64),
            alcance,
            params.desfase_km,
            exponente=exponente,
        )
    x_candidatos = atributos(candidatos, apertura.venta, grilla, poblacion, tiendas, son_propias=False)
    if corregir:
        correccion = np.exp(modelo.predecir_log(x_candidatos))
        factor = observadas.venta / huff_propias
    else:
        correccion, factor = np.ones(len(grilla)), np.ones(n_propias)
    competidores = (grilla.distancias[:, tiendas.competencia] <= params.radio_competidores_km).sum(axis=1)
    evaluacion = evaluar_sitios(
        apertura, correccion, factor, competidores.astype(np.int64), params.umbral_afectada_bs, params.n_afectadas
    )
    ocupadas = {int(i) for i in tiendas.todas}
    mejores = mejores_sitios(grilla, evaluacion.neta, ocupadas, params.separacion_ranking_km, params.n_mejores)
    costos = calcular_costos(grilla, columna(x_candidatos, "ingreso_1500m"), params.costos, params.semilla)
    mejores_margen = mejores_sitios(
        grilla, costos.margen(evaluacion.neta), ocupadas, params.separacion_ranking_km, params.n_mejores
    )
    return Resultado(
        params=params,
        corregido=corregir,
        censo=censo,
        resumen_vias=vias,
        grilla=grilla,
        poblacion=poblacion,
        tiendas=tiendas,
        reparto=reparto,
        observadas=observadas,
        atributos_propias=x_propias,
        validacion=validacion,
        modelo=modelo,
        atributos_candidatos=x_candidatos,
        evaluacion=evaluacion,
        mejores=mejores,
        costos=costos,
        mejores_margen=mejores_margen,
        huff_verdad_propias=huff_verdad,
        apertura_verdad=apertura_verdad,
    )
