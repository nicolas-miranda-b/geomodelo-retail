"""Cobertura del censo en la grilla: qué hexágonos traen dato y cuánto puede pesar lo que falta.

Cada hexágono de la grilla queda en uno de cuatro estados (``censo.ESTADOS``):

* ``hexagono``: el INE publica su ficha; la población es la del censo.
* ``grupo_r7``: el INE no publica su ficha, pero sí la del grupo de hexágonos no publicados de su
  mismo hexágono padre; su parte es una estimación (reparto por área de manzanos).
* ``sin_dato``: el INE no lo publica ni agrupado. **Tiene gente, no se sabe cuánta**, y entra al
  modelo con 0 habitantes.
* ``sin_manzanos``: no está en la tabla porque ningún manzano tiene su centro ahí. El censo no le
  asigna a nadie; 0 es el dato.

**Lo reservado no se reconstruye.** El único número que se usa de los hexágonos sin dato es uno
agregado y público: la gente de los seis municipios que la tabla no ubica en ningún hexágono
(``Censo.sin_ubicar``; total del geoportal menos la suma de la tabla). Toda vive en hexágonos sin dato,
así que ninguno puede tener más que eso.

**Cota.** Se le pone ese total entero a *cada* hexágono sin dato de la grilla (con el índice de
ingreso del centro de la escala, ``INGRESO_SIN_DATO``). Es más gente de la que existe, a propósito:
si ni así cambia la decisión, no puede cambiarla el dato reservado. Se mide de dos maneras:

1. **Con el modelo de ventas fijo**, como en la sensibilidad (``sensibilidad.neta_recalculada``): se
   rehacen el reparto de Huff de la red y la apertura en cada candidato con esa demanda; la
   corrección del modelo de ventas y el factor observado de las tiendas propias quedan los del caso
   base. Aísla el efecto de la demanda: un sitio que no tiene un hexágono sin dato dentro del alcance
   de Huff no se mueve.
2. **Rehaciendo todo** (``pipeline.reejecutar``): misma grilla, misma semilla y mismas tiendas, pero
   las ventas simuladas y el modelo de ventas se vuelven a calcular con esa población. Suma lo que se
   mueve el modelo al reentrenarlo con pocas tiendas.

Es determinista: la segunda medida usa el mismo generador y la misma semilla que la corrida.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
from numpy.typing import NDArray

from geomodelo.censo import ESTADOS, INGRESO_SIN_DATO, SIN_DATO, Censo
from geomodelo.expansion import mejores_sitios
from geomodelo.pipeline import Resultado, reejecutar
from geomodelo.sensibilidad import neta_recalculada
from geomodelo.simulacion import GASTO_BASE, GASTO_POR_INGRESO

RADIO_CERCA_KM = 1.0  # un hexágono «tiene cerca» uno sin dato si su centro está a esta distancia o menos


@dataclass(frozen=True)
class Cota:
    """El modelo con el total sin ubicar puesto en cada hexágono sin dato de la grilla."""

    por_celda: int  # personas que se le ponen a cada hexágono sin dato
    poblacion: int  # personas que suma la cota en toda la grilla
    demanda: float  # Bs al mes que suma
    margen: NDArray[np.float64]  # margen de cada hexágono con la cota y el modelo de ventas fijo
    mejores: tuple[int, ...]  # ranking por margen con la cota y el modelo de ventas fijo
    margen_rehecho: NDArray[np.float64]  # lo mismo rehaciendo ventas simuladas y modelo de ventas
    mejores_rehecho: tuple[int, ...]


@dataclass(frozen=True)
class Cobertura:
    """Estado de cada hexágono de la grilla en el censo y la cota de lo que falta."""

    estados: tuple[str, ...]  # uno de ``ESTADOS`` por celda, en el orden de la grilla
    poblacion: dict[str, int]  # habitantes que entran al modelo, por estado
    sin_ubicar: int  # personas del área que el censo no ubica en ningún hexágono
    celdas_sin_dato_area: int  # hexágonos sin dato en toda la tabla del censo
    libres: tuple[int, ...]  # hexágonos sin tienda, por margen del caso base (de mayor a menor)
    libres_cerca: int  # libres con un hexágono sin dato a ``RADIO_CERCA_KM`` o menos, sin contar los sin dato
    distancia_mejores_km: float | None  # del sitio del ranking más cercano a un hexágono sin dato
    cota: Cota | None  # None si la grilla no tiene hexágonos sin dato o el censo los ubica a todos

    @property
    def conteo(self) -> dict[str, int]:
        return {estado: self.estados.count(estado) for estado in ESTADOS}

    @property
    def sin_dato(self) -> list[int]:
        """Índices de los hexágonos de la grilla que el INE no publica."""
        return [k for k, estado in enumerate(self.estados) if estado == SIN_DATO]

    def puesto_libres(self, celda: int, margen: NDArray[np.float64] | None = None) -> int:
        """Puesto de un hexágono entre los libres por margen (1 = mejor); con ``margen``, en ese escenario."""
        if margen is None:
            return self.libres.index(celda) + 1
        orden = sorted(self.libres, key=lambda k: (-round(float(margen[k])), k))
        return orden.index(celda) + 1

    def mejor_sin_dato(self, margen: NDArray[np.float64] | None = None) -> int | None:
        """El mejor puesto entre los libres de un hexágono sin dato (None si no hay ninguno libre)."""
        puestos = [self.puesto_libres(k, margen) for k in self.sin_dato if k in self.libres]
        return min(puestos) if puestos else None


def evaluar(res: Resultado) -> Cobertura | None:
    """Cobertura del censo en la grilla y su cota; None si la población es la simulada."""
    censo = res.censo
    if censo is None:
        return None
    g = res.grilla
    estados = tuple(censo.estado(celda) for celda in g.celdas)
    sin_dato = [k for k, estado in enumerate(estados) if estado == SIN_DATO]
    poblacion = {
        estado: int(sum(int(res.poblacion.poblacion[k]) for k, e in enumerate(estados) if e == estado))
        for estado in ESTADOS
    }
    margen = res.margen
    libres = tuple(
        sorted((k for k in range(len(g)) if k not in res.ocupadas), key=lambda k: (-round(float(margen[k])), k))
    )
    cerca, distancia = 0, None
    if sin_dato:
        a_sin_dato = g.distancias[:, sin_dato].min(axis=1)
        cerca = sum(1 for k in libres if estados[k] != SIN_DATO and a_sin_dato[k] <= RADIO_CERCA_KM)
        distancia = float(a_sin_dato[res.mejores_margen].min())
    return Cobertura(
        estados=estados,
        poblacion=poblacion,
        sin_ubicar=censo.sin_ubicar,
        celdas_sin_dato_area=censo.celdas_sin_dato,
        libres=libres,
        libres_cerca=cerca,
        distancia_mejores_km=distancia,
        cota=_cota(res, censo, sin_dato) if sin_dato and censo.sin_ubicar > 0 else None,
    )


def _cota(res: Resultado, censo: Censo, sin_dato: list[int]) -> Cota:
    por_celda = censo.sin_ubicar
    gasto = GASTO_BASE + GASTO_POR_INGRESO * INGRESO_SIN_DATO
    demanda = res.poblacion.demanda.astype(np.float64).copy()
    demanda[sin_dato] += por_celda * gasto
    margen = res.costos.margen(neta_recalculada(res, demanda=demanda))
    mejores = mejores_sitios(res.grilla, margen, res.ocupadas, res.params.separacion_ranking_km, res.params.n_mejores)
    tabla = {**censo.poblacion, **{res.grilla.celdas[k]: float(por_celda) for k in sin_dato}}
    rehecho = reejecutar(res, replace(censo, poblacion=tabla))
    return Cota(
        por_celda=por_celda,
        poblacion=por_celda * len(sin_dato),
        demanda=float(demanda.sum() - res.poblacion.demanda.sum()),
        margen=margen,
        mejores=tuple(mejores),
        margen_rehecho=rehecho.margen,
        mejores_rehecho=tuple(rehecho.mejores_margen),
    )
