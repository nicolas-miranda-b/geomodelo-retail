"""Máscara urbana, grilla H3 y simulación de población."""

from __future__ import annotations

import h3
import numpy as np
import pytest

from geomodelo.config import Parametros
from geomodelo.geo import km, zona
from geomodelo.grilla import construir_grilla
from geomodelo.pipeline import Resultado
from geomodelo.vias import CLASES, Via, mascara_urbana, peso_vial, resumen_vias


def test_mascara_no_vacia_y_dentro_del_radio(resultado_chico: Resultado) -> None:
    g, p = resultado_chico.grilla, resultado_chico.params
    assert len(g) > 0
    assert list(g.celdas) == sorted(g.celdas)
    assert all(h3.get_resolution(c) == p.resolucion for c in g.celdas)
    for celda in g.celdas:
        assert km(p.centro, h3.cell_to_latlng(celda)) <= p.radio_km


def test_mascara_incluye_las_vecinas_de_las_celdas_con_vias(vias: list[Via], params_chico: Parametros) -> None:
    peso = peso_vial(vias, params_chico.resolucion)
    celdas = set(mascara_urbana(peso, params_chico.resolucion, params_chico.centro, params_chico.radio_km))
    sin_vias = [c for c in celdas if c not in peso]
    assert sin_vias, "la máscara suma las vecinas de las celdas con vías"
    for celda in sin_vias:
        assert any(vecina in peso for vecina in h3.grid_disk(celda, 1))


def test_mascara_vacia_es_un_error(vias: list[Via]) -> None:
    peso = peso_vial(vias, 8)
    with pytest.raises(ValueError, match="vacía"):
        mascara_urbana(peso, 8, (-16.5, -68.15), 5.0)  # La Paz: no hay vías de Santa Cruz ahí


def test_atributos_de_la_grilla(resultado_chico: Resultado) -> None:
    g = resultado_chico.grilla
    assert set(g.vias_km) == set(CLASES)
    total_km = sum(float(v.sum()) for v in g.vias_km.values())
    assert total_km > 0
    assert np.all(g.dist_centro_km >= 0)
    assert 0.70 < g.area_km2 < 0.75  # resolución 8
    np.testing.assert_allclose(np.diag(g.distancias), 0.0)


def test_largo_de_vias_cuadra_con_el_resumen(vias: list[Via]) -> None:
    params = Parametros(radio_km=30.0)  # toda la red adentro
    g = construir_grilla(vias, params)
    resumen = resumen_vias(vias)
    total_grilla = sum(float(v.sum()) for v in g.vias_km.values())
    assert total_grilla == pytest.approx(sum(resumen["km_por_clase"].values()), rel=1e-3)


def test_poblacion_simulada_razonable(resultado_chico: Resultado) -> None:
    p = resultado_chico.poblacion
    assert np.all(p.poblacion >= 0)
    assert np.all((p.ingreso >= 1.0) & (p.ingreso <= 5.0))
    np.testing.assert_allclose(p.demanda, p.poblacion * p.gasto_pc)


def test_zona_en_palabras() -> None:
    centro = (-17.7833, -63.1821)
    assert zona(*centro, centro) == "En el centro"
    assert zona(centro[0] + 0.05, centro[1], centro).startswith("Norte, a 5,5 km")
