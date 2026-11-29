"""Misma semilla, mismo resultado; otra semilla, otras tiendas; el censo no depende de la semilla."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

from geomodelo.cli import main
from geomodelo.config import Parametros, escenario_chico
from geomodelo.decision import decidir
from geomodelo.pipeline import Resultado, ejecutar
from geomodelo.salidas import decision_json, resumen
from geomodelo.vias import Via
from geomodelo.web import geomodelo_json

# SHA-256 del geomodelo.json de la primera demo (solo gravedad, ciudad completa, población simulada).
# La simulación se conserva: con --poblacion simulada sale ese archivo byte a byte.
HUELLA_PUBLICADA = "2f38d8633b9659da76762a2685a5d97fe57e06acdb8464bc8621112cae12d893"


def test_dos_corridas_con_la_misma_semilla_dan_lo_mismo(vias: list[Via], resultado_chico: Resultado) -> None:
    otra = ejecutar(escenario_chico(), vias)
    np.testing.assert_array_equal(otra.poblacion.poblacion, resultado_chico.poblacion.poblacion)
    np.testing.assert_array_equal(otra.tiendas.todas, resultado_chico.tiendas.todas)
    np.testing.assert_array_equal(otra.observadas.venta, resultado_chico.observadas.venta)
    for modelo, prediccion in resultado_chico.validacion.predicciones.items():
        np.testing.assert_array_equal(otra.validacion.predicciones[modelo], prediccion)
    np.testing.assert_array_equal(otra.evaluacion.neta, resultado_chico.evaluacion.neta)
    assert otra.mejores == resultado_chico.mejores
    assert json.dumps(geomodelo_json(otra)) == json.dumps(geomodelo_json(resultado_chico))
    assert json.dumps(resumen(otra)) == json.dumps(resumen(resultado_chico))
    np.testing.assert_array_equal(otra.costos.alquiler_m2, resultado_chico.costos.alquiler_m2)
    assert otra.mejores_margen == resultado_chico.mejores_margen
    assert json.dumps(decision_json(otra, decidir(otra))) == json.dumps(
        decision_json(resultado_chico, decidir(resultado_chico))
    )


def test_build_dos_veces_da_archivos_identicos(tmp_path: Path, ruta_vias: Path) -> None:
    for carpeta in ("a", "b"):
        assert main(["build", "--rapido", "--vias", str(ruta_vias), "--salidas", str(tmp_path / carpeta)]) == 0
    archivos = sorted(p.name for p in (tmp_path / "a").iterdir())
    assert "decision.json" in archivos
    for nombre in archivos:
        assert (tmp_path / "a" / nombre).read_bytes() == (tmp_path / "b" / nombre).read_bytes(), nombre


def test_solo_huff_simulada_es_la_primera_demo(vias: list[Via]) -> None:
    """Con la población simulada y sin el modelo de ventas sale, byte a byte, el geomodelo.json de la primera demo."""
    res = ejecutar(Parametros(poblacion="simulada"), vias, corregir=False)
    texto = json.dumps(geomodelo_json(res), ensure_ascii=False, separators=(",", ":"))
    assert hashlib.sha256(texto.encode("utf-8")).hexdigest() == HUELLA_PUBLICADA


def test_otra_semilla_cambia_la_simulacion(vias: list[Via], resultado_chico: Resultado) -> None:
    otra = ejecutar(escenario_chico(semilla=1), vias)
    assert otra.grilla.celdas == resultado_chico.grilla.celdas  # las vías son las mismas
    # la población del censo no depende de la semilla; las tiendas, sí
    np.testing.assert_array_equal(otra.poblacion.poblacion, resultado_chico.poblacion.poblacion)
    assert not np.array_equal(otra.tiendas.todas, resultado_chico.tiendas.todas)
    simulada = ejecutar(escenario_chico(semilla=1, poblacion="simulada"), vias)
    otra_simulada = ejecutar(escenario_chico(semilla=2, poblacion="simulada"), vias)
    assert not np.array_equal(simulada.poblacion.poblacion, otra_simulada.poblacion.poblacion)


def test_censo_y_simulada_ubican_las_mismas_tiendas(vias: list[Via], resultado_chico: Resultado) -> None:
    """La población del censo consume las mismas extracciones: las tiendas no se mueven."""
    simulada = ejecutar(escenario_chico(poblacion="simulada"), vias)
    np.testing.assert_array_equal(simulada.tiendas.todas, resultado_chico.tiendas.todas)
    assert resultado_chico.censo is not None
    assert simulada.censo is None
