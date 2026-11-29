"""Modelo de Huff: cuotas, alcance y equivalencia con el cálculo celda por celda de la demo."""

from __future__ import annotations

import numpy as np
import pytest

from geomodelo.huff import evaluar_aperturas, repartir, utilidad
from geomodelo.pipeline import Resultado


def test_cuotas_mas_fuga_suman_uno(resultado_chico: Resultado) -> None:
    reparto = resultado_chico.reparto
    suma = reparto.cuotas.sum(axis=1) + reparto.cuota_fuga
    np.testing.assert_allclose(suma, 1.0, rtol=0, atol=1e-12)


def test_cuotas_suman_uno_en_un_caso_a_mano() -> None:
    distancias = np.array([[0.0, 1.0, 5.0], [2.0, 0.5, 0.5]])  # 2 celdas x 3 tiendas
    reparto = repartir(np.array([100.0, 50.0]), distancias, np.array([1.0, 0.8, 1.0]), 3.0, 0.25, 0.12)
    np.testing.assert_allclose(reparto.cuotas.sum(axis=1) + reparto.cuota_fuga, 1.0)
    assert reparto.cuotas[0, 2] == 0.0  # a 5 km no compite
    # La venta total de las tiendas más la fuga es toda la demanda.
    fuga = float((reparto.demanda * reparto.cuota_fuga).sum())
    assert reparto.ventas.sum() + fuga == pytest.approx(150.0)


def test_utilidad_es_atraccion_sobre_distancia_al_cuadrado() -> None:
    d = np.array([0.0, 0.75, 3.0, 3.01])
    u = utilidad(d, 2.0, alcance_km=3.0, desfase_km=0.25)
    np.testing.assert_allclose(u[:3], 2.0 / (d[:3] + 0.25) ** 2)
    assert u[3] == 0.0


def test_vectorizado_igual_al_bucle_de_la_demo(resultado_chico: Resultado) -> None:
    """Reimplementa el cálculo celda por celda de la demo original y compara."""
    res, p = resultado_chico, resultado_chico.params
    d, demanda = res.grilla.distancias, res.poblacion.demanda
    tiendas, atraccion = res.tiendas.todas, res.tiendas.atraccion
    n_propias = len(res.tiendas.propias)

    def u(celda: int, tienda: int, pull: float) -> float:
        dist = d[celda, tienda]
        return pull / (dist + p.desfase_km) ** 2 if dist <= p.alcance_km else 0.0

    base = [[u(c, int(t), float(a)) for t, a in zip(tiendas, atraccion, strict=True)] for c in range(len(d))]
    totales = [sum(fila) + p.fuga for fila in base]
    ventas = [sum(demanda[c] * base[c][i] / totales[c] for c in range(len(d))) for i in range(n_propias)]
    np.testing.assert_allclose(res.venta_huff_propias, ventas, rtol=1e-12)

    apertura = evaluar_aperturas(res.reparto, d, np.arange(n_propias), p.alcance_km, p.desfase_km)
    for candidato in range(0, len(d), 7):
        venta, perdidas = 0.0, [0.0] * n_propias
        for c in range(len(d)):
            v = u(c, candidato, 1.0)
            if v == 0.0:
                continue
            venta += demanda[c] * v / (totales[c] + v)
            for i in range(n_propias):
                perdidas[i] += demanda[c] * base[c][i] * (1 / totales[c] - 1 / (totales[c] + v))
        assert apertura.venta[candidato] == pytest.approx(venta, rel=1e-12)
        np.testing.assert_allclose(apertura.perdidas[candidato], perdidas, rtol=1e-12, atol=1e-9)
