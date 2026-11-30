"""Población e ingreso reales: el Censo 2024 del INE por hexágono H3, del censo-h3-bolivia.

`data/censo_h3r8.csv` sale de https://github.com/nicolas-miranda-b/censo-h3-bolivia (fichas resumen del
geoportal del INE agregadas por hexágono de resolución 8, sin romper el secreto estadístico). Trae,
por hexágono, la población y el índice de nivel socioeconómico (NSE) de cinco indicadores del censo.

* **Población** = la del censo. Un hexágono de la grilla sin manzanos tiene 0 habitantes; uno que el
  INE no publica a esa escala (``sin_dato``) entra con 0 aunque tiene gente. Cada hexágono lleva su
  estado de cobertura (``Censo.estado``) y ``cobertura.py`` acota cuánto puede pesar esa gente.
* **Índice de ingreso** (1 a 5) = 1 + 4 × la posición del hexágono en el NSE, como percentil de
  población dentro de la grilla. Es el mismo índice relativo que usaba la simulación (1 a 5), ahora
  ordenado por el censo. Donde no hay NSE se usa 3, el centro de la escala (son hexágonos sin gente:
  solo entra en el alquiler, a través del ingreso del barrio).
* **Gasto por persona y demanda**: las mismas fórmulas que la simulación (`simulacion.py`).

Para que **las tiendas no se muevan** respecto de la ciudad simulada, se consumen del generador
aleatorio las mismas dos extracciones por celda que hacía la simulación de población, y se
descartan: con la misma semilla, las tiendas propias y la competencia caen en las mismas celdas, y
la diferencia de resultados se debe solo a la población.
"""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

from geomodelo.grilla import Grilla
from geomodelo.simulacion import GASTO_BASE, GASTO_POR_INGRESO, RUIDO_INGRESO, RUIDO_POBLACION, Poblacion

INGRESO_SIN_DATO = 3.0
# Personas de los seis municipios del área metropolitana según el geoportal del Censo 2024
# (`data/totales_municipio.json` del censo-h3-bolivia). La tabla por hexágono ubica a casi todas; el
# resto vive en los hexágonos que el INE no publica (`sin_dato`).
POBLACION_OFICIAL = 2_062_326
# Estado de cobertura de un hexágono de la grilla. Los tres primeros son la `fuente` de la tabla.
SIN_DATO = "sin_dato"
SIN_MANZANOS = "sin_manzanos"  # no está en la tabla: ningún manzano tiene su centro en el hexágono
ESTADOS = ("hexagono", "grupo_r7", SIN_DATO, SIN_MANZANOS)
NOMBRE_ESTADO = {
    "hexagono": "Ficha propia del INE",
    "grupo_r7": "Estimado de un grupo de hexágonos no publicados",
    SIN_DATO: "El INE no lo publica a esta escala",
    SIN_MANZANOS: "Sin manzanos del censo",
}


@dataclass(frozen=True)
class Censo:
    """Población, NSE y fuente de cada hexágono del censo (identificador H3 de resolución 8)."""

    poblacion: dict[str, float]
    nse: dict[str, float]
    fuente: dict[str, str]
    sin_ubicar: int = 0  # personas del área que la tabla no ubica en ningún hexágono (están en los `sin_dato`)

    @property
    def total(self) -> float:
        return sum(self.poblacion.values())

    def estado(self, celda: str) -> str:
        """Cobertura del censo en un hexágono: uno de ``ESTADOS``."""
        return self.fuente.get(celda, SIN_MANZANOS)

    @property
    def celdas_sin_dato(self) -> int:
        """Hexágonos de toda la tabla que el INE no publica."""
        return sum(1 for fuente in self.fuente.values() if fuente == SIN_DATO)


def cargar_censo(ruta: Path, oficial: int | None = POBLACION_OFICIAL) -> Censo:
    """Lee la tabla por hexágono. ``oficial`` es el total del área; lo que la tabla no ubica es la diferencia."""
    poblacion, nse, fuente = {}, {}, {}
    with ruta.open(encoding="utf-8", newline="") as f:
        for fila in csv.DictReader(f):
            celda = fila["h3"]
            fuente[celda] = fila["fuente"]
            if fila["poblacion"]:
                poblacion[celda] = float(fila["poblacion"])
            if fila["nse_indice"]:
                nse[celda] = float(fila["nse_indice"])
    if not poblacion:
        raise ValueError(f"{ruta} no trae población")
    desconocidas = sorted(set(fuente.values()) - set(ESTADOS[:3]))
    if desconocidas:
        raise ValueError(f"{ruta} trae una fuente desconocida: {', '.join(desconocidas)}")
    sin_ubicar = 0 if oficial is None else max(0, round(oficial - sum(poblacion.values())))
    return Censo(poblacion=poblacion, nse=nse, fuente=fuente, sin_ubicar=sin_ubicar)


def percentil_ponderado(x: NDArray[np.float64], w: NDArray[np.float64]) -> NDArray[np.float64]:
    """Posición de cada valor (0 a 1) en la distribución de `x` ponderada por `w` (punto medio)."""
    orden = np.argsort(x, kind="stable")
    acum = np.cumsum(w[orden])
    medio = (acum - w[orden] / 2) / acum[-1]
    out = np.empty(len(x))
    out[orden] = medio
    return out


def poblacion_censo(grilla: Grilla, censo: Censo, rng: np.random.Generator) -> Poblacion:
    """Población e ingreso del censo en las celdas de la grilla (ver el docstring del módulo)."""
    rng.lognormal(0.0, [RUIDO_POBLACION, RUIDO_INGRESO], size=(len(grilla), 2))  # las de la simulación
    poblacion = np.array([round(censo.poblacion.get(c, 0.0)) for c in grilla.celdas], dtype=np.int64)
    nse = np.array([censo.nse.get(c, math.nan) for c in grilla.celdas], dtype=np.float64)
    con_nse = np.isfinite(nse) & (poblacion > 0)
    ingreso = np.full(len(grilla), INGRESO_SIN_DATO)
    if con_nse.any():
        ingreso[con_nse] = 1 + 4 * percentil_ponderado(nse[con_nse], poblacion[con_nse].astype(np.float64))
    gasto = GASTO_BASE + GASTO_POR_INGRESO * ingreso
    return Poblacion(poblacion=poblacion, ingreso=ingreso, gasto_pc=gasto, demanda=poblacion * gasto)
