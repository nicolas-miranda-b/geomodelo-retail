"""Población e ingreso del censo en la grilla."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from geomodelo.censo import INGRESO_SIN_DATO, cargar_censo, percentil_ponderado
from geomodelo.config import Parametros
from geomodelo.pipeline import Resultado

RAIZ = Path(__file__).resolve().parents[1]


def test_la_tabla_del_censo_carga() -> None:
    censo = cargar_censo(RAIZ / "data" / "censo_h3r8.csv")
    assert censo.total > 1_000_000  # el área metropolitana de Santa Cruz
    assert set(censo.fuente.values()) <= {"hexagono", "grupo_r7", "sin_dato"}


def test_poblacion_de_la_grilla_sale_del_censo(resultado_chico: Resultado) -> None:
    censo = resultado_chico.censo
    assert censo is not None
    for k, celda in enumerate(resultado_chico.grilla.celdas):
        assert resultado_chico.poblacion.poblacion[k] == round(censo.poblacion.get(celda, 0.0))


def test_ingreso_entre_1_y_5(resultado_chico: Resultado) -> None:
    p = resultado_chico.poblacion
    assert np.all((p.ingreso >= 1) & (p.ingreso <= 5))
    assert np.all(p.ingreso[p.poblacion == 0] == INGRESO_SIN_DATO)
    np.testing.assert_allclose(p.demanda, p.poblacion * p.gasto_pc)


def test_percentil_ponderado() -> None:
    x = np.array([3.0, 1.0, 2.0])
    w = np.array([1.0, 1.0, 2.0])
    # orden 1, 2, 3 con pesos 1, 2, 1: puntos medios 0,5/4, 2/4, 3,5/4
    np.testing.assert_allclose(percentil_ponderado(x, w), [3.5 / 4, 0.5 / 4, 2 / 4])


def test_fuente_de_poblacion_invalida() -> None:
    with pytest.raises(ValueError, match="población"):
        Parametros(poblacion="otra")
