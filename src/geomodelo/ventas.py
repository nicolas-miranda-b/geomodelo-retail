"""Modelo de ventas por tienda con aprendizaje automático, validado dejando una tienda fuera.

Huff da la base. Lo que la gravedad no ve (visibilidad, nivel de ingreso del barrio,
guerra de precios) se aprende de las ventas de las tiendas propias: cada modelo predice el
factor de corrección ``log(venta observada / venta de Huff)`` a partir de atributos del
área de influencia, y la predicción de venta es ``Huff x exp(corrección)``.

Se comparan tres modelos, con la misma validación:

* ``huff``: solo gravedad, calibrada con la corrección media de las tiendas de
  entrenamiento (la referencia que hay que superar);
* ``ridge``: regresión lineal con penalización (la línea base de aprendizaje automático);
  el alfa se elige con validación cruzada dentro de cada entrenamiento;
* ``gbm``: gradient boosting de árboles poco profundos, con hiperparámetros fijados antes
  de ver la validación.

Validación: con n tiendas se entrenan n modelos, cada uno sin una tienda, y se predice la
tienda que quedó fuera. La corrección predicha se recorta al rango visto en
entrenamiento: con pocas tiendas, un modelo no debería extrapolar.

**Entradas a precisión fija.** Los atributos y el objetivo entran a los modelos redondeados, al
entrenar y al predecir: los montos en Bs y los conteos a enteros, y lo demás (logaritmos, índice de
ingreso, km) a seis decimales (``DECIMALES_ATRIBUTO`` y ``DECIMALES_OBJETIVO``). Sin eso el
resultado dependía del procesador. La venta de Huff sale de productos de matrices, y OpenBLAS elige
en tiempo de ejecución el código según las instrucciones vectoriales de la máquina; cada variante
suma en otro orden y el resultado cambia en los últimos bits (unas 10⁻¹³ veces el valor). Un árbol
convierte esa diferencia en otro corte cuando dos casi empatan: con las mismas versiones y el mismo
código, la venta estimada de un sitio cambiaba hasta 0,8 % de una máquina a otra. Con las entradas
redondeadas todas las máquinas ven los mismos números y ajustan el mismo modelo. La precisión
elegida es mucho más fina que el dato y cientos de miles de veces más gruesa que ese ruido.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np
from numpy.typing import NDArray
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.linear_model import RidgeCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from geomodelo.grilla import Grilla
from geomodelo.simulacion import Poblacion, Tiendas

ATRIBUTOS = (
    "log_venta_huff",  # log de la venta que estima Huff para ese local
    "poblacion_1500m",  # habitantes a 1,5 km o menos
    "ingreso_1500m",  # índice de ingreso medio a 1,5 km, ponderado por población
    "demanda_3km",  # gasto mensual en la categoría a 3 km o menos (Bs)
    "competidores_1km",
    "competidores_3km",
    "propias_2km",  # otras tiendas propias a 2 km o menos
    "troncal_km",  # km de vía troncal en el hexágono del local
    "primaria_km",
    "dist_centro_km",
)
# Decimales con que entran los atributos y el objetivo a los modelos (ver el docstring del módulo):
# enteros los montos en Bs y los conteos, seis decimales lo demás.
DECIMALES_ATRIBUTO = {
    "log_venta_huff": 6,
    "poblacion_1500m": 0,
    "ingreso_1500m": 6,
    "demanda_3km": 0,
    "competidores_1km": 0,
    "competidores_3km": 0,
    "propias_2km": 0,
    "troncal_km": 6,
    "primaria_km": 6,
    "dist_centro_km": 6,
}
DECIMALES_OBJETIVO = 6  # log(venta observada / venta de Huff)
MODELOS = ("huff", "ridge", "gbm")
NOMBRE_MODELO = {
    "huff": "Solo gravedad (Huff calibrado)",
    "ridge": "Huff + Ridge (línea base)",
    "gbm": "Huff + gradient boosting",
}
ALFAS_RIDGE = tuple(float(a) for a in np.logspace(-2, 3, 26))
HIPERPARAMETROS_GBM: dict[str, Any] = {
    "n_estimators": 300,
    "learning_rate": 0.03,
    "max_depth": 2,
    "min_samples_leaf": 3,
    "subsample": 0.8,
}


def atributos(
    sitios: NDArray[np.int64],
    venta_huff: NDArray[np.float64],
    grilla: Grilla,
    poblacion: Poblacion,
    tiendas: Tiendas,
    son_propias: bool,
) -> NDArray[np.float64]:
    """Matriz sitios x ``ATRIBUTOS`` con lo que rodea a cada local (existente o candidato)."""
    d = grilla.distancias[sitios]  # sitios x celdas
    pob = poblacion.poblacion.astype(np.float64)
    cerca = d <= 1.5
    pob_cerca = cerca @ pob
    ingreso_cerca = np.divide(
        cerca @ (pob * poblacion.ingreso), pob_cerca, out=poblacion.ingreso[sitios].copy(), where=pob_cerca > 0
    )
    d_comp = grilla.distancias[np.ix_(sitios, tiendas.competencia)]
    d_prop = grilla.distancias[np.ix_(sitios, tiendas.propias)]
    propias_2km = (d_prop <= 2.0).sum(axis=1) - (1 if son_propias else 0)
    columnas = {
        "log_venta_huff": np.log(np.maximum(venta_huff, 1.0)),
        "poblacion_1500m": pob_cerca,
        "ingreso_1500m": ingreso_cerca,
        "demanda_3km": (d <= 3.0) @ poblacion.demanda,
        "competidores_1km": (d_comp <= 1.0).sum(axis=1),
        "competidores_3km": (d_comp <= 3.0).sum(axis=1),
        "propias_2km": propias_2km,
        "troncal_km": grilla.vias_km["trunk"][sitios],
        "primaria_km": grilla.vias_km["primary"][sitios],
        "dist_centro_km": grilla.dist_centro_km[sitios],
    }
    return np.column_stack([np.asarray(columnas[a], dtype=np.float64) for a in ATRIBUTOS])


def a_precision_fija(x: NDArray[np.float64]) -> NDArray[np.float64]:
    """La matriz de atributos como la ven los modelos: cada columna con sus ``DECIMALES_ATRIBUTO``."""
    x = np.asarray(x, dtype=np.float64)
    if x.ndim != 2 or x.shape[1] != len(ATRIBUTOS):
        raise ValueError(f"la matriz de atributos tiene que tener {len(ATRIBUTOS)} columnas: {', '.join(ATRIBUTOS)}")
    return np.column_stack([np.round(x[:, i], DECIMALES_ATRIBUTO[a]) for i, a in enumerate(ATRIBUTOS)])


def columna(x: NDArray[np.float64], nombre: str) -> NDArray[np.float64]:
    """La columna ``nombre`` de una matriz de atributos."""
    return x[:, ATRIBUTOS.index(nombre)]


@dataclass
class ModeloVentas:
    """Predice ``log(venta / venta de Huff)``; ver el docstring del módulo."""

    nombre: str
    semilla: int
    _estimador: Any = field(default=None, repr=False)
    _media: float = 0.0
    _rango: tuple[float, float] = (0.0, 0.0)

    def ajustar(self, x: NDArray[np.float64], y: NDArray[np.float64]) -> ModeloVentas:
        if self.nombre not in MODELOS:
            raise ValueError(f"modelo desconocido {self.nombre!r}; opciones: {', '.join(MODELOS)}")
        x, y = a_precision_fija(x), np.round(np.asarray(y, dtype=np.float64), DECIMALES_OBJETIVO)
        self._media = float(y.mean())
        self._rango = (float(y.min()), float(y.max()))
        if self.nombre == "ridge":
            self._estimador = make_pipeline(StandardScaler(), RidgeCV(alphas=ALFAS_RIDGE))
        elif self.nombre == "gbm":
            self._estimador = GradientBoostingRegressor(**HIPERPARAMETROS_GBM, random_state=self.semilla)
        if self._estimador is not None:
            self._estimador.fit(x, y)
        return self

    def predecir_log(self, x: NDArray[np.float64]) -> NDArray[np.float64]:
        if self._estimador is None:
            return np.full(len(x), self._media)
        bruto = np.asarray(self._estimador.predict(a_precision_fija(x)), dtype=np.float64)
        return np.clip(bruto, *self._rango)

    def importancia(self) -> dict[str, float]:
        """Importancia de cada atributo en el gradient boosting (reducción de impureza)."""
        if self.nombre != "gbm" or self._estimador is None:
            return {}
        valores = np.asarray(self._estimador.feature_importances_, dtype=np.float64)
        return {a: float(v) for a, v in zip(ATRIBUTOS, valores, strict=True)}


@dataclass(frozen=True)
class Metricas:
    """Errores de una predicción de venta contra la venta observada."""

    mape: float  # error porcentual absoluto medio (fracción)
    sesgo: float  # error porcentual medio con signo: + sobreestima, - subestima (fracción)
    mae_bs: float  # error absoluto medio en Bs al mes

    @classmethod
    def calcular(cls, real: NDArray[np.float64], prediccion: NDArray[np.float64]) -> Metricas:
        relativo = (prediccion - real) / real
        return cls(
            mape=float(np.abs(relativo).mean()),
            sesgo=float(relativo.mean()),
            mae_bs=float(np.abs(prediccion - real).mean()),
        )


@dataclass(frozen=True)
class Validacion:
    """Predicción de cada tienda hecha por un modelo que no la vio."""

    observada: NDArray[np.float64]
    venta_huff: NDArray[np.float64]
    predicciones: dict[str, NDArray[np.float64]]
    metricas: dict[str, Metricas]
    # Por modelo, el ajustado sin cada tienda (en el orden de las tiendas). Los usan los intervalos de
    # ``incertidumbre.py`` y la importancia por permutación de ``explicacion.py``: no se reentrena nada.
    modelos_fuera: dict[str, tuple[ModeloVentas, ...]] = field(default_factory=dict)

    @property
    def elegido(self) -> str:
        """El de menor MAPE; ante empate, el más simple (orden de ``MODELOS``)."""
        return min(MODELOS, key=lambda m: (round(self.metricas[m].mape, 6), MODELOS.index(m)))


def validar_dejando_una_fuera(
    x: NDArray[np.float64], venta_huff: NDArray[np.float64], observada: NDArray[np.float64], semilla: int
) -> Validacion:
    """Leave-one-out: n entrenamientos con n - 1 tiendas, una predicción por tienda y modelo."""
    n = len(observada)
    if not len(x) == len(venta_huff) == n:
        raise ValueError("atributos, venta de Huff y venta observada tienen que tener una fila por tienda")
    y = np.log(observada / venta_huff)
    predicciones = {m: np.empty(n) for m in MODELOS}
    ajustados: dict[str, list[ModeloVentas]] = {m: [] for m in MODELOS}
    for fuera in range(n):
        dentro = np.arange(n) != fuera
        for nombre in MODELOS:
            modelo = ModeloVentas(nombre, semilla).ajustar(x[dentro], y[dentro])
            correccion = modelo.predecir_log(x[[fuera]])[0]
            predicciones[nombre][fuera] = venta_huff[fuera] * np.exp(correccion)
            ajustados[nombre].append(modelo)
    metricas = {m: Metricas.calcular(observada, predicciones[m]) for m in MODELOS}
    return Validacion(
        observada=observada,
        venta_huff=venta_huff,
        predicciones=predicciones,
        metricas=metricas,
        modelos_fuera={m: tuple(lista) for m, lista in ajustados.items()},
    )


def objetivo(observada: NDArray[np.float64], venta_huff: NDArray[np.float64]) -> NDArray[np.float64]:
    """Lo que aprenden los modelos, como lo ven: ``log(venta observada / venta de Huff)`` a precisión fija."""
    return np.asarray(np.round(np.log(observada / venta_huff), DECIMALES_OBJETIVO), dtype=np.float64)


def ajustar_final(
    nombre: str, x: NDArray[np.float64], venta_huff: NDArray[np.float64], observada: NDArray[np.float64], semilla: int
) -> ModeloVentas:
    """El modelo elegido, entrenado con todas las tiendas, para estimar locales nuevos."""
    return ModeloVentas(nombre, semilla).ajustar(x, np.log(observada / venta_huff))
