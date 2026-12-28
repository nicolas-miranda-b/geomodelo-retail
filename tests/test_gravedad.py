"""La verdad de otra gravedad, que el modelo no conoce, y la segunda regla simple (gasto por tienda)."""

from __future__ import annotations

import csv
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from geomodelo import verdad
from geomodelo.config import SupuestosAnalisis
from geomodelo.decision import Decision
from geomodelo.formato import bs
from geomodelo.linea_base import gasto_por_tienda, sitio_regla_gasto
from geomodelo.pipeline import Resultado, con_otra_semilla
from geomodelo.replicas import OtraGravedad
from geomodelo.reporte import bloque_ingles, bloque_linea_base, bloque_recomendacion
from geomodelo.reporte_analisis import bloque_tecnicas, bloque_titular, bloque_verdad, peor_gravedad
from geomodelo.salidas import escribir_salidas
from geomodelo.simulacion import efectos_ventas
from geomodelo.ventas import a_precision_fija, columna
from geomodelo.web import geomodelo_json

RAIZ = Path(__file__).resolve().parents[1]


def test_la_misma_gravedad_no_cambia_nada(resultado_chico: Resultado) -> None:
    """Pasar la gravedad del modelo como verdad da la corrida publicada, bit a bit."""
    p = resultado_chico.params
    misma = con_otra_semilla(resultado_chico, p.semilla, (p.alcance_km, p.exponente_distancia))
    assert misma.params.conoce_la_gravedad
    assert np.array_equal(misma.observadas.venta, resultado_chico.observadas.venta)
    antes, ahora = verdad.calcular(resultado_chico), verdad.calcular(misma)
    assert np.array_equal(antes.margen, ahora.margen)
    assert np.array_equal(antes.log_correccion, ahora.log_correccion)


@pytest.mark.parametrize("gravedad", [(5.0, 2.0), (3.0, 1.5)])
def test_otra_gravedad_cambia_la_verdad_y_no_el_modelo(
    resultado_chico: Resultado, gravedad: tuple[float, float]
) -> None:
    res = resultado_chico
    otra = con_otra_semilla(res, res.params.semilla, gravedad)
    assert not otra.params.conoce_la_gravedad
    # El Huff del modelo, las tiendas y el alquiler no cambian; el azar de las ventas, tampoco.
    assert np.array_equal(otra.tiendas.todas, res.tiendas.todas)
    assert np.array_equal(otra.evaluacion.venta_huff, res.evaluacion.venta_huff)
    assert np.array_equal(otra.costos.alquiler_m2, res.costos.alquiler_m2)
    assert np.array_equal(otra.observadas.efecto_total, res.observadas.efecto_total)
    # Las ventas observadas salen de la otra gravedad.
    efecto = np.exp(otra.observadas.efecto_total)
    np.testing.assert_allclose(otra.observadas.venta, otra.huff_verdad_propias * efecto)
    assert not np.allclose(otra.huff_verdad_propias, otra.venta_huff_propias)
    # Y la verdad de un local nuevo: venta de la otra gravedad por los mismos efectos, menos lo que ella le quita
    # a cada tienda propia por su factor observado.
    ver = verdad.calcular(otra)
    x = a_precision_fija(otra.atributos_candidatos)
    efectos = sum(efectos_ventas(columna(x, "troncal_km"), columna(x, "ingreso_1500m"), columna(x, "competidores_1km")))
    ruido = verdad.ruido_candidatos(otra.params.semilla, len(otra.grilla))
    venta = otra.apertura_verdad.venta * np.exp(efectos + ruido)
    np.testing.assert_allclose(ver.venta, venta)
    np.testing.assert_allclose(ver.margen, otra.costos.margen(venta - otra.apertura_verdad.perdidas @ efecto))
    ve = otra.evaluacion.venta_huff > 0
    np.testing.assert_allclose(otra.evaluacion.venta_huff[ve] * np.exp(ver.log_correccion[ve]), venta[ve])


def test_mas_alcance_llega_a_mas_gente(resultado_chico: Resultado) -> None:
    """Con 5 km un local nuevo alcanza al menos a quien alcanzaba con 3, repartido entre más tiendas."""
    otra = con_otra_semilla(resultado_chico, resultado_chico.params.semilla, (5.0, 2.0))
    assert np.all(otra.apertura_verdad.venta[otra.evaluacion.venta_huff > 0] > 0)


def test_la_regla_de_gasto_por_tienda(resultado_chico: Resultado, decision_chica: Decision) -> None:
    res, base = resultado_chico, decision_chica.linea_base
    assert base is not None
    d, radio = res.grilla.distancias, base.radio_gasto_km
    puntaje = gasto_por_tienda(res, radio)
    k = base.sitio_gasto
    a_mano = sum(float(res.poblacion.demanda[c]) for c in range(len(res.grilla)) if d[k, c] <= radio)
    tiendas = sum(1 for t in res.tiendas.todas if d[k, t] <= radio)
    assert puntaje[k] == pytest.approx(round(a_mano) / (1 + tiendas))
    libres = [i for i in range(len(res.grilla)) if i not in res.ocupadas]
    assert k in libres
    assert puntaje[k] == max(puntaje[i] for i in libres)
    assert k == sitio_regla_gasto(res, radio)
    assert base.perdida_gasto_mes == float(res.margen[base.sitio_modelo] - res.margen[k])


def test_supuestos_de_las_otras_gravedades() -> None:
    with pytest.raises(ValueError, match="positivos"):
        SupuestosAnalisis(otras_gravedades=((0.0, 2.0),))


def test_sin_otras_gravedades_no_se_informa(resultado_chico: Resultado, decision_chica: Decision) -> None:
    an = decision_chica.analisis
    assert an is not None
    sin = replace(decision_chica, analisis=replace(an, otras_gravedades=()))
    assert "juega con ventaja" not in bloque_titular(resultado_chico, sin)
    assert "Si la gravedad real fuera otra" not in bloque_verdad(resultado_chico, sin)


def _de_alcance(decision: Decision, alcance: float) -> OtraGravedad:
    an = decision.analisis
    assert an is not None
    return next(o for o in an.otras_gravedades if o.alcance_km == alcance)


def test_las_cifras_publicadas(decision: Decision) -> None:
    """Lo que dice el README, contra lo que midió la revisión por separado con las mismas 30 ciudades."""
    an = decision.analisis
    assert an is not None
    con, rep = an.contraste, an.replicas
    # En la mediana gana el modelo; en esta ciudad, la regla de gasto por tienda.
    assert round(float(np.median(rep.de("modelo")))) == 108_293
    assert round(float(np.median(rep.de("regla_gasto")))) == 403_927
    assert con.arrepentimiento("regla_gasto") < con.arrepentimiento("modelo")
    assert con.puesto["regla_gasto"] == 4
    # Con un alcance real de 5 km no acierta nunca y el intervalo cubre mucho menos que lo que dice.
    cinco = _de_alcance(decision, 5.0)
    assert peor_gravedad(an) is cinco
    assert round(float(np.median(cinco.replicas.de("modelo")))) == 269_595
    assert cinco.replicas.entre_primeros("modelo", 1) == 0
    assert float(np.mean([c.cobertura for c in cinco.replicas.ciudades])) == pytest.approx(0.743, abs=0.001)
    assert [(o.alcance_km, o.exponente) for o in an.otras_gravedades] == [(5.0, 2.0), (3.0, 1.5), (3.0, 2.5)]
    # Son las mismas ciudades.
    for o in an.otras_gravedades:
        assert [c.semilla for c in o.replicas.ciudades] == [c.semilla for c in rep.ciudades]


def test_el_readme_dice_las_dos_cosas_y_la_ventaja(completo: Resultado, decision: Decision) -> None:
    an = decision.analisis
    assert an is not None
    con = an.contraste
    titular = bloque_titular(completo, decision)
    primera = titular.splitlines()[0]  # el párrafo de la decisión, no solo la tabla
    assert "En esta ciudad pasa lo contrario: la regla de gasto por tienda elige mejor que el modelo" in primera
    assert bs(con.arrepentimiento("regla_gasto")) in primera
    assert "El modelo juega con ventaja" in primera
    assert "Si el alcance real fuera de 5 km" in primera
    assert "no acertaría el mejor sitio en ninguna de las 30 ciudades" in primera
    assert "no elige el mejor de verdad en ninguna de las 30" in titular
    assert "sus intervalos de 90 % cubren 74 %" in titular
    for bloque in (bloque_recomendacion(completo, decision), bloque_verdad(completo, decision)):
        assert "alcance real" in bloque
        assert bs(269_595) in bloque
    linea_base = bloque_linea_base(completo, decision)
    assert "| Regla de gasto por tienda |" in linea_base.replace("| Regla simple | ", "| ")
    assert "elige mejor que el modelo" in linea_base
    assert "regla de gasto por tienda" in bloque_tecnicas(completo, decision)
    ingles = bloque_ingles(completo, decision)
    assert "the other way round" in ingles
    assert "none of the 30 cities" in ingles
    readme = (RAIZ / "README.md").read_text(encoding="utf-8")
    limites = readme[readme.index("## Límites") : readme.index("## Qué haría falta")]
    assert "El modelo conoce la gravedad que genera la verdad." in limites
    assert "una regla simple elige mejor que el modelo" in limites


def test_salidas_y_json(resultado_chico: Resultado, decision_chica: Decision, tmp_path: Path) -> None:
    rutas = {r.name: r for r in escribir_salidas(resultado_chico, tmp_path, decision_chica)}
    with rutas["gravedades.csv"].open(encoding="utf-8-sig", newline="") as archivo:
        filas = list(csv.DictReader(archivo))
    assert {(f["alcance_km"], f["conocida_por_el_modelo"]) for f in filas} == {("3.0", "sí"), ("5.0", "no")}
    web = geomodelo_json(resultado_chico, decision_chica)["replicas"]["otras_gravedades"]
    assert [(o["alcance_km"], o["exponente"]) for o in web] == [(5.0, 2.0)]
    assert set(web[0]) == {"alcance_km", "exponente", "ciudades", "cobertura", "metodos"}
    assert all(set(m) == {"id", "nombre", "mediana", "mejor", "top3", "aqui", "puesto_aqui"} for m in web[0]["metodos"])
    modelo = next(m for m in web[0]["metodos"] if m["id"] == "modelo")
    fila = next(f for f in filas if f["alcance_km"] == "5.0" and f["metodo"] == "modelo")
    assert int(fila["arrepentimiento_mediano_bs"]) == modelo["mediana"]
    assert int(fila["puesto_en_esta_ciudad"]) == modelo["puesto_aqui"]
