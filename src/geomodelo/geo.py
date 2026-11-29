"""Distancias y ubicaciones en palabras.

Todas las distancias son de gran círculo (haversine) entre centros de hexágono, en km.
"""

from __future__ import annotations

import math

import numpy as np
from numpy.typing import ArrayLike, NDArray

RADIO_TIERRA_KM = 6371.0088
RUMBOS = ("norte", "noreste", "este", "sureste", "sur", "suroeste", "oeste", "noroeste")


def km(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Distancia en km entre dos puntos (lat, lon)."""
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return RADIO_TIERRA_KM * 2 * math.asin(math.sqrt(h))


def distancia_km(lat1: ArrayLike, lon1: ArrayLike, lat2: ArrayLike, lon2: ArrayLike) -> NDArray[np.float64]:
    """Haversine vectorizada: acepta escalares o arreglos que se puedan combinar (broadcasting)."""
    p1, l1, p2, l2 = (np.radians(np.asarray(v, dtype=np.float64)) for v in (lat1, lon1, lat2, lon2))
    h = np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin((l2 - l1) / 2) ** 2
    return np.asarray(RADIO_TIERRA_KM * 2 * np.arcsin(np.sqrt(h)), dtype=np.float64)


def matriz_distancias(
    lat_a: NDArray[np.float64], lon_a: NDArray[np.float64], lat_b: NDArray[np.float64], lon_b: NDArray[np.float64]
) -> NDArray[np.float64]:
    """Matriz (len a, len b) de distancias en km."""
    return distancia_km(lat_a[:, None], lon_a[:, None], lat_b[None, :], lon_b[None, :])


def zona(lat: float, lon: float, centro: tuple[float, float]) -> str:
    """Dónde queda un punto, en palabras: «Noreste, a 4,2 km del centro» (igual que la página)."""
    norte = (lat - centro[0]) * 110.57
    este = (lon - centro[1]) * 111.32 * math.cos(math.radians(centro[0]))
    distancia = math.hypot(norte, este)
    if distancia < 1:
        return "En el centro"
    rumbo = RUMBOS[round((math.degrees(math.atan2(este, norte)) + 360) / 45) % 8]
    return f"{rumbo.capitalize()}, a {distancia:.1f} km del centro".replace(".", ",")
