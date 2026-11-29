"""La regla simple de expansión contra el modelo."""

from __future__ import annotations

import numpy as np

from geomodelo.decision import Decision
from geomodelo.linea_base import distancia_regla, poblacion_cerca, puesto_entre_libres
from geomodelo.pipeline import Resultado


def test_distancia_de_la_regla_a_mano() -> None:
    """Mediana de la distancia a la vecina más cercana: 1, 1 y 3 km dan 1 km."""
    d = np.array([[0.0, 1.0, 4.0], [1.0, 0.0, 3.0], [4.0, 3.0, 0.0]])
    assert distancia_regla(d) == 1.0
    assert distancia_regla(np.array([[0.0, 2.04], [2.04, 0.0]])) == 2.0


def test_el_sitio_de_la_regla_cumple_la_regla(resultado_chico: Resultado, decision_chica: Decision) -> None:
    res, base = resultado_chico, decision_chica.linea_base
    assert base is not None
    k = base.sitio_regla
    propias = res.tiendas.propias
    dp = res.grilla.distancias[np.ix_(propias, propias)].copy()
    np.fill_diagonal(dp, np.inf)
    assert base.distancia_minima_km == round(float(np.median(dp.min(axis=1))), 1)
    # Libre y sin ninguna tienda propia a menos de X km.
    assert k not in res.ocupadas
    assert res.grilla.distancias[k, propias].min() >= base.distancia_minima_km
    # Es el de más población a 2 km entre todos los que cumplen la regla.
    poblacion = poblacion_cerca(res, base.radio_poblacion_km)
    cumplen = [
        i
        for i in range(len(res.grilla))
        if i not in res.ocupadas and res.grilla.distancias[i, propias].min() >= base.distancia_minima_km
    ]
    assert poblacion[k] == max(poblacion[i] for i in cumplen)
    assert base.poblacion_regla == int(poblacion[k])


def test_perdida_y_puesto_de_la_regla(resultado_chico: Resultado, decision_chica: Decision) -> None:
    res, base = resultado_chico, decision_chica.linea_base
    assert base is not None
    margen = res.margen
    assert base.sitio_modelo == res.mejores_margen[0]
    assert base.perdida_mes == float(margen[base.sitio_modelo] - margen[base.sitio_regla])
    assert base.perdida_mes >= 0  # el modelo elige el de mayor margen entre los libres
    mejores_que_la_regla = sum(
        1
        for i in range(len(res.grilla))
        if i not in res.ocupadas and round(float(margen[i])) > round(float(margen[base.sitio_regla]))
    )
    assert base.puesto_regla >= mejores_que_la_regla + 1
    assert puesto_entre_libres(res, margen, base.sitio_modelo) == 1
    assert base.libres == len(res.grilla) - len(res.ocupadas)
