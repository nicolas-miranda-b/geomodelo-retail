"""Canibalización y ranking de sitios."""

from __future__ import annotations

import itertools

import numpy as np
import pytest

from geomodelo.expansion import evaluar_sitios
from geomodelo.huff import Apertura
from geomodelo.pipeline import Resultado


def test_canibalizacion_nunca_negativa(resultado_chico: Resultado) -> None:
    e = resultado_chico.evaluacion
    assert np.all(e.perdidas >= 0)
    assert np.all(e.canibalizacion >= 0)
    np.testing.assert_allclose(e.neta, e.venta - e.canibalizacion)


def test_canibalizacion_crece_cerca_de_una_tienda_propia(resultado_chico: Resultado) -> None:
    """Un local sobre una tienda propia le quita más que uno a más del alcance."""
    res = resultado_chico
    tienda = int(res.tiendas.propias[0])
    lejos = int(np.argmax(res.grilla.distancias[tienda]))
    assert res.grilla.distancias[tienda, lejos] > res.params.alcance_km
    assert res.evaluacion.perdidas[tienda, 0] > 0
    assert res.evaluacion.perdidas[lejos, 0] == 0


def test_factores_negativos_se_rechazan() -> None:
    apertura = Apertura(venta=np.ones(2), perdidas=np.ones((2, 3)))
    with pytest.raises(ValueError, match="negativos"):
        evaluar_sitios(apertura, np.ones(2), np.array([1.0, -0.5, 1.0]), np.zeros(2, dtype=np.int64), 0.0, 3)


def test_afectadas_ordenadas_y_sobre_el_umbral() -> None:
    apertura = Apertura(venta=np.array([10_000.0]), perdidas=np.array([[300.0, 4_000.0, 900.0, 2_000.0]]))
    e = evaluar_sitios(apertura, np.ones(1), np.ones(4), np.zeros(1, dtype=np.int64), 500.0, 3)
    assert e.afectadas[0] == [(1, 4_000.0), (3, 2_000.0), (2, 900.0)]


def test_ranking_separado_sin_repetir_y_libre(resultado_chico: Resultado) -> None:
    res = resultado_chico
    mejores = res.mejores
    assert len(mejores) == res.params.n_mejores
    assert len(set(mejores)) == len(mejores)
    ocupadas = {int(c) for c in res.tiendas.todas}
    assert not ocupadas & set(mejores)
    for a, b in itertools.combinations(mejores, 2):
        assert res.grilla.distancias[a, b] >= res.params.separacion_ranking_km
    netas = res.evaluacion.neta[mejores]
    assert np.all(np.diff(np.round(netas)) <= 0)  # de mayor a menor


def test_el_primero_es_el_mejor_libre(resultado_chico: Resultado) -> None:
    res = resultado_chico
    ocupadas = {int(c) for c in res.tiendas.todas}
    libres = [k for k in range(len(res.grilla)) if k not in ocupadas]
    assert round(res.evaluacion.neta[res.mejores[0]]) == round(max(res.evaluacion.neta[libres]))
