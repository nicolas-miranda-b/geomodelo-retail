"""Varias aperturas a la vez: el plan de k locales nuevos, con la canibalización entre ellos.

El ranking por margen son alternativas: cada sitio se evalúa como única apertura. Abrir dos
sitios del ranking no suma sus márgenes, porque se quitan venta entre ellos. Aquí se evalúa un
**plan** S (un conjunto de hexágonos) con el mismo Huff: la red propia pasa a tener las tiendas de
hoy más las de S, y se mide cuánto crece su margen.

Con ``T[c]`` el total de utilidades de la celda c (más la fuga), ``w[c] = sum_i f_i u[c, i]`` la
utilidad de las tiendas propias ponderada por su factor observado y ``v[c, j]`` la de un local
nuevo en j, con corrección ``g_j`` del modelo de ventas::

    venta de la red con S = sum_c D[c] (w[c] + sum_{j en S} g_j v[c, j]) / (T[c] + sum_{j en S} v[c, j])
    valor(S) = margen bruto x (venta de la red con S - venta de la red hoy) - sum_{j en S} (alquiler_j + costo fijo)

Con un solo sitio, ``valor({k})`` es exactamente el margen de contribución del ranking (venta
nueva menos canibalización). Con varios, la canibalización entre los nuevos queda adentro.

* **Greedy.** Se agrega, de a uno, el hexágono libre que más sube el valor del plan (margen
  marginal redondeado a Bs; empate: identificador H3). La curva de margen marginal por apertura
  dice cuántas aperturas siguen dejando margen.
* **Óptimo exacto en una instancia chica.** Con los ``instancia_exacta`` mejores hexágonos por
  margen individual se enumeran todos los planes de 1 a ``aperturas_exactas`` locales y se compara
  el mejor con el greedy sobre esos mismos candidatos.
* **Ingenuo.** Abrir los k primeros del ranking por margen, que es lo que se haría leyendo la
  tabla: se informa la suma de sus márgenes individuales (lo que se cree) y el valor del plan (lo
  que deja de verdad con la canibalización entre ellos).

Supone lo mismo que el resto del modelo: la competencia no reacciona y la red de hoy no cambia.
Con la corrección verdadera de la simulación (``verdad.py``) se mide además lo que dejaría cada
plan de verdad.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from itertools import combinations

import numpy as np
from numpy.typing import NDArray

from geomodelo.huff import utilidad
from geomodelo.pipeline import Resultado
from geomodelo.verdad import libres

LOTE = 4096  # planes que se evalúan juntos en la enumeración exacta


@dataclass(frozen=True)
class Red:
    """Lo que hace falta para evaluar cualquier plan: celdas x candidatos y por celda."""

    demanda: NDArray[np.float64]  # D[c]
    total: NDArray[np.float64]  # T[c]
    propia: NDArray[np.float64]  # w[c]
    nueva: NDArray[np.float64]  # v[c, k]: utilidad de un local nuevo en cada candidato
    correccion: NDArray[np.float64]  # g_k
    costo: NDArray[np.float64]  # alquiler del local + costo fijo de cada candidato (Bs al mes)
    margen_bruto: float

    def venta(self, planes: NDArray[np.int64]) -> NDArray[np.float64]:
        """Venta de la red propia con cada plan (filas de ``planes``); un plan vacío es la red de hoy."""
        if planes.shape[1] == 0:
            return np.full(len(planes), float(self.demanda @ (self.propia / self.total)))
        v = self.nueva[:, planes]  # celdas x planes x sitios
        total = self.total[:, None] + v.sum(axis=2)
        propia = self.propia[:, None] + (v * self.correccion[planes][None, :, :]).sum(axis=2)
        return np.asarray(self.demanda @ (propia / total), dtype=np.float64)

    def valor(self, planes: NDArray[np.int64]) -> NDArray[np.float64]:
        """Margen de contribución que suma cada plan a la red (Bs al mes)."""
        base = float(self.demanda @ (self.propia / self.total))
        costo = self.costo[planes].sum(axis=1) if planes.shape[1] else np.zeros(len(planes))
        return np.asarray(self.margen_bruto * (self.venta(planes) - base) - costo, dtype=np.float64)

    def marginal(self, plan: Sequence[int]) -> NDArray[np.float64]:
        """Cuánto sube el valor del plan si se le agrega cada candidato (Bs al mes)."""
        idx = np.asarray(list(plan), dtype=np.int64)
        v_plan = self.nueva[:, idx]
        total = self.total + v_plan.sum(axis=1)
        propia = self.propia + (v_plan * self.correccion[idx]).sum(axis=1)
        antes = propia / total
        despues = (propia[:, None] + self.nueva * self.correccion[None, :]) / (total[:, None] + self.nueva)
        ganancia = self.demanda @ (despues - antes[:, None])
        return np.asarray(self.margen_bruto * ganancia - self.costo, dtype=np.float64)


@dataclass(frozen=True)
class Paso:
    """Una apertura del plan greedy."""

    sitio: int
    marginal: float  # cuánto suma esta apertura (Bs al mes)
    acumulado: float  # valor del plan hasta aquí
    acumulado_verdadero: float | None  # el mismo plan con la corrección verdadera de la simulación


@dataclass(frozen=True)
class Exacto:
    """Greedy contra el óptimo en la instancia chica, para un tamaño de plan."""

    aperturas: int
    greedy: float
    optimo: float
    plan_optimo: tuple[int, ...]
    planes: int  # cuántos planes se enumeraron


@dataclass(frozen=True)
class Ingenuo:
    """Abrir los k primeros del ranking por margen."""

    aperturas: int
    suma_individual: float  # lo que se cree sumando la tabla
    valor: float  # lo que deja el plan con la canibalización entre ellos
    greedy: float  # lo que deja el plan greedy del mismo tamaño


@dataclass(frozen=True)
class Plan:
    pasos: tuple[Paso, ...]
    exacto: tuple[Exacto, ...]
    ingenuo: tuple[Ingenuo, ...]
    instancia: tuple[int, ...]  # candidatos de la instancia chica

    @property
    def convienen(self) -> int:
        """Aperturas del plan con margen marginal positivo."""
        return sum(1 for p in self.pasos if p.marginal > 0)


def red(res: Resultado, correccion: NDArray[np.float64] | None = None) -> Red:
    """La red de hoy y la utilidad de un local nuevo en cada hexágono; ``correccion`` reemplaza la del modelo."""
    p, r, c = res.params, res.reparto, res.costos
    n = len(res.tiendas.propias)
    return Red(
        demanda=r.demanda,
        total=r.total,
        propia=r.utilidades[:, :n] @ res.factor_propias,
        nueva=utilidad(res.grilla.distancias, 1.0, p.alcance_km, p.desfase_km, p.exponente_distancia),
        correccion=res.evaluacion.correccion if correccion is None else correccion,
        costo=c.alquiler_mes + c.costo_fijo,
        margen_bruto=c.margen_bruto,
    )


def greedy(r: Red, candidatos: NDArray[np.int64], aperturas: int) -> list[tuple[int, float]]:
    """Plan greedy: (sitio, margen marginal) de cada apertura, en orden."""
    plan: list[tuple[int, float]] = []
    disponibles = np.ones(len(r.demanda), dtype=bool)
    mascara = np.zeros(len(r.demanda), dtype=bool)
    mascara[candidatos] = True
    for _ in range(min(aperturas, len(candidatos))):
        marginal = np.round(r.marginal([s for s, _ in plan]))
        validos = np.flatnonzero(mascara & disponibles)
        mejor = int(validos[np.argmax(marginal[validos])])  # argmax: el primero, de menor identificador H3
        plan.append((mejor, float(marginal[mejor])))
        disponibles[mejor] = False
    return plan


def optimo(r: Red, candidatos: Sequence[int], aperturas: int) -> tuple[float, tuple[int, ...], int]:
    """El mejor plan de ``aperturas`` locales entre ``candidatos``, enumerando todos (valor, plan, cuántos)."""
    mejor_valor, total = -np.inf, 0
    mejor_plan: tuple[int, ...] = ()
    todos = combinations(sorted(candidatos), aperturas)
    while True:
        lote = np.array([c for _, c in zip(range(LOTE), todos, strict=False)], dtype=np.int64)
        if len(lote) == 0:
            break
        total += len(lote)
        valores = np.round(r.valor(lote))
        i = int(np.argmax(valores))
        if valores[i] > mejor_valor:
            mejor_valor, mejor_plan = float(valores[i]), tuple(int(k) for k in lote[i])
    return mejor_valor, mejor_plan, total


def planificar(res: Resultado, correccion_verdadera: NDArray[np.float64] | None = None) -> Plan:
    """Plan greedy de hasta ``aperturas`` locales, contraste con el óptimo exacto y con el plan ingenuo."""
    a = res.params.analisis
    r = red(res)
    candidatos = libres(res)
    pasos_greedy = greedy(r, candidatos, a.aperturas)
    verdadera = red(res, correccion_verdadera) if correccion_verdadera is not None else None
    pasos, acumulado = [], 0.0
    for i, (sitio, marginal) in enumerate(pasos_greedy, start=1):
        acumulado += marginal
        plan = np.array([[s for s, _ in pasos_greedy[:i]]], dtype=np.int64)
        real = float(verdadera.valor(plan)[0]) if verdadera is not None else None
        pasos.append(Paso(sitio=sitio, marginal=marginal, acumulado=acumulado, acumulado_verdadero=real))
    # Instancia chica: los mejores libres por margen individual (sin separación).
    margen = res.margen
    instancia = tuple(sorted((int(k) for k in candidatos), key=lambda k: (-round(float(margen[k])), k)))
    instancia = instancia[: a.instancia_exacta]
    exacto = []
    greedy_chico = greedy(r, np.array(instancia, dtype=np.int64), a.aperturas_exactas)
    for k in range(1, a.aperturas_exactas + 1):
        valor_greedy = float(np.round(r.valor(np.array([[s for s, _ in greedy_chico[:k]]], dtype=np.int64))[0]))
        valor_optimo, plan_optimo, enumerados = optimo(r, instancia, k)
        exacto.append(Exacto(k, valor_greedy, valor_optimo, plan_optimo, enumerados))
    ingenuo = []
    for k in range(1, min(a.aperturas, len(res.mejores_margen)) + 1):
        primeros = np.array([res.mejores_margen[:k]], dtype=np.int64)
        ingenuo.append(
            Ingenuo(
                aperturas=k,
                suma_individual=float(sum(margen[s] for s in res.mejores_margen[:k])),
                valor=float(r.valor(primeros)[0]),
                greedy=pasos[k - 1].acumulado,
            )
        )
    return Plan(pasos=tuple(pasos), exacto=tuple(exacto), ingenuo=tuple(ingenuo), instancia=instancia)
