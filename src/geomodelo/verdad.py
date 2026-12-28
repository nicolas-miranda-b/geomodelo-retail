"""La «verdad» de la simulación: cuánto vendería de verdad un local nuevo en cada hexágono.

Solo existe porque las ventas son simuladas. La venta "observada" de cada tienda propia sale de
una regla conocida (``simulacion.simular_ventas_observadas``): venta de Huff x exp(visibilidad +
ingreso del área + saturación + ruido). Un local nuevo en el hexágono k vendería, con la misma
regla, su venta de Huff x exp(efectos del hexágono k + un ruido propio). El ruido de cada
candidato sale de un generador aparte, ``default_rng([semilla, FLUJO_VERDAD])``, una extracción
por celda en orden de identificador H3: no mueve ninguna extracción del resto del cálculo.

La canibalización no tiene nada que adivinar: en la ciudad simulada lo que pierde cada tienda
propia es la pérdida de Huff por su factor observado, que es justo lo que calcula
``expansion.evaluar_sitios``. Lo único que el modelo de ventas estima sin saberlo es la
corrección de la venta del local nuevo.

Con eso se puede medir lo que en un proyecto real no se puede antes de abrir: el error del modelo
en cientos de locales que no vio, si los intervalos de predicción cubren lo que dicen y cuánto
margen se pierde por elegir con el modelo en vez de con la verdad (el arrepentimiento). **No dice
nada sobre Santa Cruz**: dice si el método recupera una regla que se conoce.

**El modelo juega con ventaja.** Por defecto, la venta de Huff de la verdad es la del modelo: la misma
forma, el mismo alcance (3 km), el mismo exponente (2) y la misma fuga. Solo los efectos y el ruido son
desconocidos para él. Con ``params.gravedad_verdad`` la verdad sale de otro alcance u otro exponente y
el modelo sigue con los suyos: ``replicas.otras_gravedades`` repite así las réplicas.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from geomodelo import linea_base
from geomodelo.config import FLUJO_VERDAD
from geomodelo.expansion import mejores_sitios
from geomodelo.pipeline import Resultado
from geomodelo.simulacion import RUIDO_VENTAS, efectos_ventas
from geomodelo.ventas import MODELOS, Metricas, a_precision_fija, ajustar_final, columna


@dataclass(frozen=True)
class Verdad:
    """Por candidato (todas las celdas de la grilla, en su orden), lo que pasaría de verdad."""

    # log(venta verdadera / venta de Huff del modelo). Si el modelo conoce la gravedad: efectos + ruido
    log_correccion: NDArray[np.float64]
    venta: NDArray[np.float64]  # venta nueva verdadera (Bs al mes)
    margen: NDArray[np.float64]  # margen de contribución verdadero (Bs al mes)


def ruido_candidatos(semilla: int, n: int) -> NDArray[np.float64]:
    """El ruido propio de un local nuevo en cada una de las ``n`` celdas (generador aparte)."""
    rng = np.random.default_rng([semilla, FLUJO_VERDAD])
    return np.asarray(rng.normal(0.0, RUIDO_VENTAS, size=n), dtype=np.float64)


def calcular(res: Resultado) -> Verdad:
    """La venta y el margen que tendría de verdad un local nuevo en cada hexágono.

    Los efectos se calculan con los atributos a precisión fija, como los ven los modelos: así el
    resultado no depende del último bit de la venta de Huff (ver ``ventas.py``).
    """
    if not res.corregido:
        raise ValueError("la verdad de la simulación se compara con el modelo de ventas, no con Huff solo")
    x = a_precision_fija(res.atributos_candidatos)
    visibilidad, ingreso, saturacion = efectos_ventas(
        columna(x, "troncal_km"), columna(x, "ingreso_1500m"), columna(x, "competidores_1km")
    )
    log_correccion = visibilidad + ingreso + saturacion + ruido_candidatos(res.params.semilla, len(res.grilla))
    if res.params.conoce_la_gravedad:
        venta = res.evaluacion.venta_huff * np.exp(log_correccion)
        canibalizacion = res.evaluacion.canibalizacion
    else:
        real = res.apertura_verdad
        venta = real.venta * np.exp(log_correccion)
        canibalizacion = (real.perdidas * (res.observadas.venta / res.huff_verdad_propias)[None, :]).sum(axis=1)
        with np.errstate(divide="ignore", invalid="ignore"):  # donde el modelo no ve a nadie, infinito
            log_correccion = np.where(venta > 0, np.log(venta / res.evaluacion.venta_huff), log_correccion)
    margen = res.costos.margen(venta - canibalizacion)
    return Verdad(log_correccion=log_correccion, venta=venta, margen=margen)


def libres(res: Resultado) -> NDArray[np.int64]:
    """Hexágonos sin tienda (propia ni de la competencia), en orden de la grilla."""
    ocupadas = res.ocupadas
    return np.array([k for k in range(len(res.grilla)) if k not in ocupadas], dtype=np.int64)


def mejor_libre(margen: NDArray[np.float64], candidatos: NDArray[np.int64]) -> int:
    """El candidato de mayor margen redondeado a Bs (empate: identificador H3, como el ranking)."""
    redondeado = np.round(margen[candidatos])
    return int(candidatos[np.flatnonzero(redondeado == redondeado.max())[0]])


# Quién elige el sitio: el modelo que eligió la validación, cada modelo por su cuenta y la regla simple.
METODOS = ("modelo", "huff", "ridge", "gbm", "regla", "regla_gasto")
NOMBRE_METODO = {
    "modelo": "Modelo elegido por la validación",
    "huff": "Solo gravedad (Huff calibrado)",
    "ridge": "Huff + Ridge",
    "gbm": "Huff + gradient boosting",
    "regla": "Regla simple",
    "regla_gasto": "Regla de gasto por tienda",
}


@dataclass(frozen=True)
class Contraste:
    """Cada método de elección contra la verdad de la simulación, en una ciudad."""

    error: dict[str, Metricas]  # por modelo: venta nueva estimada contra la verdadera, en los libres
    elegido: dict[str, int]  # por método: el hexágono que elige
    margen: dict[str, float]  # por método: margen verdadero de lo que elige (Bs al mes)
    puesto: dict[str, int]  # por método: puesto verdadero de lo que elige entre los libres (1 = el mejor)
    oraculo: int  # el mejor hexágono libre por margen verdadero
    margen_oraculo: float

    def arrepentimiento(self, metodo: str) -> float:
        """Margen que se deja de ganar por elegir con ``metodo`` en vez de con la verdad (Bs al mes)."""
        return self.margen_oraculo - self.margen[metodo]


def margen_con_modelo(res: Resultado, nombre: str) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    """Venta nueva y margen de cada hexágono si se corrige Huff con el modelo ``nombre`` (entrenado con todas)."""
    if nombre == res.validacion.elegido:
        modelo = res.modelo
    else:
        modelo = ajustar_final(
            nombre, res.atributos_propias, res.venta_huff_propias, res.validacion.observada, res.params.semilla
        )
    venta = res.evaluacion.venta_huff * np.exp(modelo.predecir_log(res.atributos_candidatos))
    return venta, res.costos.margen(venta - res.evaluacion.canibalizacion)


def contrastar(res: Resultado, verdad: Verdad) -> Contraste:
    """Error fuera de muestra de cada modelo y margen verdadero del sitio que elige cada método."""
    candidatos = libres(res)
    con_venta = candidatos[res.evaluacion.venta_huff[candidatos] > 0]  # sin nadie al alcance no hay error que medir
    g, p = res.grilla, res.params
    error: dict[str, Metricas] = {}
    elegido: dict[str, int] = {"modelo": res.mejores_margen[0]}
    for nombre in MODELOS:
        venta, margen = margen_con_modelo(res, nombre)
        error[nombre] = Metricas.calcular(verdad.venta[con_venta], venta[con_venta])
        elegido[nombre] = mejores_sitios(g, margen, res.ocupadas, p.separacion_ranking_km, 1)[0]
    base = linea_base.evaluar(res)
    if base is not None:
        elegido["regla"] = base.sitio_regla
    elegido["regla_gasto"] = linea_base.sitio_regla_gasto(res, p.radio_regla_gasto_km)
    oraculo = mejor_libre(verdad.margen, candidatos)
    orden = sorted((int(k) for k in candidatos), key=lambda k: (-round(float(verdad.margen[k])), k))
    elegido = {m: elegido[m] for m in METODOS if m in elegido}
    return Contraste(
        error=error,
        elegido=elegido,
        margen={m: float(verdad.margen[k]) for m, k in elegido.items()},
        puesto={m: orden.index(k) + 1 for m, k in elegido.items()},
        oraculo=oraculo,
        margen_oraculo=float(verdad.margen[oraculo]),
    )
