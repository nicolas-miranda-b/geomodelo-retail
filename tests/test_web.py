"""``export-web``: las claves de la página no cambian; las nuevas solo se agregan."""

from __future__ import annotations

from pathlib import Path

from geomodelo.pipeline import Resultado
from geomodelo.vias import Via
from geomodelo.web import (
    CLAVES_NUEVAS,
    comparar_con,
    diferencias,
    estructura,
    exportar,
    geomodelo_json,
    referencia_incluida,
)

CLAVES = {"centro", "resolucion", "hexagonos", "propias", "competencia", "mejores", "resumen"}
CLAVES_HEXAGONO = {"h", "pob", "ing", "dem", "comp", "venta", "canibal", "neta", "afecta"}
NUEVAS = {
    "comparacion", "sensibilidad", "linea_base", "validacion", "cobertura",
    "incertidumbre", "aperturas", "explicacion", "verdad", "replicas",
}  # fmt: skip
NUEVAS_HEXAGONO = {"alquiler", "margen", "margen_bajo", "margen_alto", "cob"}
CLAVES_SITIO = {
    "h", "lon", "lat", "zona", "puesto", "puesto_neta", "puesto_libres", "venta", "canibal", "neta",
    "alquiler", "alquiler_mes", "costo_fijo", "margen", "comp", "propia_km", "troncal_km", "pob_2km",
}  # fmt: skip


def test_export_web_tiene_las_claves_de_la_pagina(resultado_chico: Resultado) -> None:
    datos = geomodelo_json(resultado_chico)
    assert set(datos) == CLAVES | NUEVAS
    assert list(datos)[: len(CLAVES)] == [
        "centro",
        "resolucion",
        "hexagonos",
        "propias",
        "competencia",
        "mejores",
        "resumen",
    ]
    assert all(set(h) == CLAVES_HEXAGONO | NUEVAS_HEXAGONO for h in datos["hexagonos"])
    assert all(set(p) == {"h", "lon", "lat", "venta"} for p in datos["propias"])
    assert set(datos["resumen"]) == {"hexagonos", "poblacion", "demanda", "venta_red"}
    assert len(datos["hexagonos"]) == datos["resumen"]["hexagonos"]
    assert len(datos["mejores"]) == resultado_chico.params.n_mejores
    assert all(len(punto) == 2 for punto in datos["competencia"])


def test_solo_huff_no_agrega_claves(resultado_chico_huff: Resultado) -> None:
    """Sin el modelo de ventas no hay claves de la decisión; con el censo, cada hexágono lleva su estado.

    Con la población simulada no lleva ni eso: es el archivo de la demo publicada (``test_determinismo``).
    """
    datos = geomodelo_json(resultado_chico_huff)
    assert set(datos) == CLAVES
    assert all(set(h) == CLAVES_HEXAGONO | {"cob"} for h in datos["hexagonos"])
    assert comparar_con({"geomodelo.json": datos, "vias.json": []}, {**referencia_incluida(), "vias.json": []}) == []


def test_forma_de_las_claves_nuevas(resultado_chico: Resultado) -> None:
    """La forma que se documenta en el README para el desarrollador de la página."""
    datos = geomodelo_json(resultado_chico)
    res = resultado_chico
    comparacion = datos["comparacion"]
    assert set(comparacion) == {"unidades", "supuestos", "ranking", "sitios", "por_que", "dato_campo"}
    assert comparacion["ranking"] == [res.grilla.celdas[k] for k in res.mejores_margen]
    assert len(comparacion["sitios"]) == res.params.n_comparar
    assert all(set(s) == CLAVES_SITIO for s in comparacion["sitios"])
    assert [s["puesto"] for s in comparacion["sitios"]] == [1, 2, 3]
    sensibilidad = datos["sensibilidad"]
    assert set(sensibilidad) == {"rango_quiebre", "factores", "quiebres"}
    assert [f["id"] for f in sensibilidad["factores"]] == ["alquiler", "demanda", "exponente"]
    for factor in sensibilidad["factores"]:
        assert len(factor["valores"]) == res.params.sensibilidad.pasos
        for valor in factor["valores"]:
            assert set(valor) == {"mult", "valor", "ganador", "margen", "cambia", "sitios"}
            assert isinstance(valor["cambia"], bool)
    for quiebre in sensibilidad["quiebres"]:
        assert set(quiebre) == {"factor", "nombre", "contra", "rival", "mult", "umbral", "unidad", "en_rango"}
    base = datos["linea_base"]
    assert set(base) == {"regla", "criterio", "radio_km", "distancia_km", "regla_sitio", "modelo_sitio", "perdida",
                         "puesto", "libres", "regla_gasto"}  # fmt: skip
    assert set(base["regla_gasto"]) == {"regla", "radio_km", "sitio", "perdida", "puesto"}
    assert set(base["regla_gasto"]["sitio"]) == CLAVES_SITIO
    assert set(base["regla_sitio"]) == set(base["modelo_sitio"]) == CLAVES_SITIO
    margenes = {h["h"]: h["margen"] for h in datos["hexagonos"]}
    assert margenes[comparacion["ranking"][0]] == comparacion["sitios"][0]["margen"]
    validacion = datos["validacion"]
    assert set(validacion) == {"metodo", "tiendas", "modelos", "elegido"}
    assert [m["id"] for m in validacion["modelos"]] == ["huff", "ridge", "gbm"]
    assert all(set(m) == {"id", "nombre", "mape", "sesgo"} for m in validacion["modelos"])
    elegido = min(validacion["modelos"], key=lambda m: m["mape"])
    assert validacion["elegido"] == res.validacion.elegido == elegido["id"]


def test_claves_nuevas_no_tapan_las_que_faltan(resultado_chico: Resultado) -> None:
    """Las claves agregadas pueden sobrar, pero una clave de la referencia nunca puede faltar."""
    datos = geomodelo_json(resultado_chico)
    referencia = referencia_incluida()
    assert diferencias(datos, referencia["geomodelo.json"], nuevas=CLAVES_NUEVAS) == []
    assert "$: sobra la clave 'comparacion'" in diferencias(datos, referencia["geomodelo.json"])
    del datos["resumen"]["venta_red"]
    assert diferencias(datos, referencia["geomodelo.json"], nuevas=CLAVES_NUEVAS) == [
        "$.resumen: falta la clave 'venta_red'"
    ]


def test_export_web_calza_con_la_referencia(resultado_chico: Resultado, vias: list[Via], tmp_path: Path) -> None:
    contenido = exportar(resultado_chico, vias, tmp_path)
    assert (tmp_path / "geomodelo.json").exists()
    assert (tmp_path / "vias.json").exists()
    assert comparar_con(contenido, referencia_incluida()) == []


def test_diferencias_detecta_claves_y_tipos() -> None:
    referencia = {"a": 1, "b": [{"x": "t"}], "c": {"d": 1.5}}
    assert diferencias(referencia, referencia) == []
    assert diferencias({"a": 1, "b": [], "c": {"d": 2}}, referencia) == []  # lista vacía calza
    problemas = diferencias({"a": "1", "b": [{"y": "t"}], "c": {"d": 1, "e": 2}}, referencia)
    assert "$.a: se esperaba número y hay texto" in problemas
    assert "$.b[]: falta la clave 'x'" in problemas
    assert "$.b[]: sobra la clave 'y'" in problemas
    assert "$.c: sobra la clave 'e'" in problemas


def test_estructura_junta_las_formas_de_una_lista() -> None:
    assert estructura([[1, 2.5], []]) == [["número"]]
    assert estructura([]) == ["*"]
