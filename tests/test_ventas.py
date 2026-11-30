"""Modelo de ventas y validación dejando una tienda fuera."""

from __future__ import annotations

import numpy as np
import pytest

from geomodelo.pipeline import Resultado
from geomodelo.ventas import (
    ATRIBUTOS,
    DECIMALES_ATRIBUTO,
    DECIMALES_OBJETIVO,
    MODELOS,
    Metricas,
    ModeloVentas,
    a_precision_fija,
    validar_dejando_una_fuera,
)


def _datos(n: int = 10, semilla: int = 7) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    rng = np.random.default_rng(semilla)
    x = rng.normal(size=(n, len(ATRIBUTOS)))
    huff = rng.uniform(1e6, 3e6, size=n)
    observada = huff * np.exp(0.2 * np.tanh(x[:, 2]) + rng.normal(0, 0.05, size=n))
    return x, huff, observada


def test_una_prediccion_por_tienda_y_modelo(resultado_chico: Resultado) -> None:
    v = resultado_chico.validacion
    n = len(resultado_chico.tiendas.propias)
    assert set(v.predicciones) == set(MODELOS)
    for prediccion in v.predicciones.values():
        assert prediccion.shape == (n,)
        assert np.all(np.isfinite(prediccion))
        assert np.all(prediccion > 0)
    assert v.elegido in MODELOS


def test_la_tienda_que_queda_fuera_no_influye_en_su_prediccion() -> None:
    """Si cambia la venta de la tienda 0, su predicción no se mueve: nunca la vio."""
    x, huff, observada = _datos()
    antes = validar_dejando_una_fuera(x, huff, observada, semilla=1)
    distinta = observada.copy()
    distinta[0] *= 3.0
    despues = validar_dejando_una_fuera(x, huff, distinta, semilla=1)
    for modelo in MODELOS:
        assert despues.predicciones[modelo][0] == pytest.approx(antes.predicciones[modelo][0], rel=1e-12)
        assert not np.allclose(despues.predicciones[modelo][1:], antes.predicciones[modelo][1:])


def test_metricas_a_mano() -> None:
    real = np.array([100.0, 200.0])
    m = Metricas.calcular(real, np.array([110.0, 180.0]))
    assert m.mape == pytest.approx(0.10)
    assert m.sesgo == pytest.approx(0.0)
    assert m.mae_bs == pytest.approx(15.0)


def test_correccion_recortada_al_rango_de_entrenamiento() -> None:
    x, huff, observada = _datos(n=12)
    y = np.log(observada / huff)
    modelo = ModeloVentas("ridge", semilla=1).ajustar(x, y)
    extremo = np.full((1, len(ATRIBUTOS)), 1e6)
    visto = np.round(y, DECIMALES_OBJETIVO)  # el objetivo entra al modelo a precisión fija
    assert visto.min() <= modelo.predecir_log(extremo)[0] <= visto.max()


def test_entradas_a_precision_fija() -> None:
    """Bs y conteos a enteros; logaritmos, índice de ingreso y km a seis decimales."""
    assert set(DECIMALES_ATRIBUTO) == set(ATRIBUTOS)
    fila = np.full((1, len(ATRIBUTOS)), 1234.56789012345)
    vista = a_precision_fija(fila)[0]
    for valor, atributo in zip(vista, ATRIBUTOS, strict=True):
        assert valor == (1235.0 if DECIMALES_ATRIBUTO[atributo] == 0 else 1234.567890)
    assert DECIMALES_ATRIBUTO["demanda_3km"] == 0  # un monto en Bs
    assert DECIMALES_ATRIBUTO["log_venta_huff"] == DECIMALES_OBJETIVO == 6
    with pytest.raises(ValueError, match="columnas"):
        a_precision_fija(np.zeros((3, 2)))


def test_el_ultimo_bit_de_las_entradas_no_cambia_el_modelo(resultado_chico: Resultado) -> None:
    """Dos máquinas calculan Huff con los últimos bits distintos: tienen que ajustar el mismo modelo.

    Se imita esa diferencia con un ruido relativo de 10⁻¹³ (cientos de veces el último bit, lo que
    se midió entre procesadores) en atributos y objetivo, al entrenar y al predecir.
    """
    res = resultado_chico
    x, candidatos = res.atributos_propias, res.atributos_candidatos
    y = np.log(res.observadas.venta / res.venta_huff_propias)
    rng = np.random.default_rng(0)

    def otra_maquina(valores: np.ndarray) -> np.ndarray:
        return valores * (1.0 + 1e-13 * rng.uniform(-1.0, 1.0, size=valores.shape))

    assert not np.array_equal(otra_maquina(x), x)
    for nombre in MODELOS:
        aqui = ModeloVentas(nombre, res.params.semilla).ajustar(x, y)
        alla = ModeloVentas(nombre, res.params.semilla).ajustar(otra_maquina(x), otra_maquina(y))
        assert np.array_equal(aqui.predecir_log(candidatos), alla.predecir_log(otra_maquina(candidatos)))
        assert aqui.importancia() == alla.importancia()


def test_modelo_desconocido() -> None:
    with pytest.raises(ValueError, match="desconocido"):
        ModeloVentas("bosque", semilla=1).ajustar(np.zeros((3, 2)), np.zeros(3))
