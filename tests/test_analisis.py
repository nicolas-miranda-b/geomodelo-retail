"""Verdad de la simulación, incertidumbre, varias aperturas, explicación y réplicas (ciudad chica)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from geomodelo import aperturas, explicacion, incertidumbre, verdad
from geomodelo.cli import main
from geomodelo.decision import Decision
from geomodelo.figuras_analisis import FIGURAS_ANALISIS
from geomodelo.pipeline import Resultado
from geomodelo.simulacion import efectos_ventas
from geomodelo.ventas import a_precision_fija, columna


def test_la_verdad_es_huff_por_los_efectos_y_un_ruido_propio(resultado_chico: Resultado) -> None:
    ver = verdad.calcular(resultado_chico)
    x = a_precision_fija(resultado_chico.atributos_candidatos)
    efectos = sum(efectos_ventas(columna(x, "troncal_km"), columna(x, "ingreso_1500m"), columna(x, "competidores_1km")))
    ruido = ver.log_correccion - efectos
    np.testing.assert_allclose(ruido, verdad.ruido_candidatos(resultado_chico.params.semilla, len(ruido)))
    assert 0.05 < float(np.std(ruido)) < 0.09  # el desvío de 0,07 de las ventas simuladas
    np.testing.assert_allclose(ver.venta, resultado_chico.evaluacion.venta_huff * np.exp(ver.log_correccion))


def test_solo_huff_no_tiene_verdad_que_comparar(resultado_chico_huff: Resultado) -> None:
    with pytest.raises(ValueError, match="modelo de ventas"):
        verdad.calcular(resultado_chico_huff)


def test_el_oraculo_es_el_mejor_de_verdad(resultado_chico: Resultado) -> None:
    ver = verdad.calcular(resultado_chico)
    con = verdad.contrastar(resultado_chico, ver)
    libres = verdad.libres(resultado_chico)
    assert con.margen_oraculo == pytest.approx(float(ver.margen[libres].max()))
    assert all(con.arrepentimiento(m) >= 0 for m in con.elegido)
    assert con.elegido["modelo"] == resultado_chico.mejores_margen[0]
    assert set(con.error) == {"huff", "ridge", "gbm"}


def test_jackknife_mas_en_un_caso_a_mano() -> None:
    mu = np.zeros((9, 2))
    mu[:, 1] = np.arange(9)
    residuos = np.arange(1.0, 10.0)
    estrecho = incertidumbre.jackknife_mas(mu, residuos, 0.5)
    ancho = incertidumbre.jackknife_mas(mu, residuos, 0.8)
    # n = 9, a = 0,5: el 5.º menor de mu - R y el 5.º menor de mu + R
    assert estrecho.bajo[0] == -5.0
    assert estrecho.alto[0] == 5.0
    assert np.all(ancho.bajo <= estrecho.bajo)
    assert np.all(ancho.alto >= estrecho.alto)


def test_incertidumbre_de_los_sitios(resultado_chico: Resultado, decision_chica: Decision) -> None:
    an = decision_chica.analisis
    assert an is not None
    inc = an.incertidumbre
    assert inc.sitios == tuple(resultado_chico.mejores_margen)
    assert sum(inc.prob_primero) == pytest.approx(1.0)
    assert sum(inc.prob_primeros) == pytest.approx(min(incertidumbre.PRIMEROS, len(inc.sitios)))
    assert np.all(inc.venta_baja <= inc.venta_alta)
    assert np.all(inc.margen_bajo <= inc.margen_alto)
    assert inc.arrepentimiento_esperado >= 0
    for q in inc.cuantiles:
        assert list(q) == sorted(q)
    assert [c.nivel for c in inc.cobertura] == list(resultado_chico.params.analisis.niveles_cobertura)
    assert all(0 <= c.jackknife <= 1 and 0 <= c.normal <= 1 for c in inc.cobertura)


def test_un_plan_de_un_sitio_vale_su_margen(resultado_chico: Resultado) -> None:
    r = aperturas.red(resultado_chico)
    libres = verdad.libres(resultado_chico)
    valores = r.valor(libres[:, None])
    np.testing.assert_allclose(valores, resultado_chico.margen[libres], rtol=1e-9, atol=1e-4)
    np.testing.assert_allclose(r.marginal([])[libres], resultado_chico.margen[libres], rtol=1e-9, atol=1e-4)


def test_dos_aperturas_pegadas_se_canibalizan(resultado_chico: Resultado) -> None:
    r = aperturas.red(resultado_chico)
    uno = resultado_chico.mejores_margen[0]
    g = resultado_chico.grilla
    vecino = min(
        (int(k) for k in verdad.libres(resultado_chico) if k != uno), key=lambda k: float(g.distancias[uno, k])
    )
    juntos = float(r.valor(np.array([[uno, vecino]]))[0])
    separados = float(resultado_chico.margen[uno] + resultado_chico.margen[vecino])
    assert juntos < separados
    # El marginal del vecino, con el sitio 1 ya abierto, es lo que suma de verdad.
    assert float(r.marginal([uno])[vecino]) == pytest.approx(juntos - float(resultado_chico.margen[uno]), rel=1e-9)


def test_plan_greedy_y_optimo(resultado_chico: Resultado, decision_chica: Decision) -> None:
    an = decision_chica.analisis
    assert an is not None
    plan = an.plan
    a = resultado_chico.params.analisis
    assert len(plan.pasos) == a.aperturas
    assert plan.pasos[0].sitio == resultado_chico.mejores_margen[0]
    assert plan.pasos[0].marginal == round(float(resultado_chico.margen[plan.pasos[0].sitio]))
    assert len({p.sitio for p in plan.pasos}) == len(plan.pasos)
    assert not {p.sitio for p in plan.pasos} & resultado_chico.ocupadas
    for exacto in plan.exacto:
        assert exacto.optimo >= exacto.greedy - 1  # el óptimo nunca pierde (salvo redondeo a Bs)
        assert len(exacto.plan_optimo) == exacto.aperturas
    assert plan.ingenuo[0].suma_individual == pytest.approx(plan.ingenuo[0].valor, abs=1e-3)
    for x in plan.ingenuo:
        assert x.valor <= x.suma_individual + 1e-3  # la canibalización entre los nuevos solo resta


def test_la_cascada_cierra(resultado_chico: Resultado) -> None:
    sitio = resultado_chico.mejores_margen[0]
    c = explicacion.cascada(resultado_chico, sitio)
    e = resultado_chico.evaluacion
    assert c["gasto"] + c["competencia"] + c["fuga"] + c["propias"] == pytest.approx(c["huff"], rel=1e-9)
    assert c["huff"] + c["correccion"] == pytest.approx(c["venta"])
    assert c["venta"] + c["canibalizacion"] == pytest.approx(float(e.neta[sitio]))
    assert list(c) == list(explicacion.PASOS_CASCADA)


def test_el_efecto_de_la_explicacion_es_el_de_la_simulacion() -> None:
    valores = np.linspace(0, 5, 11)
    cero = np.zeros_like(valores)
    vis, ing, sat = efectos_ventas(valores, valores, valores)
    np.testing.assert_allclose(
        explicacion.efecto_simulado("troncal_km", valores), efectos_ventas(valores, cero, cero)[0]
    )
    np.testing.assert_allclose(explicacion.efecto_simulado("ingreso_1500m", valores), ing)
    np.testing.assert_allclose(explicacion.efecto_simulado("competidores_1km", valores), sat)
    assert vis.shape == valores.shape


def test_explicacion(decision_chica: Decision) -> None:
    an = decision_chica.analisis
    assert an is not None
    ex = an.explicacion
    aumentos = [i.aumento_mape for i in ex.importancia]
    assert aumentos == sorted(aumentos, reverse=True)
    assert len(ex.importancia) == 10
    assert {d.atributo for d in ex.dependencia} == set(explicacion.DEPENDENCIA)
    for d in ex.dependencia:
        assert len(d.valores) == len(d.modelo) == len(d.verdad)


def test_replicas(resultado_chico: Resultado, decision_chica: Decision) -> None:
    an = decision_chica.analisis
    assert an is not None
    rep = an.replicas
    assert len(rep.ciudades) == resultado_chico.params.analisis.replicas
    assert rep.semillas_probadas >= len(rep.ciudades)
    semillas = [c.semilla for c in rep.ciudades]
    assert semillas == sorted(semillas)
    assert resultado_chico.params.semilla not in semillas
    for c in rep.ciudades:
        assert all(v >= 0 for v in c.arrepentimiento.values())
        assert 0 <= c.cobertura <= 1


def test_reproducir_escribe_todo_con_un_calculo(tmp_path: Path, ruta_vias: Path) -> None:
    readme = tmp_path / "README.md"
    readme.write_text("<!-- cifras:inicio -->\n<!-- cifras:fin -->\n", encoding="utf-8")
    argumentos = ["reproducir", "--rapido", "--vias", str(ruta_vias), "--salidas", str(tmp_path / "out")]
    argumentos += ["--figuras", str(tmp_path / "img"), "--destino", str(tmp_path / "web"), "--readme", str(readme)]
    assert main(argumentos) == 0
    analisis = json.loads((tmp_path / "out" / "analisis.json").read_text(encoding="utf-8"))
    assert set(analisis) >= {"incertidumbre", "verdad", "aperturas", "explicacion", "replicas"}
    web = json.loads((tmp_path / "web" / "geomodelo.json").read_text(encoding="utf-8"))
    assert web["incertidumbre"]["sitios"][0]["h"] == web["comparacion"]["ranking"][0]
    for nombre in ("comparacion.png", *FIGURAS_ANALISIS):
        assert (tmp_path / "img" / nombre).read_bytes()[1:4] == b"PNG", nombre
    texto = (tmp_path / "out" / "reporte.md").read_text(encoding="utf-8")
    assert "Cuánto creerle" in texto  # el párrafo de la incertidumbre va en la recomendación
    assert "## Contra la verdad de la simulación" in texto
    # Lo mismo que los comandos por separado.
    assert main(["build", "--rapido", "--vias", str(ruta_vias), "--salidas", str(tmp_path / "solo")]) == 0
    for nombre in ("analisis.json", "decision.json", "incertidumbre.csv"):
        assert (tmp_path / "out" / nombre).read_bytes() == (tmp_path / "solo" / nombre).read_bytes(), nombre
