"""Parámetros del geomodelo: todo lo que se puede cambiar está en un solo lugar.

Los valores por defecto reproducen la ciudad simulada de la demo publicada en
https://nicolas-miranda-b.github.io/proyectos/geomodelo/ (misma semilla, mismas tiendas).

Los costos de un local (:class:`SupuestosCosto`) y los rangos de la sensibilidad
(:class:`SupuestosSensibilidad`) son **supuestos**: órdenes de magnitud para Santa Cruz,
no relevados, a confirmar con corredores inmobiliarios y con el negocio.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

SEMILLA = 20261128
CENTRO: tuple[float, float] = (-17.7833, -63.1821)  # plaza 24 de Septiembre (lat, lon)

RUTA_VIAS = Path("data/scz_vias.json")
RUTA_CENSO = Path("data/censo_h3r8.csv")  # Censo 2024 del INE por hexágono, del censo-h3-bolivia
FUENTES_POBLACION = ("censo", "simulada")
DIR_SALIDAS = Path("outputs")
DIR_FIGURAS = Path("docs/img")
DIR_WEB = Path("outputs/web")

# Flujo del generador aleatorio para el ruido del alquiler. Es un generador aparte,
# derivado de la semilla, para no mover ninguna extracción de la demo publicada.
FLUJO_ALQUILER = 1
# Otros dos generadores aparte, por la misma razón: el ruido que tendría un local nuevo en cada hexágono
# (la "verdad" de la simulación, ``verdad.py``) y los sorteos de la simulación de la incertidumbre.
FLUJO_VERDAD = 2
FLUJO_INCERTIDUMBRE = 3
FLUJO_EXPLICACION = 4  # las permutaciones de la importancia por permutación (``explicacion.py``)


@dataclass(frozen=True)
class SupuestosCosto:
    """Costo de ocupación y margen de un local nuevo, en Bs al mes. **Supuestos a confirmar.**

    Alquiler por hexágono, en Bs por m² al mes::

        base x exp(por_ingreso x (ingreso del barrio - 1))
             x (1 + centro x exp(-distancia al centro / escala_centro))
             x (1 + troncal si el hexágono está sobre una troncal) x ruido

    Con estos valores sale de unos Bs 33 a 137 por m² al mes (mediana Bs 56): el orden de
    magnitud de un local comercial grande en Santa Cruz, más caro en el centro, en los
    barrios de ingreso alto y sobre los anillos y radiales troncales.
    """

    alquiler_base_bs_m2: float = 38.0  # local lejos del centro, sin troncal, barrio de ingreso 1
    alquiler_por_ingreso: float = 0.30  # en logaritmo, por punto del índice de ingreso (1 a 5)
    alquiler_centro: float = 0.8  # +80 % en el centro, que se diluye con la distancia
    alquiler_escala_centro_km: float = 3.0
    alquiler_troncal: float = 0.20  # +20 % sobre una troncal (la misma regla que la visibilidad)
    alquiler_ruido: float = 0.12  # desvío del logaritmo: lo que cada local tiene de particular
    local_m2: float = 1000.0  # local tipo (salón de venta y depósito)
    margen_bruto: float = 0.22  # (venta - costo de la mercadería) / venta
    costo_fijo_bs_mes: float = 220_000.0  # personal y servicios del local

    def __post_init__(self) -> None:
        if not 0 < self.margen_bruto < 1:
            raise ValueError("el margen bruto es una fracción de la venta, entre 0 y 1")
        if self.local_m2 <= 0 or self.alquiler_base_bs_m2 <= 0:
            raise ValueError("los m² del local y el alquiler base tienen que ser positivos")
        if self.costo_fijo_bs_mes < 0 or self.alquiler_ruido < 0:
            raise ValueError("el costo fijo y el ruido del alquiler no pueden ser negativos")


@dataclass(frozen=True)
class SupuestosSensibilidad:
    """Cuánto se mueve cada supuesto en la sensibilidad (una cosa a la vez)."""

    alquiler: float = 0.30  # alquiler de todos los hexágonos x (1 +- 30 %)
    demanda: float = 0.20  # gasto en la categoría de toda la ciudad x (1 +- 20 %)
    exponente: float = 0.25  # exponente de distancia de Huff x (1 +- 25 %): de 1,5 a 2,5
    pasos: int = 5  # valores por supuesto, extremos y caso base incluidos (impar)
    # Un quiebre fuera de este rango de multiplicadores se informa como "sin quiebre".
    rango_quiebre: tuple[float, float] = (0.5, 2.0)

    def __post_init__(self) -> None:
        if self.pasos < 3 or self.pasos % 2 == 0:
            raise ValueError("la sensibilidad necesita un número impar de pasos, al menos 3")
        if not 0 < self.rango_quiebre[0] < 1 < self.rango_quiebre[1]:
            raise ValueError("el rango de quiebre tiene que contener el multiplicador 1")


@dataclass(frozen=True)
class SupuestosAnalisis:
    """Tamaño de los análisis que se suman a la decisión: incertidumbre, varias aperturas y réplicas."""

    nivel_intervalo: float = 0.90  # nivel nominal de los intervalos de predicción (jackknife+)
    simulaciones: int = 20_000  # sorteos para la probabilidad de que cada sitio sea el mejor
    # Niveles en que se mide la cobertura real de los intervalos contra la verdad de la simulación
    niveles_cobertura: tuple[float, ...] = (0.5, 0.6, 0.7, 0.8, 0.9, 0.95)
    aperturas: int = 10  # hasta cuántas aperturas se planifican en conjunto
    aperturas_exactas: int = 4  # hasta qué tamaño de plan se compara con el óptimo exacto
    instancia_exacta: int = 30  # candidatos de la instancia chica en que se enumeran todos los planes
    replicas: int = 30  # ciudades simuladas (otras semillas) en que se repite la decisión
    # Otras gravedades con que se genera la verdad, (alcance en km, exponente): el modelo sigue usando la
    # suya. Las ventas observadas también salen de esa otra gravedad. Vacío: no se prueba.
    otras_gravedades: tuple[tuple[float, float], ...] = ((5.0, 2.0), (3.0, 1.5), (3.0, 2.5))

    def __post_init__(self) -> None:
        if not 0.5 <= self.nivel_intervalo < 1:
            raise ValueError("el nivel de los intervalos es una fracción entre 0,5 y 1")
        if self.simulaciones < 100:
            raise ValueError("la simulación de la incertidumbre necesita al menos 100 sorteos")
        if not 1 <= self.aperturas_exactas <= self.aperturas:
            raise ValueError("el plan exacto no puede tener más aperturas que el plan")
        if self.instancia_exacta < self.aperturas_exactas or self.replicas < 0:
            raise ValueError("la instancia exacta tiene que alcanzar para el plan y las réplicas no son negativas")
        if any(alcance <= 0 or exponente <= 0 for alcance, exponente in self.otras_gravedades):
            raise ValueError("el alcance y el exponente de las otras gravedades tienen que ser positivos")


@dataclass(frozen=True)
class Parametros:
    """Parámetros de un escenario. Los de prueba usan una ciudad más chica."""

    semilla: int = SEMILLA
    centro: tuple[float, float] = CENTRO
    # Población e ingreso: "censo" (INE 2024, censo-h3-bolivia) o "simulada" (la ciudad de la primera demo)
    poblacion: str = "censo"
    # Grilla
    resolucion: int = 8
    radio_km: float = 11.5
    # Tiendas
    n_propias: int = 24
    n_competencia: int = 52
    separacion_propias_km: float = 1.1
    separacion_competencia_km: float = 0.6
    sesgo_centro_propias_km: float = 5.0
    sesgo_centro_competencia_km: float = 6.5
    atraccion_competencia: tuple[float, float] = (0.75, 1.05)
    # Modelo de Huff: atracción / (distancia + desfase)^exponente dentro del alcance
    alcance_km: float = 3.0
    desfase_km: float = 0.25
    fuga: float = 0.12
    exponente_distancia: float = 2.0
    # La gravedad que genera la verdad de la simulación, (alcance, exponente). None: la misma del modelo.
    gravedad_verdad: tuple[float, float] | None = None
    # Evaluación de sitios nuevos
    radio_competidores_km: float = 1.0
    separacion_ranking_km: float = 1.2
    n_mejores: int = 10
    umbral_afectada_bs: float = 500.0
    n_afectadas: int = 3
    # Decisión: costos, sitios que se comparan, línea base y sensibilidad
    costos: SupuestosCosto = field(default_factory=SupuestosCosto)
    n_comparar: int = 3
    radio_poblacion_regla_km: float = 2.0  # la regla simple mira la población a 2 km
    radio_regla_gasto_km: float = 3.0  # la segunda regla: gasto y tiendas a 3 km
    sensibilidad: SupuestosSensibilidad = field(default_factory=SupuestosSensibilidad)
    analisis: SupuestosAnalisis = field(default_factory=SupuestosAnalisis)

    @property
    def conoce_la_gravedad(self) -> bool:
        """El modelo usa la misma gravedad que generó las ventas (el caso base, y el más favorable)."""
        return self.gravedad_verdad in (None, (self.alcance_km, self.exponente_distancia))

    def __post_init__(self) -> None:
        if self.poblacion not in FUENTES_POBLACION:
            raise ValueError(f"la población es {' o '.join(FUENTES_POBLACION)}, no {self.poblacion!r}")
        if self.radio_km <= 0 or self.alcance_km <= 0:
            raise ValueError("el radio y el alcance tienen que ser positivos")
        if self.exponente_distancia <= 0:
            raise ValueError("el exponente de distancia de Huff tiene que ser positivo")
        if not 2 <= self.n_comparar <= self.n_mejores:
            raise ValueError("se comparan al menos 2 sitios y no más que los del ranking")
        if self.n_propias < 3:
            raise ValueError("la validación dejando una tienda fuera necesita al menos 3 tiendas propias")
        if self.fuga <= 0:
            raise ValueError("la fuga tiene que ser positiva: es lo que se compra fuera de la red modelada")


def escenario_chico(semilla: int = SEMILLA, poblacion: str = "censo") -> Parametros:
    """Una ciudad de 4 km de radio con 8 tiendas propias y 12 de la competencia (pruebas y CI)."""
    return Parametros(
        semilla=semilla,
        poblacion=poblacion,
        radio_km=4.0,
        n_propias=8,
        n_competencia=12,
        n_mejores=4,
        analisis=SupuestosAnalisis(
            simulaciones=2_000,
            aperturas=4,
            aperturas_exactas=3,
            instancia_exacta=12,
            replicas=3,
            otras_gravedades=((5.0, 2.0),),
        ),
    )
