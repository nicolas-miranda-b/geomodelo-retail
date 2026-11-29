"""Los tres sitios lado a lado y las frases generadas desde las cifras."""

from __future__ import annotations

import pytest

from geomodelo.comparacion import ficha, por_que_gana
from geomodelo.decision import Decision
from geomodelo.formato import bs, decimal
from geomodelo.pipeline import Resultado


def test_fichas_cuadran_con_el_pipeline(resultado_chico: Resultado, decision_chica: Decision) -> None:
    res = resultado_chico
    fichas = decision_chica.comparacion.fichas
    assert [f.celda for f in fichas] == res.mejores_margen[: res.params.n_comparar]
    assert [f.puesto for f in fichas] == [1, 2, 3]
    for f in fichas:
        k = f.celda
        assert f.neta == pytest.approx(f.venta - f.canibalizacion, rel=1e-12)
        assert f.margen == float(res.margen[k])
        assert f.margen == pytest.approx(f.neta * f.margen_bruto - f.alquiler_mes - f.costo_fijo, rel=1e-12)
        assert f.propia_km == float(res.grilla.distancias[k, res.tiendas.propias].min())
        cerca = res.grilla.distancias[k] <= res.params.radio_competidores_km
        assert f.troncal_km == float(res.grilla.vias_km["trunk"][cerca].sum())
        assert f.competidores_1km == int(res.evaluacion.competidores[k])


def test_por_que_gana_sale_de_las_cifras(decision_chica: Decision) -> None:
    uno, dos = decision_chica.comparacion.fichas[:2]
    frase = decision_chica.comparacion.por_que
    assert frase.startswith(f"El sitio 1 deja {bs(uno.margen - dos.margen)} más de margen al mes que el sitio 2")
    assert bs(abs(uno.venta - dos.venta)) in frase
    assert bs(abs(uno.canibalizacion - dos.canibalizacion)) in frase


def test_por_que_gana_ordena_por_lo_que_mas_pesa(resultado_chico: Resultado) -> None:
    primero, segundo = resultado_chico.mejores_margen[:2]
    a, b = ficha(resultado_chico, primero), ficha(resultado_chico, segundo)
    frase = por_que_gana(a, b)
    aportes = {
        "vende": abs(a.venta - b.venta) * a.margen_bruto,
        "le quita": abs(a.canibalizacion - b.canibalizacion) * a.margen_bruto,
        "paga": abs(a.alquiler_mes - b.alquiler_mes),
    }
    a_favor = frase.split("; en contra")[0]
    posiciones = {clave: a_favor.find(clave) for clave in aportes if clave in a_favor}
    orden = sorted(posiciones, key=posiciones.__getitem__)
    assert orden == sorted(orden, key=lambda clave: -aportes[clave])


def test_dato_de_campo_cita_el_quiebre_mas_cercano(decision_chica: Decision) -> None:
    q = decision_chica.sensibilidad.mas_cercano()
    frase = decision_chica.comparacion.dato_campo
    if q is None:
        assert frase.startswith("Ningún supuesto")
        return
    assert q.umbral is not None
    assert f"conviene el sitio {q.puesto_rival}" in frase
    if q.factor == "venta_sitio":
        assert bs(q.umbral) in frase
    elif q.factor in ("alquiler_sitio", "alquiler"):
        assert f"Bs {decimal(q.umbral, 0)}" in frase
