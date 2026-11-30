"""Cobertura del censo: el estado de cada hexágono y la cota de lo que el INE no publica."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from geomodelo.censo import ESTADOS, POBLACION_OFICIAL, SIN_DATO, SIN_MANZANOS, cargar_censo
from geomodelo.cobertura import RADIO_CERCA_KM, evaluar
from geomodelo.config import Parametros, escenario_chico
from geomodelo.decision import Decision, decidir
from geomodelo.pipeline import Resultado, ejecutar, reejecutar
from geomodelo.reporte import bloque_cobertura
from geomodelo.salidas import cobertura_json, decision_json, hexagonos_geojson, resumen
from geomodelo.vias import Via
from geomodelo.web import geomodelo_json

RAIZ = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def completo(vias: list[Via]) -> Resultado:
    """La ciudad entera, que es donde hay hexágonos sin dato (la chica no tiene ninguno)."""
    return ejecutar(Parametros(), vias)


@pytest.fixture(scope="module")
def decision(completo: Resultado) -> Decision:
    return decidir(completo)


def test_la_tabla_dice_cuanta_gente_no_ubica() -> None:
    censo = cargar_censo(RAIZ / "data" / "censo_h3r8.csv")
    assert censo.sin_ubicar == round(POBLACION_OFICIAL - censo.total) == 2163
    assert censo.celdas_sin_dato == 237
    assert cargar_censo(RAIZ / "data" / "censo_h3r8.csv", oficial=None).sin_ubicar == 0
    sin_dato = next(celda for celda, fuente in censo.fuente.items() if fuente == SIN_DATO)
    assert censo.estado(sin_dato) == SIN_DATO
    assert sin_dato not in censo.poblacion  # vacío en la tabla: no es un cero
    assert censo.estado("no-esta-en-la-tabla") == SIN_MANZANOS


def test_fuente_desconocida_no_carga(tmp_path: Path) -> None:
    ruta = tmp_path / "censo.csv"
    ruta.write_text(
        "h3,fuente,poblacion,nse_indice,nse_quintil\n888b220161fffff,inventada,10,0.1,3\n", encoding="utf-8"
    )
    with pytest.raises(ValueError, match="fuente desconocida"):
        cargar_censo(ruta)


def test_cada_hexagono_tiene_su_estado(completo: Resultado, decision: Decision) -> None:
    cob = decision.cobertura
    assert cob is not None
    assert len(cob.estados) == len(completo.grilla)
    assert set(cob.estados) <= set(ESTADOS)
    assert cob.conteo == {"hexagono": 454, "grupo_r7": 5, "sin_dato": 14, "sin_manzanos": 71}
    poblacion = completo.poblacion.poblacion
    for k, estado in enumerate(cob.estados):
        if estado in (SIN_DATO, SIN_MANZANOS):
            assert poblacion[k] == 0
        else:
            assert poblacion[k] > 0
    assert sum(cob.poblacion.values()) == int(poblacion.sum())
    assert cob.poblacion[SIN_DATO] == cob.poblacion[SIN_MANZANOS] == 0


def test_la_cota_no_reconstruye_ninguna_celda(completo: Resultado, decision: Decision) -> None:
    """A todos los hexágonos sin dato se les pone el mismo número: el total público del área."""
    cob = decision.cobertura
    assert cob is not None
    assert cob.cota is not None
    assert completo.censo is not None
    cota = cob.cota
    assert cota.por_celda == cob.sin_ubicar == completo.censo.sin_ubicar
    assert cota.poblacion == cota.por_celda * len(cob.sin_dato)
    assert cota.demanda > 0


def test_con_el_modelo_fijo_la_cota_solo_mueve_lo_que_esta_al_alcance(completo: Resultado, decision: Decision) -> None:
    """La gente de un hexágono sin dato solo le compra a un local que esté dentro del alcance de Huff."""
    cob = decision.cobertura
    assert cob is not None
    assert cob.cota is not None
    distancia = completo.grilla.distancias[:, cob.sin_dato].min(axis=1)
    lejos = distancia > completo.params.alcance_km
    assert lejos.any()
    assert (~lejos).any()
    np.testing.assert_allclose(cob.cota.margen[lejos], completo.margen[lejos], rtol=1e-12)
    assert np.any(cob.cota.margen[~lejos] != completo.margen[~lejos])
    assert cob.cota.margen[cob.sin_dato].max() > completo.margen[cob.sin_dato].max()


def test_la_cota_no_cambia_la_decision_de_este_caso(completo: Resultado, decision: Decision) -> None:
    cob = decision.cobertura
    assert cob is not None
    assert cob.cota is not None
    n = completo.params.n_comparar
    assert list(cob.cota.mejores[:n]) == completo.mejores_margen[:n]
    assert list(cob.cota.mejores_rehecho[:n]) == completo.mejores_margen[:n]
    assert cob.distancia_mejores_km is not None
    assert cob.distancia_mejores_km > completo.params.alcance_km
    assert all(cob.estados[k] == "hexagono" for k in completo.mejores_margen)
    mejor, con_cota = cob.mejor_sin_dato(), cob.mejor_sin_dato(cob.cota.margen)
    assert mejor is not None
    assert con_cota is not None
    assert con_cota <= mejor
    assert cob.puesto_libres(completo.mejores_margen[0]) == 1


def test_rehacer_con_la_misma_tabla_da_lo_mismo(completo: Resultado) -> None:
    assert completo.censo is not None
    otra = reejecutar(completo, completo.censo)
    np.testing.assert_array_equal(otra.margen, completo.margen)
    assert otra.mejores_margen == completo.mejores_margen


def test_libres_cerca_de_un_hexagono_sin_dato(completo: Resultado, decision: Decision) -> None:
    cob = decision.cobertura
    assert cob is not None
    distancia = completo.grilla.distancias[:, cob.sin_dato].min(axis=1)
    esperado = sum(1 for k in cob.libres if cob.estados[k] != SIN_DATO and distancia[k] <= RADIO_CERCA_KM)
    assert cob.libres_cerca == esperado > 0
    assert len(cob.libres) == len(completo.grilla) - len(completo.ocupadas)


def test_un_hexagono_sin_dato_al_lado_del_mejor_sitio_si_lo_mueve(resultado_chico: Resultado) -> None:
    """En la ciudad chica se marca sin dato al vecino más poblado del sitio 1: ahí la cota tiene que notarse."""
    res = resultado_chico
    censo = res.censo
    assert censo is not None
    sitio = res.mejores_margen[0]
    vecinos = [k for k in np.argsort(res.grilla.distancias[sitio]) if k != sitio][:6]
    vecino = max(vecinos, key=lambda k: int(res.poblacion.poblacion[k]))
    celda = res.grilla.celdas[vecino]
    tabla = {c: p for c, p in censo.poblacion.items() if c != celda}
    reservado = replace(censo, poblacion=tabla, fuente={**censo.fuente, celda: SIN_DATO}, sin_ubicar=5000)
    otra = reejecutar(res, reservado)
    cob = evaluar(otra)
    assert cob is not None
    assert cob.cota is not None
    assert cob.sin_dato == [vecino]
    assert otra.poblacion.poblacion[vecino] == 0
    assert cob.cota.poblacion == 5000
    assert cob.cota.margen[sitio] > otra.margen[sitio]  # el vecino del hexágono reservado vende más con la cota
    assert cob.distancia_mejores_km is not None
    assert cob.distancia_mejores_km < otra.params.alcance_km
    texto = bloque_cobertura(otra, decidir(otra))
    assert "fuera del alcance" not in texto
    assert "pasa de Bs" in texto


def test_sin_gente_por_ubicar_no_hay_cota(resultado_chico: Resultado) -> None:
    res = resultado_chico
    assert res.censo is not None
    cob = evaluar(res)
    assert cob is not None
    assert cob.sin_dato == []
    assert cob.cota is None
    assert cob.libres_cerca == 0
    assert cob.distancia_mejores_km is None
    assert "no hay nada que acotar" in bloque_cobertura(res, decidir(res))
    celda = res.grilla.celdas[0]
    reservado = replace(res.censo, fuente={**res.censo.fuente, celda: SIN_DATO}, sin_ubicar=0)
    sin_residuo = evaluar(replace(res, censo=reservado))
    assert sin_residuo is not None
    assert sin_residuo.sin_dato == [0]
    assert sin_residuo.cota is None


def test_con_la_poblacion_simulada_no_hay_cobertura(vias: list[Via]) -> None:
    res = ejecutar(escenario_chico(poblacion="simulada"), vias)
    dec = decidir(res)
    assert dec.cobertura is None
    assert decision_json(res, dec)["cobertura_censo"] is None
    assert "cobertura" not in geomodelo_json(res, dec)
    assert all("cob" not in h for h in geomodelo_json(res, dec)["hexagonos"])
    assert all("cobertura_censo" not in f["properties"] for f in hexagonos_geojson(res)["features"])
    assert "cobertura_censo" not in resumen(res)["ciudad"]
    assert "simulada" in bloque_cobertura(res, dec)


def test_el_estado_va_en_las_salidas(completo: Resultado, decision: Decision) -> None:
    cob = decision.cobertura
    assert cob is not None
    geojson = hexagonos_geojson(completo)
    assert [f["properties"]["cobertura_censo"] for f in geojson["features"]] == list(cob.estados)
    web = geomodelo_json(completo, decision)
    assert [h["cob"] for h in web["hexagonos"]] == list(cob.estados)
    assert all(h["pob"] == 0 and h["dem"] == 0 for h in web["hexagonos"] if h["cob"] in (SIN_DATO, SIN_MANZANOS))
    assert resumen(completo)["ciudad"]["cobertura_censo"] == cob.conteo
    assert set(web["cobertura"]) == {"hexagonos", "sin_ubicar", "hexagonos_sin_dato_area", "cota"}
    assert web["cobertura"]["hexagonos"] == cob.conteo
    assert set(web["cobertura"]["cota"]) == {
        "por_hexagono",
        "personas",
        "mismos_sitios",
        "cambio_margen_fijo",
        "cambio_margen_rehecho",
    }
    assert web["cobertura"]["cota"]["mismos_sitios"] is True
    assert web["cobertura"]["cota"]["cambio_margen_fijo"] == 0.0


def test_la_cobertura_en_decision_json(completo: Resultado, decision: Decision) -> None:
    datos = cobertura_json(completo, decision.cobertura)
    assert datos is not None
    assert datos == decision_json(completo, decision)["cobertura_censo"]
    assert {e: datos["estados"][e]["hexagonos"] for e in ESTADOS} == resumen(completo)["ciudad"]["cobertura_censo"]
    assert datos["area_metropolitana"] == {"personas_sin_ubicar": 2163, "hexagonos_sin_dato": 237}
    assert datos["libres_sin_dato"] == 14
    cota = datos["cota"]
    for medida in ("modelo_fijo", "todo_rehecho"):
        assert cota[medida]["mismos_sitios_comparados"] is True
        assert len(cota[medida]["ranking_margen"]) == completo.params.n_mejores
    assert cota["modelo_fijo"]["cambio_margen_sitio_1"] == 0.0
    assert abs(cota["todo_rehecho"]["cambio_margen_sitio_1"]) < 0.05


def test_el_bloque_del_readme_dice_lo_que_dicen_las_cifras(completo: Resultado, decision: Decision) -> None:
    texto = bloque_cobertura(completo, decision)
    for estado in ESTADOS:
        assert f"`{estado}`" in texto
    assert "**2.163 personas**" in texto
    assert "237 hexágonos sin dato" in texto
    assert "los 3 mejores sitios son los mismos y en el mismo orden, y el margen del sitio 1 no cambia" in texto
    assert "fuera del alcance de 3 km de Huff" in texto
    assert "ninguno está entre los 10 del ranking" in texto
    assert "**cambian" not in texto
