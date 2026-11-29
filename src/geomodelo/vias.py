"""Red vial de OpenStreetMap: carga, atributos por hexágono y máscara urbana.

Dato real: avenidas y calles principales de Santa Cruz de la Sierra, © colaboradores de
OpenStreetMap, licencia ODbL (ver ``data/LEEME.md``).
"""

from __future__ import annotations

import json
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import TypedDict

import h3
import numpy as np

from geomodelo.geo import distancia_km, km

CLASES = ("trunk", "primary", "secondary", "tertiary")
NOMBRE_CLASE = {"trunk": "troncal", "primary": "primaria", "secondary": "secundaria", "tertiary": "terciaria"}
# Peso de cada vértice en el índice vial: una troncal "pesa" el triple que una terciaria.
PESO_CLASE = {"trunk": 3.0, "primary": 2.5, "secondary": 1.5, "tertiary": 1.0}


class ResumenVias(TypedDict):
    vias: int
    vertices: int
    km_por_clase: dict[str, float]
    caja: dict[str, float]


@dataclass(frozen=True)
class Via:
    """Una vía de OSM: clase (``highway`` sin ``_link``), nombre y puntos (lon, lat)."""

    clase: str
    nombre: str
    puntos: tuple[tuple[float, float], ...]


def cargar_vias(ruta: Path) -> list[Via]:
    """Lee ``scz_vias.json`` y valida lo mínimo: clase conocida y al menos dos puntos."""
    crudo = json.loads(ruta.read_text(encoding="utf-8"))
    if not isinstance(crudo, list):
        raise ValueError(f"{ruta}: se esperaba una lista de vías")
    vias = []
    for item in crudo:
        clase = str(item["clase"])
        if clase not in PESO_CLASE:
            raise ValueError(f"{ruta}: clase de vía desconocida {clase!r}")
        puntos = tuple((float(lon), float(lat)) for lon, lat in item["puntos"])
        if len(puntos) < 2:
            raise ValueError(f"{ruta}: una vía necesita al menos dos puntos")
        vias.append(Via(clase=clase, nombre=str(item.get("nombre", "")), puntos=puntos))
    return vias


def peso_vial(vias: list[Via], resolucion: int) -> dict[str, float]:
    """Índice vial por celda: vértices de vía que caen en ella, ponderados por clase.

    Es el índice que usa la simulación de población y la ubicación de tiendas (el mismo de
    la demo). Depende de cuán detallado está el trazado en OSM, por eso los atributos del
    modelo de ventas usan el largo de vía en km (:func:`largo_por_clase`).
    """
    peso: dict[str, float] = defaultdict(float)
    for via in vias:
        for lon, lat in via.puntos:
            peso[h3.latlng_to_cell(lat, lon, resolucion)] += PESO_CLASE[via.clase]
    return dict(peso)


def largo_por_clase(vias: list[Via], resolucion: int) -> dict[str, dict[str, float]]:
    """Km de vía por celda y por clase. Cada tramo se asigna a la celda de su punto medio."""
    largo: dict[str, dict[str, float]] = defaultdict(lambda: dict.fromkeys(CLASES, 0.0))
    for via in vias:
        puntos = np.asarray(via.puntos, dtype=np.float64)
        lon, lat = puntos[:, 0], puntos[:, 1]
        tramos = distancia_km(lat[:-1], lon[:-1], lat[1:], lon[1:])
        medio_lat, medio_lon = (lat[:-1] + lat[1:]) / 2, (lon[:-1] + lon[1:]) / 2
        for m_lat, m_lon, tramo in zip(medio_lat, medio_lon, tramos, strict=True):
            largo[h3.latlng_to_cell(float(m_lat), float(m_lon), resolucion)][via.clase] += float(tramo)
    return dict(largo)


def mascara_urbana(peso: dict[str, float], resolucion: int, centro: tuple[float, float], radio_km: float) -> list[str]:
    """Celdas que toca alguna vía y sus vecinas, a no más de ``radio_km`` del centro, ordenadas."""
    celdas: set[str] = set(peso)
    for celda in peso:
        celdas.update(h3.grid_disk(celda, 1))
    if any(h3.get_resolution(c) != resolucion for c in celdas):
        raise ValueError("el índice vial y la máscara tienen resoluciones distintas")
    dentro = {c for c in celdas if km(centro, h3.cell_to_latlng(c)) <= radio_km}
    if not dentro:
        raise ValueError("la máscara urbana quedó vacía: revisa el centro, el radio y los datos de vías")
    return sorted(dentro)


def resumen_vias(vias: list[Via]) -> ResumenVias:
    """Cuántas vías hay, cuántos km por clase y la caja que cubren (para el reporte y ``data/LEEME.md``)."""
    km_clase = dict.fromkeys(CLASES, 0.0)
    lons = [lon for via in vias for lon, _ in via.puntos]
    lats = [lat for via in vias for _, lat in via.puntos]
    for via in vias:
        puntos = np.asarray(via.puntos, dtype=np.float64)
        km_clase[via.clase] += float(distancia_km(puntos[:-1, 1], puntos[:-1, 0], puntos[1:, 1], puntos[1:, 0]).sum())
    return {
        "vias": len(vias),
        "vertices": len(lons),
        "km_por_clase": {NOMBRE_CLASE[c]: round(v, 1) for c, v in km_clase.items()},
        "caja": {"oeste": min(lons), "sur": min(lats), "este": max(lons), "norte": max(lats)},
    }


def vias_para_dibujar(vias: list[Via]) -> list[dict[str, object]]:
    """Avenidas para la página (``vias.json``): sin terciarias y con un punto de cada dos."""
    dibujo: list[dict[str, object]] = []
    for via in vias:
        if via.clase == "tertiary":
            continue
        puntos = [[lon, lat] for lon, lat in via.puntos]
        delgada = puntos[::2] if len(puntos) > 4 else puntos
        if delgada[-1] != puntos[-1]:
            delgada.append(puntos[-1])
        dibujo.append({"c": via.clase[0], "p": delgada})
    return dibujo
