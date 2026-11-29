"""Grilla H3 de la ciudad con los atributos de cada hexágono.

Resolución 8: hexágonos de unos 0,72 km² (unas siete cuadras de lado a lado). Cada celda
lleva su centro, su distancia al centro de la ciudad, el índice vial y los km de vía por
clase. La matriz de distancias entre celdas se calcula una vez y la usan Huff, la
ubicación de tiendas y la evaluación de sitios.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property

import h3
import numpy as np
from numpy.typing import NDArray

from geomodelo.config import Parametros
from geomodelo.geo import distancia_km, matriz_distancias
from geomodelo.vias import CLASES, Via, largo_por_clase, mascara_urbana, peso_vial


@dataclass(frozen=True)
class Grilla:
    """Hexágonos de la máscara urbana, en orden de identificador H3."""

    celdas: tuple[str, ...]
    lat: NDArray[np.float64]
    lon: NDArray[np.float64]
    dist_centro_km: NDArray[np.float64]
    peso_vial: NDArray[np.float64]
    vias_km: dict[str, NDArray[np.float64]]
    area_km2: float

    def __len__(self) -> int:
        return len(self.celdas)

    @cached_property
    def distancias(self) -> NDArray[np.float64]:
        """Distancias en km entre todos los centros (n x n)."""
        return matriz_distancias(self.lat, self.lon, self.lat, self.lon)


def construir_grilla(vias: list[Via], params: Parametros) -> Grilla:
    """Máscara urbana a partir de las vías y atributos de cada hexágono."""
    peso = peso_vial(vias, params.resolucion)
    celdas = tuple(mascara_urbana(peso, params.resolucion, params.centro, params.radio_km))
    centros = np.array([h3.cell_to_latlng(c) for c in celdas], dtype=np.float64)
    lat, lon = centros[:, 0], centros[:, 1]
    largo = largo_por_clase(vias, params.resolucion)
    vacio = dict.fromkeys(CLASES, 0.0)
    return Grilla(
        celdas=celdas,
        lat=lat,
        lon=lon,
        dist_centro_km=distancia_km(params.centro[0], params.centro[1], lat, lon),
        peso_vial=np.array([peso.get(c, 0.0) for c in celdas], dtype=np.float64),
        vias_km={clase: np.array([largo.get(c, vacio)[clase] for c in celdas]) for clase in CLASES},
        # Una sola área para todas las celdas (la de la primera, como en la demo): dentro de
        # la ciudad el área de una celda de resolución 8 varía menos de 0,5 %.
        area_km2=float(h3.cell_area(celdas[0], unit="km^2")),
    )


def contorno(celda: str) -> list[list[float]]:
    """Polígono del hexágono en GeoJSON: [[lon, lat], ...] cerrado."""
    anillo = [[round(float(lon), 6), round(float(lat), 6)] for lat, lon in h3.cell_to_boundary(celda)]
    return [*anillo, anillo[0]]
