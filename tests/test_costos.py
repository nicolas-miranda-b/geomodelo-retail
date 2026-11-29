"""Costo de ocupación, margen de contribución y ranking por margen."""

from __future__ import annotations

import itertools
from dataclasses import replace

import numpy as np
import pytest

from geomodelo.config import Parametros, SupuestosCosto
from geomodelo.costos import simular_alquiler
from geomodelo.pipeline import Resultado, ejecutar
from geomodelo.ventas import columna
from geomodelo.vias import Via


def test_margen_es_lineal_en_el_alquiler(resultado_chico: Resultado) -> None:
    """margen(t) = margen(0) - t x alquiler x m²: una recta con la pendiente del alquiler del local."""
    c, neta = resultado_chico.costos, resultado_chico.evaluacion.neta
    sin_alquiler = c.margen(neta, mult_alquiler=0.0)
    np.testing.assert_allclose(sin_alquiler, neta * c.margen_bruto - c.costo_fijo)
    for t in (0.5, 1.0, 1.3, 2.7):
        np.testing.assert_allclose(c.margen(neta, mult_alquiler=t), sin_alquiler - t * c.alquiler_mes, rtol=1e-12)
    # Tres puntos alineados: la diferencia por unidad de t es constante.
    pasos = [c.margen(neta, mult_alquiler=t) for t in (0.7, 1.0, 1.3)]
    np.testing.assert_allclose(pasos[1] - pasos[0], pasos[2] - pasos[1], rtol=1e-9, atol=1e-6)


def test_margen_descuenta_la_canibalizacion(resultado_chico: Resultado) -> None:
    """El margen bruto perdido por las otras tiendas propias queda restado."""
    res = resultado_chico
    c, e = res.costos, res.evaluacion
    esperado = (e.venta - e.canibalizacion) * c.margen_bruto - c.alquiler_mes - c.costo_fijo
    np.testing.assert_allclose(res.margen, esperado)


def test_alquiler_sube_con_ingreso_centro_y_troncal(resultado_chico: Resultado) -> None:
    """Sin ruido, el alquiler crece con el ingreso del barrio y la cercanía al centro, y salta sobre una troncal."""
    res = resultado_chico
    g = res.grilla
    sin_ruido = SupuestosCosto(alquiler_ruido=0.0, alquiler_troncal=0.0, alquiler_centro=0.0)
    n = len(g)
    alquiler = simular_alquiler(g, np.linspace(1.0, 5.0, n), sin_ruido, semilla=1)
    assert np.all(np.diff(alquiler) > 0)  # solo el ingreso
    assert alquiler[0] == pytest.approx(sin_ruido.alquiler_base_bs_m2)
    solo_centro = replace(sin_ruido, alquiler_centro=0.8, alquiler_por_ingreso=0.0)
    alquiler = simular_alquiler(g, np.ones(n), solo_centro, semilla=1)
    orden = np.argsort(g.dist_centro_km)
    assert np.all(np.diff(alquiler[orden]) <= 1e-12)  # más lejos, más barato
    con_troncal = replace(sin_ruido, alquiler_troncal=0.2, alquiler_por_ingreso=0.0)
    alquiler = simular_alquiler(g, np.ones(n), con_troncal, semilla=1)
    sobre = g.vias_km["trunk"] >= 0.4
    assert sobre.any()
    np.testing.assert_allclose(alquiler[sobre], 1.2 * con_troncal.alquiler_base_bs_m2)
    np.testing.assert_allclose(alquiler[~sobre], con_troncal.alquiler_base_bs_m2)


def test_alquiler_usa_el_ingreso_del_barrio(resultado_chico: Resultado) -> None:
    res = resultado_chico
    ingreso = columna(res.atributos_candidatos, "ingreso_1500m")
    esperado = simular_alquiler(res.grilla, ingreso, res.params.costos, res.params.semilla)
    np.testing.assert_array_equal(res.costos.alquiler_m2, esperado)
    assert np.all(res.costos.alquiler_m2 > 0)


def test_el_alquiler_no_mueve_la_simulacion(
    vias: list[Via], params_chico: Parametros, resultado_chico: Resultado
) -> None:
    """El ruido del alquiler sale de otro generador: cambiar los supuestos de costo no toca nada más."""
    otros = SupuestosCosto(alquiler_ruido=0.5, local_m2=400.0, margen_bruto=0.3, costo_fijo_bs_mes=90_000.0)
    otra = ejecutar(replace(params_chico, costos=otros), vias)
    np.testing.assert_array_equal(otra.poblacion.poblacion, resultado_chico.poblacion.poblacion)
    np.testing.assert_array_equal(otra.tiendas.todas, resultado_chico.tiendas.todas)
    np.testing.assert_array_equal(otra.observadas.venta, resultado_chico.observadas.venta)
    np.testing.assert_array_equal(otra.evaluacion.neta, resultado_chico.evaluacion.neta)
    assert otra.mejores == resultado_chico.mejores  # el ranking por venta neta no depende de los costos
    assert not np.array_equal(otra.costos.alquiler_m2, resultado_chico.costos.alquiler_m2)


def test_ranking_por_margen_separado_libre_y_ordenado(resultado_chico: Resultado) -> None:
    res = resultado_chico
    mejores = res.mejores_margen
    assert len(mejores) == res.params.n_mejores
    assert len(set(mejores)) == len(mejores)
    assert not res.ocupadas & set(mejores)
    for a, b in itertools.combinations(mejores, 2):
        assert res.grilla.distancias[a, b] >= res.params.separacion_ranking_km
    margenes = np.round(res.margen[mejores])
    assert np.all(np.diff(margenes) <= 0)
    libres = [k for k in range(len(res.grilla)) if k not in res.ocupadas]
    assert margenes[0] == round(float(res.margen[libres].max()))


def test_supuestos_de_costo_invalidos() -> None:
    with pytest.raises(ValueError, match="margen bruto"):
        SupuestosCosto(margen_bruto=1.2)
    with pytest.raises(ValueError, match="m²"):
        SupuestosCosto(local_m2=0.0)
    with pytest.raises(ValueError, match="exponente"):
        Parametros(exponente_distancia=0.0)
