"""Figuras del análisis: incertidumbre, calibración, aperturas, cascada, explicación y réplicas.

Usan la paleta y el estilo de ``reporte.py``: rampa azul para magnitudes, azul y naranja para
dos series que se comparan (el par que el validador de paletas ya aprobó) y grises para el
contexto. Cada título dice la conclusión y sale de las cifras de la corrida.

* ``incertidumbre.png``: margen de los sitios del ranking con su rango de escenarios y la
  probabilidad de que cada uno sea el mejor;
* ``calibracion.png``: cobertura real de los intervalos contra la nominal, y venta estimada
  contra la verdadera en los hexágonos libres (fuera de muestra);
* ``aperturas.png``: margen del plan de k aperturas (greedy, ingenuo y lo que se cree) y el
  margen marginal de cada apertura;
* ``mapa_aperturas.png``: el plan greedy sobre el mapa de cuánto le quita un local nuevo a la red;
* ``cascada.png``: del gasto al alcance del sitio 1 a su venta neta;
* ``explicacion.png``: importancia por permutación dejando una tienda fuera;
* ``dependencia.png``: dependencia parcial del modelo contra el efecto de la simulación;
* ``replicas.png``: arrepentimiento de cada método en otras ciudades simuladas.
"""

from __future__ import annotations

import textwrap
from pathlib import Path
from typing import Literal

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes
from matplotlib.colors import Normalize
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter

from geomodelo.decision import Analisis, Decision
from geomodelo.explicacion import CON_EFECTO, NOMBRE_ATRIBUTO, PASOS_CASCADA, SUBTOTALES
from geomodelo.formato import decimal, miles, pct
from geomodelo.geo import zona
from geomodelo.grilla import contorno
from geomodelo.pipeline import Resultado
from geomodelo.replicas import METODOS as METODOS_REPLICA
from geomodelo.replicas import NOMBRE_METODO as NOMBRE_METODO_REPLICA
from geomodelo.reporte import (
    COMPETENCIA,
    EJE,
    GRILLA,
    MAPA_COLOR,
    RAMPA,
    SERIE_1,
    SUPERFICIE,
    TINTA,
    TINTA_2,
    TOTAL,
    _barra,
    _escala,
    _leyenda,
    _mapa_base,
    _marcas_propias,
)
from geomodelo.salidas import AVISO_COSTOS, aviso
from geomodelo.ventas import NOMBRE_MODELO
from geomodelo.verdad import libres

FIGURAS_ANALISIS = (
    "incertidumbre.png",
    "calibracion.png",
    "aperturas.png",
    "mapa_aperturas.png",
    "cascada.png",
    "explicacion.png",
    "dependencia.png",
    "replicas.png",
)
TITULOS_ANALISIS = {
    "incertidumbre.png": "Margen de los sitios del ranking con su incertidumbre",
    "calibracion.png": "Calibración fuera de muestra de los intervalos y de la venta estimada",
    "aperturas.png": "Varias aperturas: plan conjunto contra los primeros del ranking",
    "mapa_aperturas.png": "Plan de aperturas sobre el mapa de canibalización",
    "cascada.png": "Del gasto al alcance del sitio 1 a su venta neta",
    "explicacion.png": "Importancia de cada atributo con tiendas que el modelo no vio",
    "dependencia.png": "Dependencia parcial del modelo contra el efecto de la simulación",
    "replicas.png": "La decisión repetida en otras ciudades simuladas",
}
VERDAD = COMPETENCIA  # la verdad de la simulación, en naranja: lo que en la realidad no se ve


def _limpiar(eje: Axes, grilla: Literal["both", "x", "y"] = "x") -> None:
    eje.grid(axis=grilla, color=GRILLA, linewidth=0.6)
    eje.set_axisbelow(True)
    for lado in ("top", "right"):
        eje.spines[lado].set_visible(False)


def _encabezado(figura: Figure, titulo: str, subtitulo: str, y: float = 0.94) -> None:
    figura.text(0.03, y, titulo, fontsize=12, color=TINTA, weight="bold")
    figura.text(0.03, y - 0.055, subtitulo, fontsize=8.5, color=TINTA_2)


def _pie(figura: Figure, *avisos: str) -> None:
    """Avisos al pie, partidos para que entren en el ancho de la figura."""
    ancho = round(16 * figura.get_figwidth())  # caracteres por línea a 7 puntos
    lineas = [linea for texto in avisos for linea in textwrap.wrap(texto, ancho)]
    alto = figura.get_figheight()
    for i, linea in enumerate(lineas):
        figura.text(0.03, (0.1 + 0.15 * (len(lineas) - 1 - i)) / alto, linea, fontsize=7, color=TINTA_2)


def _mil(valor: float) -> str:
    """1234567 -> «Bs 1,2 millones»; 108293 -> «Bs 108 mil»."""
    if abs(valor) >= 1e6:
        return f"Bs {decimal(valor / 1e6, 1)} millones"
    return f"Bs {miles(valor / 1e3)} mil"


CORTO = {
    "log_venta_huff": "la venta de Huff",
    "poblacion_1500m": "la población a 1,5 km",
    "ingreso_1500m": "el ingreso del barrio",
    "demanda_3km": "el gasto a 3 km",
    "competidores_1km": "los competidores a 1 km",
    "competidores_3km": "los competidores a 3 km",
    "propias_2km": "las tiendas propias a 2 km",
    "troncal_km": "la vía troncal",
    "primaria_km": "la vía primaria",
    "dist_centro_km": "la distancia al centro",
}
ETIQUETA_PASO = {
    "gasto": "Gasto al\nalcance",
    "competencia": "Compra en la\ncompetencia",
    "fuga": "Se fuga a\notros canales",
    "propias": "Sigue en\ntus tiendas",
    "huff": "Venta de Huff\ndel local",
    "correccion": "Corrección\ndel modelo",
    "venta": "Venta\nnueva",
    "canibalizacion": "Canibali-\nzación",
    "neta": "Venta\nneta",
}


def _miles_eje(v: float, _: object = None) -> str:
    return miles(v).replace("-", "−")


def _nombre_sitio(res: Resultado, k: int, puesto: int) -> str:
    g = res.grilla
    return f"Sitio {puesto} · {zona(float(g.lat[k]), float(g.lon[k]), res.params.centro)}"


# --------------------------------------------------------------------------- #
# Incertidumbre
# --------------------------------------------------------------------------- #


def titulo_incertidumbre(an: Analisis) -> str:
    """La conclusión completa: la probabilidad de ganar del sitio 1 y dónde cae su margen verdadero."""
    inc, v = an.incertidumbre, an.veredicto
    p05, p95 = inc.cuantiles[0][0], inc.cuantiles[0][-1]
    dentro = round(p05) <= round(float(an.verdad.margen[v.sitio])) <= round(p95)
    return f"El sitio 1 es el mejor en {pct(inc.prob_primero[0], 0)} de los escenarios, " + (
        "y su margen verdadero cae dentro del rango" if dentro else "pero su margen verdadero cae fuera del rango"
    )


def figura_incertidumbre(res: Resultado, an: Analisis, ruta: Path) -> None:
    inc, v = an.incertidumbre, an.veredicto
    n = len(inc.sitios)
    figura, eje = plt.subplots(figsize=(10.5, 0.42 * n + 2.6), dpi=150)
    figura.subplots_adjust(left=0.27, right=0.80, top=1 - 1.25 / (0.42 * n + 2.6), bottom=1.15 / (0.42 * n + 2.6))
    for y, k in enumerate(inc.sitios):
        p05, p25, _, p75, p95 = (v / 1e3 for v in inc.cuantiles[y])
        eje.plot([p05, p95], [y, y], color=RAMPA[1], linewidth=5, solid_capstyle="round", zorder=2)
        eje.plot([p25, p75], [y, y], color=RAMPA[3], linewidth=5, solid_capstyle="round", zorder=3)
        eje.scatter(float(res.margen[k]) / 1e3, y, s=42, color=TOTAL, edgecolors=SUPERFICIE, linewidths=1.6, zorder=4)
        eje.scatter(
            float(an.verdad.margen[k]) / 1e3,
            y,
            s=40,
            marker="D",
            facecolors=SUPERFICIE,
            edgecolors=VERDAD,
            linewidths=1.6,
            zorder=5,
        )
        for x, p in ((1.03, inc.prob_primero[y]), (1.13, inc.prob_primeros[y])):
            eje.text(x, y, pct(p, 0), transform=eje.get_yaxis_transform(), fontsize=8.5, color=TINTA, va="center")
    # Dos rótulos directos sobre la verdad: el puesto verdadero del sitio 1 y cuál es el mejor del ranking.
    rotulos = {0: f"de verdad, {miles(v.puesto)}.º de {miles(v.libres)} hexágonos libres"}
    mejor = max(range(n), key=lambda y: (round(float(an.verdad.margen[inc.sitios[y]])), -y))
    rotulos[mejor] = (
        "de verdad, el mejor de los libres" if v.mejor_en_ranking == mejor + 1 else ("de verdad, el mejor del ranking")
    )
    if mejor == 0 and v.puesto > 1:
        rotulos[0] = f"de verdad, el mejor del ranking y {miles(v.puesto)}.º de {miles(v.libres)} libres"
    izquierda, derecha = eje.get_xlim()
    for y, texto in rotulos.items():
        x = float(an.verdad.margen[inc.sitios[y]]) / 1e3
        a_la_derecha = x < (izquierda + derecha) / 2  # el texto va hacia el lado con más lugar
        eje.annotate(
            texto,
            (x, y),
            xytext=(-6 if a_la_derecha else 6, -8),
            textcoords="offset points",
            ha="left" if a_la_derecha else "right",
            va="top",
            fontsize=7.5,
            color=TINTA,
            annotation_clip=False,
            zorder=6,
        )
    for x, texto in ((1.03, "Mejor"), (1.13, "Entre 3")):
        eje.text(x, -0.9, texto, transform=eje.get_yaxis_transform(), fontsize=8, color=TINTA_2, va="center")
    eje.set_yticks(range(n), [_nombre_sitio(res, k, i + 1) for i, k in enumerate(inc.sitios)])
    eje.invert_yaxis()
    eje.tick_params(axis="y", length=0, labelsize=8.5, colors=TINTA)
    eje.spines["left"].set_visible(False)
    eje.xaxis.set_major_formatter(FuncFormatter(_miles_eje))
    eje.set_xlabel("Margen de contribución, miles de Bs al mes")
    _limpiar(eje)
    _encabezado(
        figura,
        titulo_incertidumbre(an),
        f"{miles(res.params.analisis.simulaciones)} escenarios de la venta de cada sitio con los errores del modelo "
        "dejando una tienda fuera (jackknife+). Canibalización y alquiler, fijos.",
        y=1 - 0.42 / (0.42 * n + 2.6),
    )
    leyenda = [
        Line2D([], [], color=RAMPA[1], linewidth=5, label="90 % de los escenarios"),
        Line2D([], [], color=RAMPA[3], linewidth=5, label="50 %"),
        Line2D(
            [], [], marker="o", ls="", markersize=7, markerfacecolor=TOTAL, markeredgecolor=SUPERFICIE, label="Estimado"
        ),
        Line2D(
            [],
            [],
            marker="D",
            ls="",
            markersize=6,
            markerfacecolor=SUPERFICIE,
            markeredgecolor=VERDAD,
            markeredgewidth=1.6,
            label="Verdad de la simulación (en la realidad no se ve)",
        ),
    ]
    figura.legend(
        handles=leyenda,
        loc="upper left",
        bbox_to_anchor=(0.025, 1 - 1.0 / (0.42 * n + 2.6)),
        ncol=4,
        frameon=False,
        fontsize=8,
        labelcolor=TINTA,
        columnspacing=1.4,
    )
    _pie(figura, aviso(res), AVISO_COSTOS)
    figura.savefig(ruta)
    plt.close(figura)


def figura_calibracion(res: Resultado, an: Analisis, ruta: Path) -> None:
    inc, rep, con = an.incertidumbre, an.replicas, an.contraste
    figura, (izq, der) = plt.subplots(1, 2, figsize=(10.5, 4.9), dpi=150)
    figura.subplots_adjust(left=0.07, right=0.97, top=0.79, bottom=0.17, wspace=0.28)
    niveles = [c.nivel for c in inc.cobertura]
    izq.plot([0.45, 1.0], [0.45, 1.0], color=EJE, linewidth=1.0, zorder=1)
    izq.text(0.46, 0.48, "cobertura = nivel", fontsize=7, color=TINTA_2, ha="left", va="bottom")
    for valores, color, nombre in (
        ([c.jackknife for c in inc.cobertura], SERIE_1, "Jackknife+"),
        ([c.normal for c in inc.cobertura], COMPETENCIA, "Normal (línea base)"),
    ):
        izq.plot(niveles, valores, color=color, linewidth=2, marker="o", markersize=5, label=nombre, zorder=3)
    coberturas = [c.cobertura for c in rep.ciudades]
    if coberturas:
        media = float(np.mean(coberturas))
        izq.plot([inc.nivel, inc.nivel], [min(coberturas), max(coberturas)], color=TOTAL, linewidth=1.2, zorder=2)
        izq.scatter(
            [inc.nivel],
            [media],
            s=46,
            marker="s",
            color=TOTAL,
            edgecolors=SUPERFICIE,
            linewidths=1.4,
            zorder=4,
            label=f"Jackknife+ en {len(coberturas)} ciudades (media y rango)",
        )
    izq.set_xlim(0.45, 1.0)
    izq.set_ylim(0.2, 1.02)
    formato = FuncFormatter(lambda v, _: pct(v, 0))
    izq.xaxis.set_major_formatter(formato)
    izq.yaxis.set_major_formatter(formato)
    izq.set_xlabel("Nivel nominal del intervalo")
    izq.set_ylabel("Hexágonos libres con la verdad dentro")
    izq.legend(loc="upper left", frameon=False, fontsize=7.5, labelcolor=TINTA)
    _limpiar(izq, "both")
    noventa = next((c for c in inc.cobertura if abs(c.nivel - inc.nivel) < 1e-9), inc.cobertura[-1])
    izq.set_title(
        f"Al {pct(inc.nivel, 0)} cubren {pct(noventa.jackknife, 0)} aquí"
        + (f" y {pct(float(np.mean(coberturas)), 0)} en promedio" if coberturas else ""),
        fontsize=9.5,
        loc="left",
        color=TINTA,
        weight="bold",
    )
    # Venta estimada contra la verdadera, en los hexágonos libres con alguien al alcance.
    candidatos = libres(res)
    candidatos = candidatos[res.evaluacion.venta_huff[candidatos] > 0]
    real = an.verdad.venta[candidatos] / 1e6
    estimada = res.evaluacion.venta[candidatos] / 1e6
    ingreso = res.atributos_candidatos[candidatos, 2]
    norma = Normalize(1.0, 5.0)
    tope = float(max(real.max(), estimada.max())) * 1.05
    der.plot([0, tope], [0, tope], color=EJE, linewidth=1.0, zorder=1)
    der.scatter(real, estimada, s=14, c=MAPA_COLOR(norma(ingreso)), edgecolors=SUPERFICIE, linewidths=0.4, zorder=2)
    sitio = res.mejores_margen[0]
    der.scatter(
        [an.verdad.venta[sitio] / 1e6],
        [res.evaluacion.venta[sitio] / 1e6],
        s=60,
        facecolors="none",
        edgecolors=TINTA,
        linewidths=1.6,
        zorder=3,
    )
    der.annotate(
        "sitio 1",
        (float(an.verdad.venta[sitio] / 1e6), float(res.evaluacion.venta[sitio] / 1e6)),
        xytext=(-8, 8),
        textcoords="offset points",
        ha="right",
        fontsize=8,
        color=TINTA,
    )
    der.set_xlim(0, tope)
    der.set_ylim(0, tope)
    der.set_aspect("equal")
    formato_m = FuncFormatter(lambda v, _: decimal(v, 0))
    der.xaxis.set_major_formatter(formato_m)
    der.yaxis.set_major_formatter(formato_m)
    der.set_xlabel("Venta nueva verdadera (millones de Bs al mes)")
    der.set_ylabel("Venta nueva estimada")
    _limpiar(der, "both")
    elegido = res.validacion.elegido
    error = con.error[elegido]
    der.set_title(
        f"MAPE {pct(error.mape)} fuera de muestra, contra {pct(res.validacion.metricas[elegido].mape)}",
        fontsize=9.5,
        loc="left",
        color=TINTA,
        weight="bold",
    )
    barra = der.inset_axes((0.5, 0.1, 0.45, 0.035))
    cb = figura.colorbar(plt.cm.ScalarMappable(norm=norma, cmap=MAPA_COLOR), cax=barra, orientation="horizontal")
    cb.outline.set_visible(False)
    cb.ax.tick_params(length=0, labelsize=7.5, colors=TINTA_2)
    cb.ax.xaxis.set_label_position("top")
    cb.set_label("Índice de ingreso del barrio (1 a 5)", fontsize=7.5, color=TINTA_2)
    _encabezado(
        figura,
        "¿Dicen la verdad los intervalos y la venta estimada en locales que no existen?",
        "Contra la verdad de la simulación en los hexágonos libres. "
        f"{NOMBRE_MODELO[elegido]}: sesgo {pct(error.sesgo, signo=True)}; los puntos claros son barrios de "
        "ingreso bajo.",
    )
    _pie(figura, aviso(res))
    figura.savefig(ruta)
    plt.close(figura)


# --------------------------------------------------------------------------- #
# Varias aperturas
# --------------------------------------------------------------------------- #


def figura_aperturas(res: Resultado, an: Analisis, ruta: Path) -> None:
    plan = an.plan
    figura, (izq, der) = plt.subplots(1, 2, figsize=(10.5, 4.7), dpi=150, gridspec_kw={"width_ratios": [1.25, 1]})
    figura.subplots_adjust(left=0.07, right=0.97, top=0.76, bottom=0.24, wspace=0.3)
    k = [x.aperturas for x in plan.ingenuo]
    series = [
        ([x.suma_individual / 1e6 for x in plan.ingenuo], TINTA_2, "Lo que se cree: suma de la tabla"),
        ([x.greedy / 1e6 for x in plan.ingenuo], SERIE_1, "Plan conjunto (greedy)"),
        ([x.valor / 1e6 for x in plan.ingenuo], COMPETENCIA, "Los primeros del ranking, juntos"),
    ]
    for valores, color, nombre in series:
        izq.plot(k, valores, color=color, linewidth=2, marker="o", markersize=4.5, zorder=3)
        izq.annotate(
            f"{nombre}: {decimal(valores[-1], 1)}",
            (k[-1], valores[-1]),
            xytext=(-4, 7 if color != COMPETENCIA else -12),
            textcoords="offset points",
            ha="right",
            fontsize=7.8,
            color=TINTA,
        )
    izq.set_xticks(k)
    izq.set_xlabel("Aperturas")
    izq.set_ylabel("Margen que suman a la red, millones de Bs al mes")
    izq.yaxis.set_major_formatter(FuncFormatter(lambda v, _: decimal(v, 0)))
    _limpiar(izq, "y")
    izq.set_title(
        "Margen del plan según cuántos locales se abren", fontsize=9.5, loc="left", color=TINTA, weight="bold"
    )
    marginales = [p.marginal / 1e3 for p in plan.pasos]
    der.bar(range(1, len(marginales) + 1), marginales, width=0.62, color=SERIE_1, edgecolor=SUPERFICIE, linewidth=1)
    for i, m in enumerate(marginales, start=1):
        der.text(i, m + max(marginales) * 0.015, miles(m), ha="center", va="bottom", fontsize=7, color=TINTA)
    der.axhline(0, color=EJE, linewidth=0.8)
    der.set_xticks(range(1, len(marginales) + 1))
    der.set_xlabel("Apertura del plan (en orden)")
    der.set_ylabel("Margen que suma, miles de Bs al mes")
    der.yaxis.set_major_formatter(FuncFormatter(_miles_eje))
    _limpiar(der, "y")
    der.set_title("Cuánto suma cada apertura nueva", fontsize=9.5, loc="left", color=TINTA, weight="bold")
    ultimo = plan.ingenuo[-1]
    _encabezado(
        figura,
        f"Abrir los {ultimo.aperturas} primeros del ranking deja {_mil(ultimo.valor)} al mes, no "
        f"{decimal(ultimo.suma_individual / 1e6, 1)}; el plan conjunto, {decimal(ultimo.greedy / 1e6, 1)}",
        "Los sitios del ranking están cerca entre sí y se quitan venta: el plan elige cada apertura con las anteriores "
        "ya abiertas (Huff con la red ampliada).",
    )
    _pie(figura, aviso(res), AVISO_COSTOS)
    figura.savefig(ruta)
    plt.close(figura)


def figura_mapa_aperturas(res: Resultado, an: Analisis, ruta: Path) -> None:
    e = res.evaluacion
    fraccion = np.divide(e.canibalizacion, e.venta, out=np.zeros_like(e.venta), where=e.venta > 0)
    pasos = an.plan.pasos
    figura, eje, norma = _mapa_base(
        res,
        fraccion,
        f"Un plan de {len(pasos)} aperturas reparte la red: {an.plan.convienen} de {len(pasos)} suman margen",
        "Color: qué parte de la venta de un local nuevo le quita a tus tiendas. Números: orden del plan greedy",
    )
    g = res.grilla
    _marcas_propias(eje, res)
    for orden, paso in enumerate(pasos, start=1):
        k = paso.sitio
        anillo = np.array(contorno(g.celdas[k]))
        eje.plot(anillo[:, 0], anillo[:, 1], color=SUPERFICIE, linewidth=2.2, zorder=7)
        eje.plot(anillo[:, 0], anillo[:, 1], color=TINTA, linewidth=0.9, zorder=8)
        eje.annotate(
            str(orden),
            (float(g.lon[k]), float(g.lat[k])),
            xytext=(9, 7),
            textcoords="offset points",
            fontsize=8,
            color=TINTA,
            weight="bold",
            zorder=9,
            bbox={"boxstyle": "round,pad=0.18", "fc": SUPERFICIE, "ec": "none", "alpha": 0.9},
        )
    _escala(eje, res)
    leyenda = [
        Line2D(
            [],
            [],
            marker="o",
            ls="",
            markersize=7,
            markerfacecolor=SUPERFICIE,
            markeredgecolor=TINTA,
            markeredgewidth=1.6,
            label="Tiendas propias",
        ),
        Line2D(
            [],
            [],
            marker="h",
            ls="",
            markersize=10,
            markerfacecolor="none",
            markeredgecolor=TINTA,
            label="Plan de aperturas",
        ),
    ]
    _leyenda(figura, leyenda)
    _barra(figura, norma, "Canibalización, % de la venta nueva", escala=0.01, decimales=0)
    figura.savefig(ruta)
    plt.close(figura)


# --------------------------------------------------------------------------- #
# Explicación
# --------------------------------------------------------------------------- #


def figura_cascada(res: Resultado, an: Analisis, ruta: Path) -> None:
    c = an.explicacion.cascada
    figura, eje = plt.subplots(figsize=(10.5, 4.6), dpi=150)
    figura.subplots_adjust(left=0.08, right=0.98, top=0.78, bottom=0.2)
    nivel = 0.0
    tope = c["gasto"] / 1e6
    for i, paso in enumerate(PASOS_CASCADA):
        valor = c[paso] / 1e6
        if paso in SUBTOTALES:
            inicio, fin, color = 0.0, valor, TOTAL
            nivel = valor
        else:
            inicio, fin = nivel, nivel + valor
            color = SERIE_1 if valor >= 0 else COMPETENCIA
            nivel = fin
        eje.bar(i, fin - inicio, bottom=inicio, width=0.62, color=color, edgecolor=SUPERFICIE, linewidth=1)
        texto = decimal(valor, 2) if paso in SUBTOTALES else ("+" if valor >= 0 else "−") + decimal(abs(valor), 2)
        eje.text(i, max(inicio, fin) + tope * 0.015, texto, ha="center", va="bottom", fontsize=8, color=TINTA)
        if i < len(PASOS_CASCADA) - 1:
            eje.plot([i + 0.31, i + 0.69], [nivel, nivel], color=EJE, linewidth=0.8, zorder=0)
    eje.set_xticks(range(len(PASOS_CASCADA)), [ETIQUETA_PASO[p] for p in PASOS_CASCADA], fontsize=7.8)
    eje.tick_params(axis="x", length=0)
    eje.set_ylim(0, tope * 1.12)
    eje.set_ylabel("Millones de Bs al mes")
    eje.yaxis.set_major_formatter(FuncFormatter(lambda v, _: decimal(v, 0)))
    _limpiar(eje, "y")
    _encabezado(
        figura,
        f"De {_mil(c['gasto'])} de gasto a su alcance, el sitio 1 deja {_mil(c['neta'])} de venta neta al mes",
        f"{_nombre_sitio(res, an.explicacion.sitio, 1)}. Reparto de Huff después de abrir, en los hexágonos a "
        f"{decimal(res.params.alcance_km, 0)} km o menos; la canibalización va con el factor observado de cada tienda.",
    )
    leyenda = [
        Patch(facecolor=TOTAL, label="Total y subtotales"),
        Patch(facecolor=COMPETENCIA, label="Resta"),
        Patch(facecolor=SERIE_1, label="Suma"),
    ]
    figura.legend(
        handles=leyenda,
        loc="upper left",
        bbox_to_anchor=(0.025, 0.86),
        ncol=3,
        frameon=False,
        fontsize=8,
        labelcolor=TINTA,
        handlelength=1.0,
    )
    _pie(figura, aviso(res))
    figura.savefig(ruta)
    plt.close(figura)


def figura_explicacion(res: Resultado, an: Analisis, ruta: Path) -> None:
    ex = an.explicacion
    imp = ex.importancia
    figura, eje = plt.subplots(figsize=(10.5, 4.8), dpi=150)
    figura.subplots_adjust(left=0.27, right=0.95, top=0.76, bottom=0.17)
    for y, i in enumerate(imp):
        color = SERIE_1 if i.atributo in CON_EFECTO else RAMPA[0]
        valor = 100 * i.aumento_mape
        eje.barh(y, valor, height=0.6, color=color, edgecolor=SUPERFICIE, linewidth=1)
        eje.plot([valor - 100 * i.desvio, valor + 100 * i.desvio], [y, y], color=TINTA_2, linewidth=1, zorder=3)
        eje.text(
            max(valor + 100 * i.desvio, 0) + 0.08,
            y,
            f"+{decimal(valor, 1)} pp" if valor >= 0 else f"−{decimal(-valor, 1)} pp",
            va="center",
            fontsize=7.8,
            color=TINTA,
        )
    eje.axvline(0, color=TINTA_2, linewidth=0.8)
    eje.set_yticks(range(len(imp)), [NOMBRE_ATRIBUTO[i.atributo] for i in imp])
    eje.invert_yaxis()
    eje.tick_params(axis="y", length=0, labelsize=8.5, colors=TINTA)
    eje.spines["left"].set_visible(False)
    eje.set_xlabel("Cuánto sube el MAPE dejando una tienda fuera al barajar el atributo (puntos porcentuales)")
    eje.xaxis.set_major_formatter(FuncFormatter(lambda v, _: decimal(v, 0)))
    _limpiar(eje)
    espurios = [i for i in imp[:3] if i.atributo not in CON_EFECTO]
    nota = (
        f"; con {CORTO[espurios[0].atributo]}, que no tiene efecto, sube {decimal(100 * espurios[0].aumento_mape, 1)}"
        if espurios
        else ""
    )
    primero = imp[0]
    _encabezado(
        figura,
        f"Barajar {CORTO[primero.atributo]} sube el error {decimal(100 * primero.aumento_mape, 1)} puntos{nota}",
        f"Importancia por permutación con los {len(res.validacion.observada)} modelos dejando una tienda fuera "
        f"(MAPE base {pct(ex.mape_base)}); la raya es ± un desvío entre 30 permutaciones.",
    )
    leyenda = [
        Patch(facecolor=SERIE_1, label="Tiene efecto en la simulación"),
        Patch(facecolor=RAMPA[0], label="No tiene efecto (si pesa, es una correlación espuria)"),
    ]
    figura.legend(
        handles=leyenda,
        loc="upper left",
        bbox_to_anchor=(0.025, 0.86),
        ncol=2,
        frameon=False,
        fontsize=8,
        labelcolor=TINTA,
        handlelength=1.0,
    )
    _pie(figura, aviso(res))
    figura.savefig(ruta)
    plt.close(figura)


def figura_dependencia(res: Resultado, an: Analisis, ruta: Path) -> None:
    deps = an.explicacion.dependencia
    figura, ejes = plt.subplots(1, len(deps), figsize=(10.5, 4.4), dpi=150, sharey=True)
    figura.subplots_adjust(left=0.08, right=0.98, top=0.72, bottom=0.2, wspace=0.12)
    for eje, d in zip(np.atleast_1d(ejes), deps, strict=True):
        eje.axvspan(*d.rango_tiendas, color=GRILLA, alpha=0.7, linewidth=0, zorder=0)
        margen_x = 0.03 * float(d.valores[-1] - d.valores[0])
        eje.set_xlim(float(d.valores[0]) - margen_x, float(d.valores[-1]) + margen_x)
        paso = d.atributo == "competidores_1km"
        estilo = {"drawstyle": "steps-mid"} if paso else {}
        eje.plot(d.valores, d.verdad, color=VERDAD, linewidth=2, zorder=2, **estilo)
        eje.plot(d.valores, d.modelo, color=SERIE_1, linewidth=2, zorder=3, **estilo)
        eje.axhline(0, color=EJE, linewidth=0.8, zorder=1)
        eje.set_xlabel(NOMBRE_ATRIBUTO[d.atributo])
        eje.set_title(NOMBRE_ATRIBUTO[d.atributo], fontsize=9.5, loc="left", color=TINTA, weight="bold")
        _limpiar(eje, "y")
        eje.xaxis.set_major_formatter(FuncFormatter(lambda v, _: decimal(v, 2).rstrip("0").rstrip(",")))
    primero = np.atleast_1d(ejes)[0]
    primero.set_ylabel("Efecto en la venta (log, centrado)")
    primero.yaxis.set_major_formatter(FuncFormatter(lambda v, _: decimal(v, 2).replace("-", "−")))
    ingreso = next(d for d in deps if d.atributo == "ingreso_1500m")
    i = int(np.argmin(np.abs(ingreso.valores - ingreso.rango_libres[0])))
    brecha = float(ingreso.modelo[i] - ingreso.verdad[i])
    _encabezado(
        figura,
        f"Donde no hay tiendas el modelo extrapola: con ingreso {decimal(float(ingreso.valores[i]), 1)} se equivoca "
        f"{pct(float(np.exp(brecha) - 1), 0, signo=True)} en la venta",
        f"Dependencia parcial del modelo final ({NOMBRE_MODELO[res.validacion.elegido]}) contra el efecto que puso la "
        "simulación. Gris: el rango de las tiendas propias.",
    )
    leyenda = [
        Line2D([], [], color=SERIE_1, linewidth=2, label="Modelo"),
        Line2D([], [], color=VERDAD, linewidth=2, label="Simulación (la regla verdadera)"),
        Patch(facecolor=GRILLA, label="Rango de las tiendas propias"),
    ]
    figura.legend(
        handles=leyenda,
        loc="upper left",
        bbox_to_anchor=(0.025, 0.86),
        ncol=3,
        frameon=False,
        fontsize=8,
        labelcolor=TINTA,
        handlelength=1.6,
    )
    _pie(figura, aviso(res))
    figura.savefig(ruta)
    plt.close(figura)


# --------------------------------------------------------------------------- #
# Réplicas
# --------------------------------------------------------------------------- #


def figura_replicas(res: Resultado, an: Analisis, ruta: Path) -> None:
    rep = an.replicas
    metodos = [m for m in METODOS_REPLICA if rep.de(m)]
    figura, eje = plt.subplots(figsize=(10.5, 0.5 * len(metodos) + 2.6), dpi=150)
    alto = 0.5 * len(metodos) + 2.6
    figura.subplots_adjust(left=0.3, right=0.8, top=1 - 1.3 / alto, bottom=0.95 / alto)
    rng = np.random.default_rng(0)  # solo para separar puntos que se pisan: no toca ninguna cifra
    for y, m in enumerate(metodos):
        valores = np.array(rep.de(m)) / 1e3
        color = SERIE_1 if m == "modelo" else TINTA_2
        eje.scatter(
            valores,
            y + rng.uniform(-0.16, 0.16, len(valores)),
            s=22,
            color=color,
            alpha=0.75,
            edgecolors=SUPERFICIE,
            linewidths=0.8,
            zorder=3,
        )
        mediana = float(np.median(valores))
        eje.plot([mediana, mediana], [y - 0.3, y + 0.3], color=TINTA, linewidth=2, zorder=4)
        for x, texto in ((1.03, miles(mediana)), (1.13, f"{rep.entre_primeros(m)} de {len(valores)}")):
            eje.text(x, y, texto, transform=eje.get_yaxis_transform(), fontsize=8.5, color=TINTA, va="center")
    for x, texto in ((1.03, "Mediana"), (1.13, "Entre los 3 mejores")):
        eje.text(x, -0.9, texto, transform=eje.get_yaxis_transform(), fontsize=8, color=TINTA_2, va="center")
    eje.set_yticks(range(len(metodos)), [NOMBRE_METODO_REPLICA[m] for m in metodos])
    eje.invert_yaxis()
    eje.tick_params(axis="y", length=0, labelsize=8.5, colors=TINTA)
    eje.spines["left"].set_visible(False)
    eje.set_xlim(left=-0.03 * max(max(rep.de(m)) for m in metodos) / 1e3)
    eje.xaxis.set_major_formatter(FuncFormatter(_miles_eje))
    eje.set_xlabel("Margen que se deja de ganar frente al mejor hexágono de verdad, miles de Bs al mes")
    _limpiar(eje)
    modelo = float(np.median(rep.de("modelo")))
    regla = float(np.median(rep.de("regla"))) if rep.de("regla") else None
    titulo = f"En {len(rep.ciudades)} ciudades simuladas, el modelo deja de ganar {_mil(modelo)} al mes"
    if regla is not None:
        titulo += f"; la regla simple, {_mil(regla)}"
    _encabezado(
        figura,
        titulo,
        "Cada punto es una ciudad con otras tiendas, ventas y alquiler (otra semilla) y la misma población del censo. "
        "Raya y cifra: la mediana.",
        y=1 - 0.42 / alto,
    )
    _pie(figura, aviso(res), AVISO_COSTOS)
    figura.savefig(ruta)
    plt.close(figura)


def escribir_figuras_analisis(res: Resultado, dec: Decision, directorio: Path) -> list[Path]:
    """Las figuras del análisis (ninguna sin el modelo de ventas)."""
    an = dec.analisis
    if an is None:
        return []
    funciones = (
        figura_incertidumbre,
        figura_calibracion,
        figura_aperturas,
        figura_mapa_aperturas,
        figura_cascada,
        figura_explicacion,
        figura_dependencia,
        figura_replicas,
    )
    rutas = []
    for nombre, funcion in zip(FIGURAS_ANALISIS, funciones, strict=True):
        if funcion is figura_replicas and not an.replicas.ciudades:
            continue
        ruta = directorio / nombre
        funcion(res, an, ruta)
        rutas.append(ruta)
    return rutas
