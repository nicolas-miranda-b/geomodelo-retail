"""Sensibilidad del ganador y quiebres analíticos contra el recálculo."""

from __future__ import annotations

import numpy as np
import pytest

from geomodelo.decision import Decision
from geomodelo.pipeline import Resultado
from geomodelo.sensibilidad import (
    FACTORES,
    ganador,
    margen_escenario,
    multiplicadores,
    neta_recalculada,
    quiebre_lineal,
)

# El ranking compara márgenes redondeados a Bs: el paso tiene que mover el margen más que eso.
EPS = 1e-3


def test_multiplicadores_simetricos_con_el_uno_al_medio() -> None:
    valores = multiplicadores(0.3, 5)
    np.testing.assert_allclose(valores, [0.7, 0.85, 1.0, 1.15, 1.3])
    assert valores[2] == 1.0


def test_recalculo_sin_cambios_es_el_caso_base(resultado_chico: Resultado) -> None:
    """Rehacer Huff con la misma demanda y el mismo exponente da exactamente la venta neta del pipeline."""
    np.testing.assert_array_equal(neta_recalculada(resultado_chico), resultado_chico.evaluacion.neta)


def test_multiplicador_uno_coincide_con_el_caso_base(resultado_chico: Resultado, decision_chica: Decision) -> None:
    res, sens = resultado_chico, decision_chica.sensibilidad
    lider = res.mejores_margen[0]
    for factor in FACTORES:
        (base,) = [e for e in sens.de(factor) if e.multiplicador == 1.0]
        assert base.ganador == lider
        assert not base.cambia
        assert base.margen_ganador == pytest.approx(float(res.margen[lider]), rel=1e-12)
        np.testing.assert_allclose(base.margen_sitios, res.margen[list(sens.sitios)], rtol=1e-12)
        np.testing.assert_allclose(margen_escenario(res, factor, 1.0), res.margen, rtol=1e-12)


def test_demanda_escala_la_venta_neta(resultado_chico: Resultado) -> None:
    """Huff es lineal en la demanda y la corrección queda fija: la venta neta escala igual."""
    res = resultado_chico
    for t in (0.8, 1.2):
        np.testing.assert_allclose(neta_recalculada(res, mult_demanda=t), t * res.evaluacion.neta, rtol=1e-10)


def test_el_exponente_cambia_el_reparto(resultado_chico: Resultado) -> None:
    res = resultado_chico
    plano, empinado = neta_recalculada(res, exponente=1.5), neta_recalculada(res, exponente=2.5)
    assert not np.allclose(plano, empinado)


def test_quiebre_lineal_a_mano() -> None:
    # Líder: 10 - 2t; rival: 8 - t. Se cruzan en t = 2 (10 - 4 = 8 - 2 = 6).
    assert quiebre_lineal(10.0, -2.0, 8.0, -1.0) == pytest.approx(2.0)
    assert quiebre_lineal(10.0, -1.0, 8.0, -1.0) is None  # paralelas
    assert quiebre_lineal(10.0, -1.0, 8.0, -2.0) is None  # se cruzarían con t negativo


def test_quiebre_analitico_coincide_con_el_recalculo(resultado_chico: Resultado, decision_chica: Decision) -> None:
    """Justo antes del quiebre gana el sitio 1; justo después, el rival (recalculando todo el escenario)."""
    res, sens = resultado_chico, decision_chica.sensibilidad
    lider = sens.sitios[0]
    revisados = 0
    for q in sens.quiebres:
        if q.factor not in ("alquiler", "demanda") or q.multiplicador is None or q.rival is None:
            continue
        t = q.multiplicador
        antes, despues = (t * (1 - EPS), t * (1 + EPS)) if t > 1 else (t * (1 + EPS), t * (1 - EPS))
        en_quiebre = margen_escenario(res, q.factor, t)
        assert en_quiebre[lider] == pytest.approx(float(en_quiebre[q.rival]), rel=1e-8)
        if q.contra_cualquiera:  # el primer cruce de cualquier libre cambia el ganador del ranking
            assert ganador(res, margen_escenario(res, q.factor, antes)) == lider
            assert ganador(res, margen_escenario(res, q.factor, despues)) == q.rival
        else:
            margen_antes = margen_escenario(res, q.factor, antes)
            margen_despues = margen_escenario(res, q.factor, despues)
            assert margen_antes[lider] > margen_antes[q.rival]
            assert margen_despues[lider] < margen_despues[q.rival]
        revisados += 1
    assert revisados >= 4


def test_quiebres_de_un_sitio(resultado_chico: Resultado, decision_chica: Decision) -> None:
    """Con el alquiler o la venta nueva del sitio 1 en el umbral, su margen iguala al del rival."""
    res, sens = resultado_chico, decision_chica.sensibilidad
    c, e, margen = res.costos, res.evaluacion, res.margen
    lider = sens.sitios[0]
    for q in sens.quiebres:
        if q.factor not in ("alquiler_sitio", "venta_sitio") or q.multiplicador is None or q.rival is None:
            continue
        assert q.umbral is not None
        if q.factor == "alquiler_sitio":
            assert q.umbral == pytest.approx(q.multiplicador * float(c.alquiler_m2[lider]))
            nuevo = float(margen[lider]) - (q.umbral - float(c.alquiler_m2[lider])) * c.local_m2
        else:
            assert q.umbral == pytest.approx(q.multiplicador * float(e.venta[lider]))
            nuevo = float(margen[lider]) - (float(e.venta[lider]) - q.umbral) * c.margen_bruto
        assert nuevo == pytest.approx(float(margen[q.rival]), rel=1e-9)


def test_el_quiebre_mas_cercano_es_el_de_menor_cambio(decision_chica: Decision) -> None:
    sens = decision_chica.sensibilidad
    cercano = sens.mas_cercano()
    validos = [q for q in sens.quiebres if q.en_rango and not q.contra_cualquiera]
    if not validos:
        assert cercano is None
        return
    assert cercano is not None
    assert cercano.distancia == min(q.distancia for q in validos)
