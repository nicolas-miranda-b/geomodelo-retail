"""Sensibilidad de la decisión: qué pasa con el ganador si se mueve un supuesto.

Tres supuestos, uno a la vez (rangos en ``SupuestosSensibilidad``, ``config.py``):

* **alquiler**: el de todos los hexágonos x (1 +- 30 %). Solo cambia el costo.
* **demanda**: el gasto en la categoría de toda la ciudad x (1 +- 20 %). Se recalcula Huff
  con la demanda escalada y la corrección del modelo de ventas queda fija. No es una
  aproximación: si todo el gasto escala igual, escalan igual la venta observada y la de
  Huff de las tiendas propias, y su cociente (lo que aprende el modelo) no se mueve.
* **exponente** de distancia de Huff x (1 +- 25 %), de 1,5 a 2,5: cuánto pesa el tiempo de
  viaje. Se recalculan el reparto de la red y la apertura en cada candidato; la corrección
  del modelo de ventas de cada candidato y el factor observado de cada tienda propia quedan
  los del caso base (no se reentrena ni se recalibra la escala de Huff).

En cada valor se rehace el ranking por margen y se informa el ganador (el mejor hexágono
libre), su margen y si cambió.

**Quiebres.** El margen de cada sitio es lineal en el multiplicador del alquiler y en el de
la demanda (``margen = alfa + beta x t``), así que el multiplicador en que un rival alcanza
al líder se resuelve con una cuenta: ``t = (alfa_rival - alfa_lider) / (beta_lider - beta_rival)``.
Lo mismo para dos datos de un solo sitio: el alquiler del sitio 1 y su venta nueva (lo que
se puede ir a medir antes de firmar). Un quiebre fuera de ``rango_quiebre`` se informa
como "sin quiebre en un rango razonable".
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from geomodelo.expansion import evaluar_sitios, mejores_sitios
from geomodelo.huff import evaluar_aperturas, repartir
from geomodelo.pipeline import Resultado

FACTORES = ("alquiler", "demanda", "exponente")
NOMBRE_FACTOR = {
    "alquiler": "Alquiler de todos los locales",
    "demanda": "Gasto en la categoría (toda la ciudad)",
    "exponente": "Exponente de distancia de Huff",
    "alquiler_sitio": "Alquiler del sitio 1",
    "venta_sitio": "Venta nueva del sitio 1",
}
# Quiebres de toda la ciudad (los dos supuestos lineales) y de un solo sitio (datos de campo).
QUIEBRES_CIUDAD = ("alquiler", "demanda")
QUIEBRES_SITIO = ("alquiler_sitio", "venta_sitio")


@dataclass(frozen=True)
class Escenario:
    """Un valor de un supuesto y lo que pasa con el ranking por margen."""

    factor: str
    multiplicador: float
    valor: float  # el valor del supuesto: el multiplicador, o el exponente de Huff
    ganador: int  # celda del mejor hexágono libre por margen
    margen_ganador: float
    margen_sitios: tuple[float, ...]  # margen de cada sitio comparado del caso base, en su orden
    cambia: bool  # el ganador no es el del caso base


@dataclass(frozen=True)
class Quiebre:
    """Multiplicador de un supuesto en que un rival alcanza al sitio 1."""

    factor: str  # "alquiler" o "demanda" (toda la ciudad), "alquiler_sitio" o "venta_sitio"
    rival: int | None  # celda del rival; None si nadie lo alcanza
    puesto_rival: int | None  # 2 o 3 si el rival es un sitio comparado
    multiplicador: float | None  # None: las rectas no se cruzan con un multiplicador positivo
    umbral: float | None  # el dato en el quiebre: Bs/m² del sitio 1, o Bs al mes de su venta nueva
    en_rango: bool
    contra_cualquiera: bool = False  # el rival es el primer hexágono libre que alcanza al sitio 1

    @property
    def sentido(self) -> str | None:
        """«sube» si el rival gana por encima del multiplicador, «baja» si gana por debajo."""
        if self.multiplicador is None:
            return None
        return "sube" if self.multiplicador > 1 else "baja"

    @property
    def distancia(self) -> float:
        """Cambio relativo que hace falta (|t - 1|); infinito si no hay quiebre."""
        return abs(self.multiplicador - 1) if self.multiplicador is not None else float("inf")


@dataclass(frozen=True)
class Sensibilidad:
    sitios: tuple[int, ...]  # los sitios comparados (el 1 es el ganador del caso base)
    escenarios: tuple[Escenario, ...]
    quiebres: tuple[Quiebre, ...]

    def de(self, factor: str) -> list[Escenario]:
        return [e for e in self.escenarios if e.factor == factor]

    def mas_cercano(self) -> Quiebre | None:
        """El quiebre contra el sitio 2 o 3 que pide el menor cambio relativo, si hay alguno en rango."""
        candidatos = [q for q in self.quiebres if not q.contra_cualquiera and q.en_rango]
        return min(candidatos, key=lambda q: (q.distancia, q.puesto_rival or 0)) if candidatos else None


def multiplicadores(rango: float, pasos: int) -> NDArray[np.float64]:
    """De ``1 - rango`` a ``1 + rango`` en ``pasos`` valores; el del medio es exactamente 1."""
    valores = np.round(np.linspace(1.0 - rango, 1.0 + rango, pasos), 10)
    valores[pasos // 2] = 1.0
    return valores


def neta_recalculada(
    res: Resultado,
    mult_demanda: float = 1.0,
    exponente: float | None = None,
    demanda: NDArray[np.float64] | None = None,
) -> NDArray[np.float64]:
    """Venta neta de abrir en cada hexágono con otra demanda o con otro exponente de Huff.

    Rehace el reparto de la red y la apertura de cada candidato; la corrección del modelo de
    ventas y el factor observado de las tiendas propias quedan los del caso base. ``demanda``
    reemplaza la demanda por hexágono del caso base (la usa la cota de cobertura del censo).
    """
    p, g, t, e = res.params, res.grilla, res.tiendas, res.evaluacion
    beta = p.exponente_distancia if exponente is None else exponente
    reparto = repartir(
        (res.poblacion.demanda if demanda is None else demanda) * mult_demanda,
        g.distancias[:, t.todas],
        t.atraccion,
        p.alcance_km,
        p.desfase_km,
        p.fuga,
        beta,
    )
    propias = np.arange(len(t.propias), dtype=np.int64)
    apertura = evaluar_aperturas(reparto, g.distancias, propias, p.alcance_km, p.desfase_km, exponente=beta)
    otra = evaluar_sitios(apertura, e.correccion, res.factor_propias, e.competidores, p.umbral_afectada_bs, 0)
    return otra.neta


def margen_escenario(res: Resultado, factor: str, multiplicador: float) -> NDArray[np.float64]:
    """Margen de contribución de cada hexágono con un supuesto multiplicado (recálculo completo)."""
    if factor == "alquiler":
        return res.costos.margen(res.evaluacion.neta, mult_alquiler=multiplicador)
    if factor == "demanda":
        return res.costos.margen(neta_recalculada(res, mult_demanda=multiplicador))
    if factor == "exponente":
        return res.costos.margen(neta_recalculada(res, exponente=res.params.exponente_distancia * multiplicador))
    raise ValueError(f"supuesto desconocido {factor!r}; opciones: {', '.join(FACTORES)}")


def ganador(res: Resultado, margen: NDArray[np.float64]) -> int:
    """El mejor hexágono libre por margen (el primero del ranking)."""
    return mejores_sitios(res.grilla, margen, res.ocupadas, res.params.separacion_ranking_km, 1)[0]


def quiebre_lineal(alfa_lider: float, beta_lider: float, alfa_rival: float, beta_rival: float) -> float | None:
    """Multiplicador ``t > 0`` en que ``alfa_rival + beta_rival t`` alcanza a ``alfa_lider + beta_lider t``."""
    if beta_lider == beta_rival:
        return None
    t = (alfa_rival - alfa_lider) / (beta_lider - beta_rival)
    return float(t) if t > 0 else None


def rectas(res: Resultado, factor: str) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    """Ordenada y pendiente del margen de cada hexágono en el multiplicador de toda la ciudad."""
    c, neta = res.costos, res.evaluacion.neta
    if factor == "alquiler":  # margen = (neta x mb - costo fijo) - alquiler x t
        return neta * c.margen_bruto - c.costo_fijo, -c.alquiler_mes
    if factor == "demanda":  # margen = (- alquiler - costo fijo) + neta x mb x t
        return -c.alquiler_mes - c.costo_fijo, neta * c.margen_bruto
    raise ValueError(f"el margen no es lineal en {factor!r}")


def _en_rango(t: float | None, rango: tuple[float, float]) -> bool:
    return t is not None and rango[0] <= t <= rango[1]


def quiebres_ciudad(res: Resultado, factor: str, sitios: tuple[int, ...]) -> list[Quiebre]:
    """Quiebres de un multiplicador de toda la ciudad: contra cada sitio comparado y contra cualquier libre."""
    rango = res.params.sensibilidad.rango_quiebre
    alfa, beta = rectas(res, factor)
    lider = sitios[0]
    salida = []
    for puesto, rival in enumerate(sitios[1:], start=2):
        t = quiebre_lineal(float(alfa[lider]), float(beta[lider]), float(alfa[rival]), float(beta[rival]))
        umbral = t * float(res.costos.alquiler_m2[lider]) if t is not None and factor == "alquiler" else t
        salida.append(Quiebre(factor, rival, puesto, t, umbral, _en_rango(t, rango)))
    # Contra cualquier hexágono libre: el primer cruce de cada lado del caso base.
    ocupadas = res.ocupadas
    libres = np.array([k not in ocupadas and k != lider for k in range(len(res.grilla))])
    cruces = np.full(len(res.grilla), np.nan)
    distinta = libres & (beta != beta[lider])
    cruces[distinta] = (alfa[distinta] - alfa[lider]) / (beta[lider] - beta[distinta])
    cercano: tuple[float, int] | None = None
    for k in np.flatnonzero(np.isfinite(cruces) & (cruces > 0)):
        t_k = float(cruces[k])
        if cercano is None or abs(t_k - 1) < abs(cercano[0] - 1):
            cercano = (t_k, int(k))
    if cercano is None:
        salida.append(Quiebre(factor, None, None, None, None, False, contra_cualquiera=True))
    else:
        t, rival = cercano
        umbral = t * float(res.costos.alquiler_m2[lider]) if factor == "alquiler" else t
        puesto_rival = sitios.index(rival) + 1 if rival in sitios else None
        salida.append(Quiebre(factor, rival, puesto_rival, t, umbral, _en_rango(t, rango), contra_cualquiera=True))
    return salida


def quiebres_sitio(res: Resultado, sitios: tuple[int, ...]) -> list[Quiebre]:
    """Datos de un solo sitio: cuánto tendría que subir el alquiler del sitio 1, o bajar su venta nueva."""
    rango = res.params.sensibilidad.rango_quiebre
    c, e, margen = res.costos, res.evaluacion, res.margen
    lider = sitios[0]
    pendientes = {
        "alquiler_sitio": -float(c.alquiler_mes[lider]),  # t multiplica el alquiler del sitio 1
        "venta_sitio": float(e.venta[lider]) * c.margen_bruto,  # t multiplica su venta nueva
    }
    base = {"alquiler_sitio": float(c.alquiler_m2[lider]), "venta_sitio": float(e.venta[lider])}
    salida = []
    for factor in QUIEBRES_SITIO:
        beta = pendientes[factor]
        for puesto, rival in enumerate(sitios[1:], start=2):
            t = quiebre_lineal(float(margen[lider]) - beta, beta, float(margen[rival]), 0.0)
            umbral = t * base[factor] if t is not None else None
            salida.append(Quiebre(factor, rival, puesto, t, umbral, _en_rango(t, rango)))
    return salida


def analizar(res: Resultado, sitios: list[int]) -> Sensibilidad:
    """Escenarios de cada supuesto y quiebres del sitio 1 contra los otros comparados."""
    if len(sitios) < 2:
        raise ValueError("la sensibilidad compara el sitio 1 con al menos otro sitio")
    s = res.params.sensibilidad
    rangos = {"alquiler": s.alquiler, "demanda": s.demanda, "exponente": s.exponente}
    base = sitios[0]
    escenarios = []
    for factor in FACTORES:
        for t in multiplicadores(rangos[factor], s.pasos):
            margen = margen_escenario(res, factor, float(t))
            k = ganador(res, margen)
            valor = float(t) * res.params.exponente_distancia if factor == "exponente" else float(t)
            escenarios.append(
                Escenario(
                    factor=factor,
                    multiplicador=float(t),
                    valor=valor,
                    ganador=k,
                    margen_ganador=float(margen[k]),
                    margen_sitios=tuple(float(margen[i]) for i in sitios),
                    cambia=k != base,
                )
            )
    quiebres = [q for factor in QUIEBRES_CIUDAD for q in quiebres_ciudad(res, factor, tuple(sitios))]
    quiebres += quiebres_sitio(res, tuple(sitios))
    return Sensibilidad(sitios=tuple(sitios), escenarios=tuple(escenarios), quiebres=tuple(quiebres))
