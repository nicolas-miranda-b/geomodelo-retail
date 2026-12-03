"""Fixtures compartidas. La ciudad chica (4 km de radio) y la entera se calculan una vez por sesión."""

from __future__ import annotations

from pathlib import Path

import pytest

from geomodelo.config import Parametros, escenario_chico
from geomodelo.decision import Decision, decidir
from geomodelo.pipeline import Resultado, ejecutar
from geomodelo.vias import Via, cargar_vias

RAIZ = Path(__file__).resolve().parents[1]
RUTA_VIAS = RAIZ / "data" / "scz_vias.json"


@pytest.fixture(scope="session")
def ruta_vias() -> Path:
    return RUTA_VIAS


@pytest.fixture(scope="session")
def vias() -> list[Via]:
    return cargar_vias(RUTA_VIAS)


@pytest.fixture(scope="session")
def params_chico() -> Parametros:
    return escenario_chico()


@pytest.fixture(scope="session")
def resultado_chico(vias: list[Via], params_chico: Parametros) -> Resultado:
    return ejecutar(params_chico, vias)


@pytest.fixture(scope="session")
def resultado_chico_huff(vias: list[Via], params_chico: Parametros) -> Resultado:
    """La ciudad chica solo con gravedad, como la demo publicada."""
    return ejecutar(params_chico, vias, corregir=False)


@pytest.fixture(scope="session")
def decision_chica(resultado_chico: Resultado) -> Decision:
    return decidir(resultado_chico)


@pytest.fixture(scope="session")
def completo(vias: list[Via]) -> Resultado:
    """La ciudad entera, la del README: la única con hexágonos sin dato del censo."""
    return ejecutar(Parametros(), vias)


@pytest.fixture(scope="session")
def decision(completo: Resultado) -> Decision:
    """La decisión de la ciudad entera, con sus réplicas (lo que más tarda: una vez por sesión)."""
    return decidir(completo)
