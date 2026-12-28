"""Figuras (matplotlib) y reporte en Markdown con las cifras de una corrida.

``python -m geomodelo report`` escribe:

* ``docs/img/demanda.png``: demanda mensual por hexágono, tiendas propias y competencia;
* ``docs/img/venta_neta.png``: venta neta de un local nuevo y los 10 mejores sitios por margen;
* ``docs/img/validacion.png``: venta observada contra predicha, dejando cada tienda fuera;
* ``docs/img/comparacion.png``: de la venta al margen de contribución, en los tres mejores sitios;
* ``docs/img/sensibilidad.png``: tornado del margen del sitio 1 y de su ventaja sobre el 2;
* las figuras del análisis (``figuras_analisis.py``): incertidumbre, calibración, aperturas, mapa del
  plan, cascada, importancia, dependencia parcial y réplicas;
* ``outputs/reporte.md``: las cifras, en tablas;
* los bloques de cifras del ``README.md`` (entre las marcas ``<!-- cifras... -->``): el titular
  (``cifras-titular``, lo primero que se lee), el principal (la recomendación en detalle) y uno por
  sección.

Ninguna cifra ni frase de los bloques está escrita a mano: salen de la corrida.
"""

from __future__ import annotations

import math
import re
import textwrap
from collections.abc import Callable
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib import patheffects
from matplotlib.axes import Axes
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter, MaxNLocator
from numpy.typing import NDArray

from geomodelo.censo import ESTADOS, NOMBRE_ESTADO, SIN_DATO, SIN_MANZANOS
from geomodelo.cobertura import RADIO_CERCA_KM, Cobertura, Cota
from geomodelo.comparacion import Ficha, por_que_gana
from geomodelo.decision import Decision
from geomodelo.formato import bs, decimal, miles, millones, pct
from geomodelo.geo import zona
from geomodelo.grilla import contorno
from geomodelo.linea_base import CRITERIO_DISTANCIA, texto_regla, texto_regla_gasto
from geomodelo.pipeline import Resultado
from geomodelo.reporte_analisis import (
    RECOMENDACION_EN,
    bloque_aperturas,
    bloque_explicacion,
    bloque_incertidumbre,
    bloque_tecnicas,
    bloque_titular,
    bloque_verdad,
    dato_campo,
    error_ingles,
    frase_ingles,
    linea_base_verdad,
    nota_sensibilidad,
    parrafos_recomendacion,
    regla_ingles,
    veredicto_ingles,
)
from geomodelo.salidas import AVISO_COSTOS, AVISO_VERDAD, aviso, cambio_margen, mismos_sitios
from geomodelo.sensibilidad import FACTORES, NOMBRE_FACTOR, Escenario, Quiebre
from geomodelo.ventas import ATRIBUTOS, MODELOS, NOMBRE_MODELO
from geomodelo.vias import Via

# Paleta (ver docs/metodo.md): rampa secuencial de un solo tono, de claro a oscuro.
RAMPA = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
TINTA, TINTA_2, GRILLA, EJE, SUPERFICIE = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#ffffff"
SERIE_1, COMPETENCIA = "#257de0", "#f47230"
# Sumas y restas (puente de la comparación) y valor bajo y alto (tornado): azul y naranja,
# que se distinguen con daltonismo (lo revisa el validador de paletas: ΔE 26,6 con
# protanopia). El naranja no llega a 3:1 sobre blanco, así que cada barra lleva su valor
# escrito. El total va en el azul más oscuro de la rampa.
SUMA, RESTA, TOTAL = SERIE_1, COMPETENCIA, RAMPA[-1]
MAPA_COLOR = LinearSegmentedColormap.from_list("secuencial_azul", RAMPA)
MARCA_INICIO, MARCA_FIN = "<!-- cifras:inicio -->", "<!-- cifras:fin -->"
FIGURAS = ("demanda.png", "venta_neta.png", "validacion.png", "comparacion.png", "sensibilidad.png")
# Bloques del README: el titular (lo primero que se lee), el principal (la recomendación en detalle) y uno
# por sección con cifras.
BLOQUES = (
    "titular",
    "",
    "ingles",
    "datos",
    "cobertura",
    "linea-base",
    "validacion",
    "sensibilidad",
    "incertidumbre",
    "aperturas",
    "explicacion",
    "verdad",
    "tecnicas",
)
RUMBOS_EN = {
    "norte": "north",
    "noreste": "north-east",
    "este": "east",
    "sureste": "south-east",
    "sur": "south",
    "suroeste": "south-west",
    "oeste": "west",
    "noroeste": "north-west",
}

plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.size": 9,
        "axes.edgecolor": EJE,
        "axes.labelcolor": TINTA_2,
        "axes.titlecolor": TINTA,
        "xtick.color": TINTA_2,
        "ytick.color": TINTA_2,
        "figure.facecolor": SUPERFICIE,
        "axes.facecolor": SUPERFICIE,
        "savefig.facecolor": SUPERFICIE,
    }
)


def _mapa_base(
    res: Resultado, valores: NDArray[np.float64], titulo: str, subtitulo: str
) -> tuple[Figure, Axes, Normalize]:
    figura = plt.figure(figsize=(7.2, 8.0), dpi=150)
    eje = figura.add_axes((0.02, 0.13, 0.96, 0.73))
    norma = Normalize(vmin=0.0, vmax=float(np.percentile(valores, 99)))
    poligonos = [contorno(c) for c in res.grilla.celdas]
    hexagonos = PolyCollection(
        poligonos, facecolors=MAPA_COLOR(norma(valores)), edgecolors=SUPERFICIE, linewidths=0.35, zorder=1
    )
    eje.add_collection(hexagonos)
    eje.set_aspect(1 / math.cos(math.radians(res.params.centro[0])))
    eje.autoscale_view()
    eje.set_autoscale_on(False)  # lo que se agregue después (vías) no mueve el encuadre
    eje.set_axis_off()
    figura.text(0.03, 0.962, titulo, fontsize=13, color=TINTA, weight="bold")
    figura.text(0.03, 0.935, subtitulo, fontsize=9, color=TINTA_2)
    figura.text(0.03, 0.03, aviso(res), fontsize=7, color=TINTA_2, wrap=True)
    return figura, eje, norma


def _vias(eje: Axes, vias: list[Via]) -> None:
    """Troncales y primarias como contexto: líneas del color de la superficie sobre los hexágonos."""
    for clase, ancho in (("primary", 0.45), ("trunk", 0.8)):
        lineas = [via.puntos for via in vias if via.clase == clase]
        eje.add_collection(
            LineCollection(lineas, colors=SUPERFICIE, linewidths=ancho, alpha=0.8, zorder=2), autolim=False
        )


def _leyenda(figura: Figure, entradas: list[Line2D]) -> None:
    """Leyenda en una fila, debajo del subtítulo: no tapa el mapa."""
    figura.legend(
        handles=entradas,
        loc="upper left",
        bbox_to_anchor=(0.025, 0.925),
        ncol=len(entradas),
        frameon=False,
        fontsize=8,
        labelcolor=TINTA,
        handletextpad=0.4,
        columnspacing=1.4,
    )


def _escala(eje: Axes, res: Resultado, km: float = 5.0) -> None:
    """Barra de escala de ``km`` en la esquina inferior izquierda."""
    x0, x1 = eje.get_xlim()
    y0, y1 = eje.get_ylim()
    grados = km / (111.32 * math.cos(math.radians(res.params.centro[0])))
    x, y = x0 + 0.03 * (x1 - x0), y0 + 0.03 * (y1 - y0)
    eje.plot([x, x + grados], [y, y], color=TINTA, linewidth=2, solid_capstyle="butt", zorder=5)
    eje.text(x + grados / 2, y + 0.012 * (y1 - y0), f"{decimal(km, 0)} km", ha="center", fontsize=8, color=TINTA)


def _barra(figura: Figure, norma: Normalize, etiqueta: str, escala: float, decimales: int) -> None:
    """Barra de color horizontal abajo a la derecha, con la etiqueta encima."""
    eje = figura.add_axes((0.56, 0.095, 0.4, 0.014))
    barra = figura.colorbar(plt.cm.ScalarMappable(norm=norma, cmap=MAPA_COLOR), cax=eje, orientation="horizontal")
    barra.outline.set_visible(False)
    barra.ax.tick_params(length=0, labelsize=7.5, colors=TINTA_2)
    barra.ax.xaxis.set_major_locator(MaxNLocator(5))
    barra.ax.xaxis.set_major_formatter(
        FuncFormatter(lambda v, _: miles(v / escala) if decimales == 0 else decimal(v / escala, decimales))
    )
    barra.ax.xaxis.set_label_position("top")
    barra.set_label(etiqueta, fontsize=8, color=TINTA_2, labelpad=4)


def _marcas_propias(eje: Axes, res: Resultado) -> None:
    g, t = res.grilla, res.tiendas
    eje.scatter(g.lon[t.propias], g.lat[t.propias], s=46, c=SUPERFICIE, edgecolors=TINTA, linewidths=1.6, zorder=6)


def figura_demanda(res: Resultado, vias: list[Via], ruta: Path) -> None:
    demanda = res.poblacion.demanda
    figura, eje, norma = _mapa_base(
        res,
        demanda,
        "Dónde está el gasto",
        f"Gasto mensual en la categoría por hexágono H3 ({millones(float(demanda.sum()))} en total)",
    )
    _vias(eje, vias)
    g, t = res.grilla, res.tiendas
    eje.scatter(
        g.lon[t.competencia],
        g.lat[t.competencia],
        s=26,
        marker="^",
        c=COMPETENCIA,
        edgecolors=SUPERFICIE,
        linewidths=1.0,
        zorder=5,
    )
    _marcas_propias(eje, res)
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
            label=f"Tiendas propias ({len(t.propias)})",
        ),
        Line2D(
            [],
            [],
            marker="^",
            ls="",
            markersize=7,
            markerfacecolor=COMPETENCIA,
            markeredgecolor=SUPERFICIE,
            label=f"Competencia ({len(t.competencia)})",
        ),
        Line2D(
            [],
            [],
            color=SUPERFICIE,
            lw=1.2,
            path_effects=[patheffects.withStroke(linewidth=2.6, foreground=RAMPA[3])],
            label="Avenidas troncales y primarias (OSM)",
        ),
    ]
    _leyenda(figura, leyenda)
    _barra(figura, norma, "Miles de Bs al mes por hexágono", escala=1e3, decimales=0)
    figura.savefig(ruta)
    plt.close(figura)


def figura_venta_neta(res: Resultado, ruta: Path) -> None:
    neta = res.evaluacion.neta
    figura, eje, norma = _mapa_base(
        res,
        neta,
        "Dónde conviene abrir",
        "Venta neta de un local nuevo en cada hexágono: lo que vende menos lo que le quita a tus tiendas",
    )
    g = res.grilla
    _marcas_propias(eje, res)
    for puesto, k in enumerate(res.mejores_margen, start=1):
        anillo = np.array(contorno(g.celdas[k]))
        eje.plot(anillo[:, 0], anillo[:, 1], color=SUPERFICIE, linewidth=2.2, zorder=7)
        eje.plot(anillo[:, 0], anillo[:, 1], color=TINTA, linewidth=0.9, zorder=8)
        eje.annotate(
            str(puesto),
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
            label=f"{len(res.mejores_margen)} mejores sitios por margen "
            f"(separados ≥ {decimal(res.params.separacion_ranking_km)} km)",
        ),
    ]
    _leyenda(figura, leyenda)
    _barra(figura, norma, "Venta neta, millones de Bs al mes", escala=1e6, decimales=1)
    figura.savefig(ruta)
    plt.close(figura)


def figura_validacion(res: Resultado, ruta: Path) -> None:
    v = res.validacion
    real = v.observada / 1e6
    tope = float(max(real.max(), *(p.max() / 1e6 for p in v.predicciones.values()))) * 1.08
    piso = float(min(real.min(), *(p.min() / 1e6 for p in v.predicciones.values()))) * 0.92
    figura, ejes = plt.subplots(1, len(MODELOS), figsize=(10.5, 4.0), dpi=150, sharex=True, sharey=True)
    figura.subplots_adjust(left=0.07, right=0.98, top=0.76, bottom=0.23, wspace=0.12)
    linea = np.array([piso, tope])
    for eje, modelo in zip(ejes, MODELOS, strict=True):
        pred = v.predicciones[modelo] / 1e6
        eje.fill_between(linea, linea * 0.9, linea * 1.1, color=GRILLA, alpha=0.7, linewidth=0, zorder=0)
        eje.plot(linea, linea, color=EJE, linewidth=1, zorder=1)
        eje.scatter(real, pred, s=34, c=SERIE_1, edgecolors=SUPERFICIE, linewidths=1.2, zorder=3)
        m = v.metricas[modelo]
        marca = "  ← elegido" if modelo == v.elegido else ""
        eje.set_title(f"{NOMBRE_MODELO[modelo]}{marca}", fontsize=9.5, loc="left", color=TINTA, weight="bold")
        eje.text(
            0.03,
            0.94,
            f"MAPE {pct(m.mape)} · sesgo {pct(m.sesgo, signo=True)}",
            transform=eje.transAxes,
            fontsize=8.5,
            color=TINTA,
            va="top",
        )
        eje.set_xlim(piso, tope)
        eje.set_ylim(piso, tope)
        eje.set_aspect("equal")
        eje.grid(color=GRILLA, linewidth=0.6)
        eje.set_axisbelow(True)
        for lado in ("top", "right"):
            eje.spines[lado].set_visible(False)
        eje.set_xlabel("Venta observada (Bs millones al mes)")
        formato = FuncFormatter(lambda x, _: decimal(x, 1))
        eje.xaxis.set_major_formatter(formato)
        eje.yaxis.set_major_formatter(formato)
    ejes[0].set_ylabel("Venta predicha sin ver la tienda")
    figura.text(
        0.07,
        0.94,
        "¿Cuánto se equivoca cada modelo con una tienda que no vio?",
        fontsize=12,
        color=TINTA,
        weight="bold",
    )
    figura.text(
        0.07,
        0.875,
        f"Validación dejando una tienda fuera: {len(real)} tiendas propias, {len(real)} entrenamientos por modelo. "
        "Banda gris: ±10 %.",
        fontsize=8.5,
        color=TINTA_2,
    )
    _texto_abajo(figura, aviso(res))
    figura.savefig(ruta)
    plt.close(figura)


def _texto_abajo(figura: Figure, *avisos: str, x: float = 0.07) -> None:
    """Avisos al pie de una figura, partidos para que entren en su ancho (no se cortan a la derecha)."""
    ancho = round(16 * figura.get_figwidth() * (1 - x - 0.02))  # caracteres por línea a 7 puntos
    lineas = [linea for texto in avisos for linea in textwrap.wrap(texto, ancho)]
    alto = figura.get_figheight()
    for i, linea in enumerate(lineas):
        figura.text(x, (0.1 + 0.15 * (len(lineas) - 1 - i)) / alto, linea, fontsize=7, color=TINTA_2)


def figura_comparacion(res: Resultado, dec: Decision, ruta: Path) -> None:
    """De la venta al margen de contribución en cada sitio comparado (un puente por sitio)."""
    fichas = dec.comparacion.fichas
    figura, ejes = plt.subplots(1, len(fichas), figsize=(10.5, 5.2), dpi=150, sharey=True, squeeze=False)
    figura.subplots_adjust(left=0.07, right=0.98, top=0.74, bottom=0.33, wspace=0.10)
    etiquetas = ("Margen\nbruto", "Canibali-\nzación", "Alquiler", "Personal y\nservicios", "Margen de\ncontrib.")
    tope = max(f.margen_venta for f in fichas) / 1e3
    separacion = 0.02 * tope
    for eje, f in zip(ejes[0], fichas, strict=True):
        pasos = (f.margen_venta, -f.margen_perdido, -f.alquiler_mes, -f.costo_fijo)
        nivel = 0.0
        for i, paso in enumerate(pasos):
            inicio, fin = nivel / 1e3, (nivel + paso) / 1e3
            color = SUMA if paso >= 0 else RESTA
            eje.bar(i, fin - inicio, bottom=inicio, width=0.64, color=color, edgecolor=SUPERFICIE, linewidth=1.0)
            if paso >= 0:
                eje.text(
                    i, fin + separacion, f"+{miles(paso / 1e3)}", ha="center", va="bottom", fontsize=8, color=TINTA
                )
            else:
                eje.text(i, fin - separacion, f"−{miles(-paso / 1e3)}", ha="center", va="top", fontsize=8, color=TINTA)
            eje.plot([i + 0.32, i + 0.68], [fin, fin], color=EJE, linewidth=0.8, zorder=0)
            nivel += paso
        eje.bar(len(pasos), nivel / 1e3, width=0.64, color=TOTAL, edgecolor=SUPERFICIE, linewidth=1.0)
        eje.text(
            len(pasos),
            nivel / 1e3 + separacion,
            miles(nivel / 1e3),
            ha="center",
            va="bottom",
            fontsize=8.5,
            color=TINTA,
            weight="bold",
        )
        eje.axhline(0, color=EJE, linewidth=0.8)
        eje.set_xticks(range(len(etiquetas)), etiquetas, fontsize=7.5)
        eje.set_xlim(-0.55, len(etiquetas) - 0.45)
        eje.tick_params(axis="x", length=0)
        eje.grid(axis="y", color=GRILLA, linewidth=0.6)
        eje.set_axisbelow(True)
        for lado in ("top", "right"):
            eje.spines[lado].set_visible(False)
        eje.set_title(f"Sitio {f.puesto} · {f.zona}", fontsize=9, loc="left", color=TINTA, weight="bold")
        eje.text(
            0.0,
            -0.2,
            f"Alquiler: Bs {decimal(f.alquiler_m2, 0)} por m² al mes\n"
            f"Competidores a 1 km: {f.competidores_1km}\n"
            f"Tienda propia más cercana: {decimal(f.propia_km)} km\n"
            f"Vía troncal a 1 km o menos: {decimal(f.troncal_km)} km",
            transform=eje.transAxes,
            va="top",
            fontsize=7.5,
            color=TINTA_2,
            linespacing=1.5,
        )
    ejes[0][0].set_ylabel("Miles de Bs al mes")
    ejes[0][0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: miles(v)))
    ejes[0][0].set_ylim(0, tope * 1.1)
    primero, segundo = fichas[0], fichas[1]
    figura.text(
        0.07,
        0.94,
        f"Según el modelo, el sitio 1 deja {bs(primero.margen - segundo.margen)} más al mes que el sitio 2",
        fontsize=12,
        color=TINTA,
        weight="bold",
    )
    c = res.costos
    figura.text(
        0.07,
        0.895,
        "Del margen bruto de la venta nueva al margen de contribución de abrir en cada sitio, en miles de Bs al mes.",
        fontsize=8.5,
        color=TINTA_2,
    )
    figura.text(
        0.07,
        0.862,
        f"Supuestos: local de {miles(c.local_m2)} m², margen bruto de {pct(c.margen_bruto, 0)} y "
        f"{bs(c.costo_fijo)} al mes de personal y servicios.",
        fontsize=8.5,
        color=TINTA_2,
    )
    leyenda = [
        Patch(facecolor=SUMA, label="Suma"),
        Patch(facecolor=RESTA, label="Resta"),
        Patch(facecolor=TOTAL, label="Margen de contribución"),
    ]
    figura.legend(
        handles=leyenda,
        loc="upper left",
        bbox_to_anchor=(0.065, 0.845),
        ncol=3,
        frameon=False,
        fontsize=8,
        labelcolor=TINTA,
        handlelength=1.0,
        columnspacing=1.4,
    )
    _texto_abajo(figura, aviso(res), AVISO_COSTOS)
    figura.savefig(ruta)
    plt.close(figura)


def _extremos(dec: Decision) -> list[tuple[str, Escenario, Escenario, Escenario]]:
    """Por supuesto: (factor, valor bajo, caso base, valor alto)."""
    salida = []
    for factor in FACTORES:
        escenarios = dec.sensibilidad.de(factor)
        salida.append((factor, escenarios[0], escenarios[len(escenarios) // 2], escenarios[-1]))
    return salida


NOMBRE_CORTO = {"alquiler": "el alquiler", "demanda": "el gasto en la categoría", "exponente": "el exponente de Huff"}


def _numero(valor: float) -> str:
    """Hasta dos decimales, sin ceros de más: 1,5; 1,75; 2."""
    return decimal(valor, 2).rstrip("0").rstrip(",")


def _valor(e: Escenario) -> str:
    """El valor de un supuesto en palabras cortas: «×0,70» o «1,5» (el exponente)."""
    return _numero(e.valor) if e.factor == "exponente" else f"×{decimal(e.valor, 2)}"


def _rotulo_factor(factor: str, bajo: Escenario, alto: Escenario) -> str:
    nombres = {"alquiler": "Alquiler", "demanda": "Gasto en la categoría", "exponente": "Exponente de distancia"}
    return f"{nombres[factor]}\n{_valor(bajo)} a {_valor(alto)}"


def figura_sensibilidad(res: Resultado, dec: Decision, ruta: Path) -> None:
    """Tornado: margen del sitio 1 y su ventaja sobre el sitio 2 con cada supuesto movido."""
    filas = _extremos(dec)
    filas.sort(key=lambda f: abs(f[3].margen_sitios[0] - f[1].margen_sitios[0]))  # el mayor arriba
    medidas: list[tuple[str, Callable[[Escenario], float]]] = [
        ("Margen de contribución del sitio 1", lambda e: e.margen_sitios[0]),
        ("Ventaja del sitio 1 sobre el sitio 2", lambda e: e.margen_sitios[0] - e.margen_sitios[1]),
    ]
    figura, ejes = plt.subplots(1, 2, figsize=(10.5, 4.4), dpi=150, sharey=True)
    figura.subplots_adjust(left=0.17, right=0.97, top=0.72, bottom=0.25, wspace=0.12)
    for eje, (titulo, medida) in zip(ejes, medidas, strict=True):
        base = medida(filas[0][2]) / 1e3
        valores = [medida(e) / 1e3 for _, bajo, _, alto in filas for e in (bajo, alto)]
        izquierda, derecha = min([*valores, base]), max([*valores, base])
        if "Ventaja" in titulo:
            izquierda = min(izquierda, 0.0)
        margen_x = 0.32 * (derecha - izquierda)
        for y, (_, bajo, _, alto) in enumerate(filas):
            for e, color in ((bajo, SUMA), (alto, RESTA)):
                v = medida(e) / 1e3
                eje.barh(y, v - base, left=base, height=0.52, color=color, edgecolor=SUPERFICIE, linewidth=1.0)
                derecha_de_base = v >= base
                eje.text(
                    v + (0.015 if derecha_de_base else -0.015) * (derecha - izquierda + 2 * margen_x),
                    y,
                    f"{_valor(e)}: {miles(v)}",
                    ha="left" if derecha_de_base else "right",
                    va="center",
                    fontsize=7.5,
                    color=TINTA,
                )
        eje.axvline(base, color=TINTA, linewidth=1.0)
        eje.text(
            base,
            len(filas) - 0.45,
            f"caso base: {miles(base)}",
            ha="center",
            fontsize=7.5,
            color=TINTA,
            bbox={"boxstyle": "round,pad=0.2", "fc": SUPERFICIE, "ec": "none"},
        )
        if "Ventaja" in titulo:
            eje.axvline(0, color=TINTA_2, linewidth=1.0, linestyle=(0, (3, 2)))
            eje.text(
                0,
                -0.75,
                " por debajo de 0 gana el sitio 2",
                ha="left",
                fontsize=7.5,
                color=TINTA_2,
                bbox={"boxstyle": "round,pad=0.2", "fc": SUPERFICIE, "ec": "none"},
            )
        eje.set_xlim(izquierda - margen_x, derecha + margen_x)
        eje.set_ylim(-0.9, len(filas) - 0.2)
        eje.set_yticks(range(len(filas)), [_rotulo_factor(f, bajo, alto) for f, bajo, _, alto in filas])
        eje.tick_params(axis="y", length=0, labelsize=8.5, colors=TINTA)
        eje.xaxis.set_major_formatter(FuncFormatter(lambda v, _: miles(v).replace("-", "−")))
        eje.set_xlabel("Miles de Bs al mes")
        eje.grid(axis="x", color=GRILLA, linewidth=0.6)
        eje.set_axisbelow(True)
        for lado in ("top", "right", "left"):
            eje.spines[lado].set_visible(False)
        eje.set_title(titulo, fontsize=9.5, loc="left", color=TINTA, weight="bold")
    total = len(dec.sensibilidad.escenarios)
    cambios = sum(e.cambia for e in dec.sensibilidad.escenarios)
    titulo = (
        "Dentro del modelo, el sitio 1 gana con cada supuesto movido"
        if cambios == 0
        else f"El ganador cambia en {cambios} de {total} escenarios"
    )
    figura.text(0.03, 0.94, titulo, fontsize=12, color=TINTA, weight="bold")
    figura.text(
        0.03,
        0.885,
        "Un supuesto a la vez: alquiler de todos los locales, gasto en la categoría de toda la ciudad y "
        "exponente de distancia de Huff.",
        fontsize=8.5,
        color=TINTA_2,
    )
    leyenda = [Patch(facecolor=SUMA, label="Valor bajo del supuesto"), Patch(facecolor=RESTA, label="Valor alto")]
    figura.legend(
        handles=leyenda,
        loc="upper left",
        bbox_to_anchor=(0.025, 0.87),
        ncol=2,
        frameon=False,
        fontsize=8,
        labelcolor=TINTA,
        handlelength=1.0,
        columnspacing=1.4,
    )
    _texto_abajo(figura, aviso(res), AVISO_COSTOS, x=0.03)
    figura.savefig(ruta)
    plt.close(figura)


def escribir_figuras(res: Resultado, vias: list[Via], directorio: Path, dec: Decision) -> list[Path]:
    directorio.mkdir(parents=True, exist_ok=True)
    rutas = [directorio / nombre for nombre in FIGURAS]
    figura_demanda(res, vias, rutas[0])
    figura_venta_neta(res, rutas[1])
    figura_validacion(res, rutas[2])
    figura_comparacion(res, dec, rutas[3])
    figura_sensibilidad(res, dec, rutas[4])
    from geomodelo.figuras_analisis import escribir_figuras_analisis  # importa este módulo: va aquí adentro

    return rutas + escribir_figuras_analisis(res, dec, directorio)


# --------------------------------------------------------------------------- #
# Texto
# --------------------------------------------------------------------------- #


def _fila(*celdas: str) -> str:
    return "| " + " | ".join(celdas) + " |"


def tabla_validacion(res: Resultado) -> str:
    v = res.validacion
    filas = [
        "| Modelo | MAPE | Sesgo (error medio) | Error absoluto medio | Tiendas con error > 20 % |",
        "|---|---:|---:|---:|---:|",
    ]
    for m in MODELOS:
        met = v.metricas[m]
        nombre = f"**{NOMBRE_MODELO[m]}** (elegido)" if m == v.elegido else NOMBRE_MODELO[m]
        grandes = int((np.abs(v.predicciones[m] / v.observada - 1) > 0.20).sum())
        filas.append(
            f"| {nombre} | {pct(met.mape)} | {pct(met.sesgo, signo=True)} | {bs(met.mae_bs)} al mes "
            f"| {grandes} de {len(v.observada)} |"
        )
    return "\n".join(filas)


def tabla_mejores(res: Resultado) -> str:
    """El ranking principal, por margen; la venta neta y su puesto van como columnas."""
    g, e, c = res.grilla, res.evaluacion, res.costos
    margen = res.margen
    filas = [
        "| # | Zona | Venta nueva | Canibalización | Venta neta | Alquiler por m² | Margen de contribución "
        "| Puesto por venta neta | Competidores a 1 km |",
        "|---:|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for puesto, k in enumerate(res.mejores_margen, start=1):
        lugar = zona(float(g.lat[k]), float(g.lon[k]), res.params.centro)
        por_neta = str(res.mejores.index(k) + 1) if k in res.mejores else "—"
        filas.append(
            f"| {puesto} | {lugar} | {bs(e.venta[k])} | {bs(e.canibalizacion[k])} | {bs(e.neta[k])} | "
            f"Bs {decimal(float(c.alquiler_m2[k]), 0)} | **{bs(margen[k])}** | {por_neta} | {int(e.competidores[k])} |"
        )
    return "\n".join(filas)


def _columnas(fichas: tuple[Ficha, ...] | list[Ficha], filas: list[tuple[str, Callable[[Ficha], str]]]) -> list[str]:
    return [_fila(nombre, *(dato(f) for f in fichas)) for nombre, dato in filas]


FILAS_SITIO: list[tuple[str, Callable[[Ficha], str]]] = [
    ("Zona", lambda f: f.zona),
    ("Venta nueva", lambda f: bs(f.venta)),
    ("Canibalización (a las tiendas propias)", lambda f: f"−{bs(f.canibalizacion)}"),
    ("Venta neta", lambda f: bs(f.neta)),
    ("Alquiler por m²", lambda f: f"Bs {decimal(f.alquiler_m2, 0)}"),
    ("Alquiler del local", lambda f: bs(f.alquiler_mes)),
    ("**Margen de contribución**", lambda f: f"**{bs(f.margen)}**"),
    ("Competidores a 1 km", lambda f: str(f.competidores_1km)),
    ("Tienda propia más cercana", lambda f: f"{decimal(f.propia_km)} km"),
    ("Vía troncal a 1 km o menos", lambda f: f"{decimal(f.troncal_km)} km"),
]


def tabla_comparacion(dec: Decision) -> str:
    fichas = dec.comparacion.fichas
    cabecera = [
        _fila("", *(f"Sitio {f.puesto}" for f in fichas)),
        "|---|" + "---:|" * len(fichas),
    ]
    extra: list[tuple[str, Callable[[Ficha], str]]] = [
        ("Puesto por venta neta", lambda f: str(f.puesto_neta) if f.puesto_neta else "—")
    ]
    return "\n".join(cabecera + _columnas(fichas, FILAS_SITIO + extra))


def bloque_recomendacion(res: Resultado, dec: Decision) -> str:
    """La recomendación en detalle: el sitio que elige el modelo, por qué, qué la cambiaría y cuánto creerle."""
    c, comp, base = res.costos, dec.comparacion, dec.linea_base
    uno = comp.fichas[0]
    regla = (
        f" Según el modelo (cifra estimada), con la regla simple se dejarían de ganar {bs(base.perdida_mes)} al mes "
        "(ver «Línea base»)."
        if base is not None
        else ""
    )
    otros = [f"Al sitio {f.puesto} ({f.zona.lower()}) le saca {bs(uno.margen - f.margen)}." for f in comp.fichas[2:]]
    estimadas = " Todas son cifras estimadas por el modelo." if dec.analisis is not None else ""
    lineas = [
        f"Semilla {res.params.semilla}. Montos en **Bs al mes** (horizonte mensual, con el local ya maduro); "
        f"alquiler en Bs por m² al mes. **{_origen_corto(res)}**",
        "",
        f"**El sitio que elige el modelo: sitio 1, {uno.zona.lower()}** (hexágono H3 `{uno.h3}`). Margen de "
        f"contribución estimado de **{bs(uno.margen)} al mes**: venta neta de {bs(uno.neta)} × "
        f"{pct(c.margen_bruto, 0)} de margen bruto, menos {bs(uno.alquiler_mes)} de alquiler (Bs "
        f"{decimal(uno.alquiler_m2, 0)} por m² × {miles(c.local_m2)} m²) y {bs(c.costo_fijo)} de personal y "
        f"servicios.{regla}",
        "",
        f"**Por qué gana en el modelo.** {comp.por_que} {' '.join(otros)}".rstrip() + estimadas,
        "",
        f"**Qué dato de campo cambiaría la decisión.** {dato_campo(res, dec)}",
        "",
        *(linea for parrafo in parrafos_recomendacion(res, dec) for linea in (parrafo, "")),
        f"**Los {len(comp.fichas)} mejores sitios por margen estimado, lado a lado:**",
        "",
        tabla_comparacion(dec),
        "",
        f"**Los {len(res.mejores_margen)} mejores sitios por margen estimado** (separados al menos "
        f"{decimal(res.params.separacion_ranking_km)} km, sin celdas que ya tienen tienda; la columna «puesto por "
        "venta neta» es el ranking sin costos):",
        "",
        tabla_mejores(res),
    ]
    return "\n".join(lineas)


def _origen_corto(res: Resultado) -> str:
    if res.params.poblacion == "censo":
        return (
            "Población e índice de ingreso del Censo 2024 (INE); tiendas, ventas y alquiler simulados; gasto por "
            "persona, local tipo, margen bruto y costo fijo, supuestos."
        )
    return "Población, tiendas, ventas y alquiler simulados; local tipo, margen bruto y costo fijo, supuestos."


def _origen_ingles(res: Resultado) -> str:
    if res.params.poblacion == "censo":
        return "2024 census population and income index, simulated stores, sales and rent"
    return "simulated demand, sales and rent"


def _filas_poblacion(res: Resultado) -> list[str]:
    p = res.poblacion
    if res.censo is None:
        return [
            f"| Habitantes | {miles(float(p.poblacion.sum()))} | **Simulado** |",
            f"| Gasto mensual en la categoría | {millones(float(p.demanda.sum()))} | **Simulado** |",
        ]
    con_gente = int((p.poblacion > 0).sum())
    return [
        f"| Habitantes en la grilla | {miles(float(p.poblacion.sum()))} en {miles(con_gente)} hexágonos (de "
        f"{miles(res.censo.total)} en el área metropolitana) | **Real.** Censo 2024 del INE por hexágono "
        "([censo-h3-bolivia](https://github.com/nicolas-miranda-b/censo-h3-bolivia)) |",
        "| Índice de ingreso del barrio (1 a 5) | percentil de población del nivel socioeconómico del censo "
        "| **Real**, relativo (no es un ingreso en Bs) |",
        f"| Gasto mensual en la categoría | {millones(float(p.demanda.sum()))} (Bs "
        f"{decimal(float(p.gasto_pc.min()), 0)} a {decimal(float(p.gasto_pc.max()), 0)} por persona según el "
        "índice) | **Supuesto** sobre población real |",
    ]


def bloque_datos(res: Resultado) -> str:
    """Qué es real, qué es simulado, qué es supuesto y qué es escenario, con las cifras."""
    g, v, c = res.grilla, res.validacion, res.costos
    s, sc = res.params.sensibilidad, res.params.costos
    via = res.resumen_vias
    km_total = sum(via["km_por_clase"].values())
    libres = [k for k in range(len(g)) if k not in res.ocupadas]
    positivos = sum(1 for k in libres if res.margen[k] > 0)
    exponente = res.params.exponente_distancia
    lineas = [
        "| Pieza | Cifra | Origen |",
        "|---|---|---|",
        f"| Red vial: avenidas y calles principales | {miles(via['vias'])} vías, {decimal(km_total, 0)} km "
        "| **Real.** OpenStreetMap, ODbL |",
        f"| Hexágonos H3 de resolución {res.params.resolucion} ({decimal(g.area_km2, 2)} km² cada uno) "
        f"| {miles(len(g))} | **Real**, calculado de la red vial |",
        *_filas_poblacion(res),
        f"| Tiendas propias y de la competencia | {len(res.tiendas.propias)} y {len(res.tiendas.competencia)} "
        "| **Simulado** |",
        f"| Venta observada de las tiendas propias | {millones(float(v.observada.sum()))} al mes | **Simulado** |",
        f"| Alquiler de un local | Bs {decimal(float(c.alquiler_m2.min()), 0)} a "
        f"{decimal(float(c.alquiler_m2.max()), 0)} por m² al mes (mediana Bs "
        f"{decimal(float(np.median(c.alquiler_m2)), 0)}) | **Simulado** sobre supuestos |",
        f"| Local tipo | {miles(sc.local_m2)} m² | **Supuesto** |",
        f"| Margen bruto de la categoría | {pct(sc.margen_bruto, 0)} de la venta | **Supuesto** |",
        f"| Personal y servicios del local | {bs(sc.costo_fijo_bs_mes)} al mes | **Supuesto** |",
        f"| Alquiler de todos los locales | ×{decimal(1 - s.alquiler, 1)} a ×{decimal(1 + s.alquiler, 1)} "
        "| **Escenario** (sensibilidad) |",
        f"| Gasto en la categoría de toda la ciudad | ×{decimal(1 - s.demanda, 1)} a ×{decimal(1 + s.demanda, 1)} "
        "| **Escenario** (sensibilidad) |",
        f"| Exponente de distancia de Huff | {_numero(exponente * (1 - s.exponente))} a "
        f"{_numero(exponente * (1 + s.exponente))} (base {_numero(exponente)}) | **Escenario** (sensibilidad) |",
        "",
        f"Con esos supuestos, {miles(positivos)} de los {miles(len(libres))} hexágonos libres dejarían un margen "
        "de contribución positivo.",
    ]
    return "\n".join(lineas)


def _medida_cota(res: Resultado, margen: NDArray[np.float64], mejores: tuple[int, ...]) -> str:
    """Qué pasa con los sitios comparados y con el margen del sitio 1 en una medida de la cota."""
    n, sitio = res.params.n_comparar, res.mejores_margen[0]
    cambio = cambio_margen(res, margen)
    sitios = (
        f"los {n} mejores sitios son los mismos y en el mismo orden"
        if mismos_sitios(res, mejores)
        else f"**cambian los {n} mejores sitios**"
    )
    if round(float(margen[sitio])) == round(float(res.margen[sitio])):
        return f"{sitios}, y el margen del sitio 1 no cambia ({bs(float(res.margen[sitio]))})"
    return (
        f"{sitios}, y el margen del sitio 1 pasa de {bs(float(res.margen[sitio]))} a {bs(float(margen[sitio]))} "
        f"({pct(cambio, 1, signo=True)})"
    )


def _texto_cota(res: Resultado, cob: Cobertura, cota: Cota) -> list[str]:
    n_sin_dato = len(cob.sin_dato)
    total = float(res.poblacion.poblacion.sum())
    lejos = (
        cob.distancia_mejores_km is not None and cob.distancia_mejores_km > res.params.alcance_km
    )  # ningún sitio del ranking alcanza a un hexágono sin dato
    alcance = (
        " El hexágono sin dato más cercano a un sitio del ranking está a "
        f"{decimal(cob.distancia_mejores_km or 0.0)} km, fuera del alcance de {_numero(res.params.alcance_km)} km "
        "de Huff: su gente no le compra a ninguno."
        if lejos
        else ""
    )
    sitio = res.mejores_margen[0]
    fijo_igual = round(float(cota.margen[sitio])) == round(float(res.margen[sitio]))
    rehecho_igual = round(float(cota.margen_rehecho[sitio])) == round(float(res.margen[sitio]))
    reentrena = (
        " Como con el modelo fijo no cambia, lo que se mueve aquí no es la demanda del sitio 1 sino el modelo de "
        f"ventas, que se reentrena con las ventas simuladas de las {len(res.tiendas.propias)} tiendas."
        if fijo_igual and not rehecho_igual
        else ""
    )
    return [
        f"**Cota.** Con las {miles(cota.por_celda)} personas en *cada uno* de los {n_sin_dato} "
        f"({miles(cota.poblacion)} en total: {pct(cota.poblacion / total)} de la grilla, y {n_sin_dato} veces toda "
        "la gente sin ubicar del área):",
        "",
        f"- **con el modelo de ventas fijo** (se rehace Huff con esa demanda, como en la sensibilidad), "
        f"{_medida_cota(res, cota.margen, cota.mejores)}.{alcance}",
        f"- **rehaciendo todo** (las ventas simuladas de las tiendas y el modelo de ventas, con esa población), "
        f"{_medida_cota(res, cota.margen_rehecho, cota.mejores_rehecho)}.{reentrena}",
    ]


def bloque_cobertura(res: Resultado, dec: Decision) -> str:
    """Estado de cada hexágono en el censo y cuánto puede pesar lo que el INE no publica."""
    cob = dec.cobertura
    if cob is None:
        return "La población de esta corrida es simulada: no hay cobertura del censo que informar."
    conteo, n_sin_dato = cob.conteo, len(cob.sin_dato)
    habitantes = {estado: miles(cob.poblacion[estado]) for estado in ESTADOS}
    habitantes[SIN_DATO] = "0 (tienen gente; no se sabe cuánta)"
    habitantes[SIN_MANZANOS] = "0 (el censo no les asigna a nadie)"
    lineas = [
        _fila("Estado del hexágono en el censo", "`cobertura_censo`", "Hexágonos", "Habitantes en el modelo"),
        "|---|---|---:|---:|",
        *(_fila(NOMBRE_ESTADO[estado], f"`{estado}`", miles(conteo[estado]), habitantes[estado]) for estado in ESTADOS),
        "",
    ]
    if n_sin_dato == 0:
        return "\n".join([*lineas, "Ningún hexágono de la grilla está sin dato: no hay nada que acotar."])
    por_hexagono = cob.sin_ubicar / cob.celdas_sin_dato_area if cob.celdas_sin_dato_area else 0.0
    lineas += [
        f"Los {n_sin_dato} hexágonos sin dato entran al modelo con 0 habitantes, y eso subestima su demanda. Lo "
        "que hay ahí no se reconstruye: lo único que se sabe, y es público, es que en los seis municipios el censo no "
        f"ubica por hexágono a **{miles(cob.sin_ubicar)} personas**, repartidas en {miles(cob.celdas_sin_dato_area)} "
        f"hexágonos sin dato (unas {decimal(por_hexagono, 0)} por hexágono). Ninguno puede tener más que esas "
        f"{miles(cob.sin_ubicar)}.",
        "",
    ]
    cota = cob.cota
    if cota is not None:
        lineas += [*_texto_cota(res, cob, cota), ""]
    libres_sin_dato = sum(1 for k in cob.libres if cob.estados[k] == SIN_DATO)
    en_ranking = sum(1 for k in res.mejores_margen if cob.estados[k] == SIN_DATO)
    mejor = cob.mejor_sin_dato()
    puesto = ""
    if mejor is not None and cota is not None:
        puesto = (
            f" El mejor hexágono sin dato está en el puesto {miles(mejor)} por margen; con la cota subiría al "
            f"{miles(cob.mejor_sin_dato(cota.margen) or 0)}."
        )
    lineas.append(
        f"De los {miles(len(cob.libres))} hexágonos libres, {libres_sin_dato} son hexágonos sin dato y otros "
        f"{cob.libres_cerca} tienen uno a {_numero(RADIO_CERCA_KM)} km o menos; "
        + (
            f"ninguno está entre los {len(res.mejores_margen)} del ranking."
            if en_ranking == 0
            else f"**{en_ranking} de los {len(res.mejores_margen)} del ranking son hexágonos sin dato.**"
        )
        + puesto
    )
    return "\n".join(lineas)


def bloque_linea_base(res: Resultado, dec: Decision) -> str:
    base, regla, gasto = dec.linea_base, dec.ficha_regla, dec.ficha_regla_gasto
    if base is None or regla is None or gasto is None:
        return "Ningún hexágono libre cumple la regla simple con esta semilla."
    modelo = dec.comparacion.fichas[0]
    filas: list[tuple[str, Callable[[Ficha], str]]] = [
        ("Zona", lambda f: f.zona),
        (f"Habitantes a {decimal(base.radio_poblacion_km)} km", lambda f: miles(f.poblacion_cerca)),
        *FILAS_SITIO[1:],
    ]
    regla_texto = texto_regla(base)
    verdad = linea_base_verdad(dec)
    lineas = [
        f"La regla simple: **{regla_texto}**. X = {decimal(base.distancia_minima_km)} km, la {CRITERIO_DISTANCIA}.",
        "",
        f"La regla de gasto por tienda: **{texto_regla_gasto(base)}**, contando las tiendas propias, las de la "
        "competencia y la nueva.",
        "",
        "Las cifras de la tabla son las que estima el modelo"
        + ("; la última fila, la verdad de la simulación." if verdad is not None else "."),
        "",
        _fila("", "Regla simple", "Regla de gasto por tienda", "Modelo (sitio 1)"),
        "|---|---:|---:|---:|",
        *_columnas([regla, gasto, modelo], filas),
        *([verdad[0]] if verdad is not None else []),
        "",
        f"**Según el modelo** (cifras estimadas), siguiendo la regla simple se dejan de ganar "
        f"**{bs(base.perdida_mes)} al mes** de margen de contribución "
        f"({pct(base.perdida_mes / modelo.margen, 0)} del margen estimado del sitio "
        f"1). El sitio de la regla queda en el **puesto {miles(base.puesto_regla)} de {miles(base.libres)}** "
        "hexágonos libres ordenados por margen estimado. "
        + por_que_gana(modelo, regla, "sitio del modelo", "sitio de la regla")
        + f" Siguiendo la de gasto por tienda se dejan de ganar {bs(base.perdida_gasto_mes)}; su sitio queda en el "
        f"puesto {miles(base.puesto_gasto)}.",
        *(["", verdad[1]] if verdad is not None else []),
    ]
    return "\n".join(lineas)


def bloque_validacion(res: Resultado) -> str:
    v = res.validacion
    huff, elegido = v.metricas["huff"], v.metricas[v.elegido]
    importancia = sorted(res.modelo.importancia().items(), key=lambda kv: -kv[1])[:3]
    texto_importancia = (
        "; lo que más pesa en el boosting: " + ", ".join(f"`{a}` ({decimal(x, 2)})" for a, x in importancia)
        if importancia
        else ""
    )
    lineas = [
        f"Validación dejando una tienda fuera ({len(v.observada)} tiendas propias, {len(v.observada)} "
        "entrenamientos por modelo). Venta mensual en Bs.",
        "",
        tabla_validacion(res),
        "",
        f"El modelo elegido, {NOMBRE_MODELO[v.elegido]}, lleva el MAPE de {pct(huff.mape)} (solo gravedad) "
        f"a {pct(elegido.mape)}{texto_importancia}.",
    ]
    return "\n".join(lineas)


def _ganador(res: Resultado, dec: Decision, e: Escenario) -> str:
    sitios = dec.sensibilidad.sitios
    if e.ganador in sitios:
        return f"Sitio {sitios.index(e.ganador) + 1}"
    g = res.grilla
    return zona(float(g.lat[e.ganador]), float(g.lon[e.ganador]), res.params.centro)


def _contra(res: Resultado, q: Quiebre) -> str:
    if not q.contra_cualquiera:
        return f"sitio {q.puesto_rival}"
    if q.rival is None:
        return "cualquier hexágono libre (ninguno)"
    if q.puesto_rival is not None:
        return f"cualquier hexágono libre (el primero es el sitio {q.puesto_rival})"
    g = res.grilla
    return f"cualquier hexágono libre ({zona(float(g.lat[q.rival]), float(g.lon[q.rival]), res.params.centro)})"


def _en_el_quiebre(q: Quiebre) -> str:
    if q.multiplicador is None or q.umbral is None:
        return "—"
    if q.factor in ("alquiler", "alquiler_sitio"):
        return f"alquiler del sitio 1: Bs {decimal(q.umbral, 0)} por m²"
    if q.factor == "venta_sitio":
        return f"venta nueva del sitio 1: {bs(q.umbral)} al mes"
    return f"gasto {pct(q.multiplicador - 1, 0, signo=True)}"


def bloque_sensibilidad(res: Resultado, dec: Decision) -> str:
    sens = dec.sensibilidad
    bajo, alto = res.params.sensibilidad.rango_quiebre
    escenarios = sens.escenarios
    cambios = [e for e in escenarios if e.cambia]
    margenes = [e.margen_sitios[0] for e in escenarios]
    extremos = _extremos(dec)
    mayor = max(extremos, key=lambda f: abs(f[3].margen_sitios[0] - f[1].margen_sitios[0]))
    ventaja_min = min(e.margen_sitios[0] - e.margen_sitios[1] for e in escenarios)
    resumen = (
        f"Moviendo un supuesto a la vez, el ganador **no cambia en ninguno de los {len(escenarios)} escenarios**."
        if not cambios
        else f"Moviendo un supuesto a la vez, el ganador **cambia en {len(cambios)} de {len(escenarios)} escenarios**."
    )
    lineas = [
        f"{resumen}{nota_sensibilidad(dec)} El margen del sitio 1 va de {bs(min(margenes))} a "
        f"{bs(max(margenes))} al mes; lo que más lo mueve es {NOMBRE_CORTO[mayor[0]]} "
        f"({_valor(mayor[1])}: {bs(mayor[1].margen_sitios[0])}; "
        f"{_valor(mayor[3])}: {bs(mayor[3].margen_sitios[0])}). Su ventaja sobre el sitio 2 no baja de "
        f"{bs(ventaja_min)} al mes.",
        "",
        "| Supuesto | Valor | Ganador | Margen del ganador | ¿Cambia? | Margen del sitio 1 "
        "| Ventaja sobre el sitio 2 |",
        "|---|---:|---|---:|:-:|---:|---:|",
    ]
    for factor in FACTORES:
        for e in sens.de(factor):
            lineas.append(
                _fila(
                    NOMBRE_FACTOR[factor],
                    _valor(e),
                    _ganador(res, dec, e),
                    bs(e.margen_ganador),
                    "**sí**" if e.cambia else "no",
                    bs(e.margen_sitios[0]),
                    bs(e.margen_sitios[0] - e.margen_sitios[1]),
                )
            )
    lineas += [
        "",
        f"**Quiebres:** con qué multiplicador otro sitio alcanza al sitio 1 (cuenta exacta: el margen es lineal "
        f"en cada uno de estos datos). Un quiebre fuera de ×{decimal(bajo, 1)} a ×{decimal(alto, 1)} se lee como "
        "«sin quiebre en un rango razonable».",
        "",
        f"| Dato que se mueve | Contra | Quiebre | En el quiebre | ¿Entre ×{decimal(bajo, 1)} y ×{decimal(alto, 1)}? |",
        "|---|---|---:|---|:-:|",
    ]
    for q in sens.quiebres:
        quiebre = (
            f"×{decimal(q.multiplicador, 2)} ({pct(q.multiplicador - 1, signo=True)})"
            if q.multiplicador is not None
            else "no se cruzan"
        )
        lineas.append(
            _fila(
                NOMBRE_FACTOR[q.factor], _contra(res, q), quiebre, _en_el_quiebre(q), "**sí**" if q.en_rango else "no"
            )
        )
    lineas += ["", f"**El quiebre más cercano.** {dato_campo(res, dec)}"]
    return "\n".join(lineas)


def _bs_en(valor: float) -> str:
    return f"Bs {round(valor):,}"


def _zona_en(texto: str) -> str:
    """«Norte, a 6,4 km del centro» -> «6.4 km north of the city centre»."""
    partes = re.fullmatch(r"(\w+), a ([\d,]+) km del centro", texto)
    if partes is None:
        return "in the city centre"
    return f"{partes.group(2).replace(',', '.')} km {RUMBOS_EN[partes.group(1).lower()]} of the city centre"


def bloque_ingles(res: Resultado, dec: Decision) -> str:
    """El resumen en inglés: lo mismo que dicen el titular y la recomendación, con las mismas cifras."""
    c, comp, sens, base = res.costos, dec.comparacion, dec.sensibilidad, dec.linea_base
    uno = comp.fichas[0]
    auditado = dec.analisis is not None  # con el modelo de ventas hay verdad de la simulación con qué medir
    cambios = sum(e.cambia for e in sens.escenarios)
    escenarios = (
        f"{'Within the model, site 1' if auditado else 'It'} stays the winner in all {len(sens.escenarios)} "
        "one-at-a-time scenarios"
        if cambios == 0
        else f"{'Within the model, the' if auditado else 'The'} winner changes in {cambios} of "
        f"{len(sens.escenarios)} one-at-a-time scenarios"
    )
    s = res.params.sensibilidad
    rangos = (
        f"(rent ±{round(100 * s.alquiler)} %, spending ±{round(100 * s.demanda)} %, Huff distance exponent "
        f"±{round(100 * s.exponente)} %)"
    )
    sitio = (
        f"site 1, {_zona_en(uno.zona)}, with {'an estimated' if auditado else 'a'} contribution margin of "
        f"**{_bs_en(uno.margen)} per month** (net sales {_bs_en(uno.neta)} × {round(100 * c.margen_bruto)} % "
        f"gross margin, minus {_bs_en(uno.alquiler_mes)} rent and {_bs_en(c.costo_fijo)} staff and utilities)"
    )
    cabeza = f"**Recommendation** (seed {res.params.semilla}; {_origen_ingles(res)}; amounts in bolivianos per month): "
    if auditado:
        lineas = [
            f"{cabeza}{RECOMENDACION_EN}. The model picks {sitio}.",
            veredicto_ingles(res, dec),
            f"{escenarios} {rangos}; these move assumptions, not the error of the sales estimate.",
        ]
    else:
        lineas = [f"{cabeza}open at {sitio}. {escenarios} {rangos}."]
    q = sens.mas_cercano()
    if q is not None and q.multiplicador is not None and q.umbral is not None:
        if q.factor == "venta_sitio":
            mape = res.validacion.metricas[res.validacion.elegido].mape
            caida = 1 - q.multiplicador
            quiebre = (
                f"The nearest tipping point: if site 1's actual new sales come in {100 * caida:.1f} % "
                f"below the estimate, site {q.puesto_rival} wins"
            )
            if auditado:
                lineas.append(f"{quiebre}. {error_ingles(res, dec, caida)}")
            else:
                lineas.append(
                    f"{quiebre}; the sales model's leave-one-store-out error is {100 * mape:.1f} % (MAPE), so the "
                    "field check that matters is the site's sales potential, not the rent."
                )
        elif q.factor == "alquiler_sitio":
            lineas.append(
                f"The nearest tipping point: if site 1's actual rent exceeds Bs {round(q.umbral)} per m² "
                f"(Bs {round(uno.alquiler_m2)} assumed), site {q.puesto_rival} wins."
            )
        else:
            lineas.append(
                f"The nearest tipping point: a city-wide {NOMBRE_EN[q.factor]} multiplier of "
                f"{q.multiplicador:.2f} makes site {q.puesto_rival} the winner."
            )
    if base is not None:
        lineas.append(
            f"A simple rule of thumb ({base.radio_poblacion_km:.1f} km catchment with the most people, no own store "
            f"closer than {base.distancia_minima_km:.1f} km) picks a site the model ranks {base.puesto_regla} of "
            f"{base.libres} and, by the model's estimate, leaves {_bs_en(base.perdida_mes)} per month on the table"
            f"{regla_ingles(dec)}."
        )
    if frase := frase_ingles(res, dec):
        lineas.append(frase)
    return " ".join(lineas)


NOMBRE_EN = {"alquiler": "rent", "demanda": "spending"}


def bloques(res: Resultado, dec: Decision) -> dict[str, str]:
    """Contenido de cada bloque del README, por nombre (el principal es ""), en el orden de ``BLOQUES``."""
    contenido = {
        "titular": bloque_titular(res, dec),
        "": bloque_recomendacion(res, dec),
        "ingles": bloque_ingles(res, dec),
        "datos": bloque_datos(res),
        "cobertura": bloque_cobertura(res, dec),
        "linea-base": bloque_linea_base(res, dec),
        "validacion": bloque_validacion(res),
        "sensibilidad": bloque_sensibilidad(res, dec),
        "incertidumbre": bloque_incertidumbre(res, dec),
        "aperturas": bloque_aperturas(res, dec),
        "explicacion": bloque_explicacion(res, dec),
        "verdad": bloque_verdad(res, dec),
        "tecnicas": bloque_tecnicas(res, dec),
    }
    return {nombre: contenido[nombre] for nombre in BLOQUES}


def marcas(nombre: str) -> tuple[str, str]:
    """Marcas de un bloque del README: ``<!-- cifras:inicio -->`` o ``<!-- cifras-datos:inicio -->``."""
    if not nombre:
        return MARCA_INICIO, MARCA_FIN
    return f"<!-- cifras-{nombre}:inicio -->", f"<!-- cifras-{nombre}:fin -->"


def reporte_md(res: Resultado, dec: Decision, figuras: list[Path], raiz_figuras: str) -> str:
    v, correccion = res.validacion, res.evaluacion.correccion
    via = res.resumen_vias
    detalle_vias = ", ".join(f"{decimal(km_v, 0)} km {clase}" for clase, km_v in via["km_por_clase"].items())
    contenido = bloques(res, dec)
    lineas = [
        "# Reporte del geomodelo de expansión",
        "",
        f"> {aviso(res)} {AVISO_COSTOS}",
        "",
        "Generado por `python -m geomodelo report`. Se regenera igual con `make reproducir`.",
        "",
        "## Recomendación",
        "",
        contenido["titular"],
        "",
        "## La recomendación en detalle",
        "",
        contenido[""],
        "",
        "## Datos: qué es real, qué es supuesto y qué es escenario",
        "",
        contenido["datos"],
        "",
        "## Cobertura del censo: lo que el INE no publica",
        "",
        contenido["cobertura"],
        "",
        "## Línea base: dos reglas simples",
        "",
        contenido["linea-base"],
        "",
        "## Validación del modelo de ventas",
        "",
        contenido["validacion"],
        "",
        "## Sensibilidad",
        "",
        contenido["sensibilidad"],
        "",
        "## Incertidumbre de la recomendación",
        "",
        contenido["incertidumbre"],
        "",
        "## Varias aperturas a la vez",
        "",
        contenido["aperturas"],
        "",
        "## Por qué el modelo estima lo que estima",
        "",
        contenido["explicacion"],
        "",
        "## Contra la verdad de la simulación",
        "",
        f"> {AVISO_VERDAD}",
        "",
        contenido["verdad"],
        "",
        "## Red vial (dato real)",
        "",
        f"{miles(via['vias'])} vías de OpenStreetMap ({detalle_vias}).",
        "",
        "## Atributos del modelo de ventas",
        "",
        "Cada tienda (y cada sitio candidato) se describe con: " + ", ".join(f"`{a}`" for a in ATRIBUTOS) + ".",
        "",
        f"Corrección que aplica el modelo elegido a un local nuevo: entre {decimal(float(correccion.min()), 2)} "
        f"y {decimal(float(correccion.max()), 2)} veces la venta de Huff "
        f"(mediana {decimal(float(np.median(correccion)), 2)}).",
        "",
        "Predicción de cada tienda en `outputs/validacion.csv`; sus atributos y los efectos simulados, "
        "en `outputs/tiendas.csv`.",
        f"Error absoluto medio del modelo elegido: {bs(v.metricas[v.elegido].mae_bs)} al mes por tienda.",
        "",
        "## Figuras",
        "",
    ]
    from geomodelo.figuras_analisis import TITULOS_ANALISIS  # importa este módulo: va aquí adentro

    titulos = {
        "demanda.png": "Demanda mensual por hexágono",
        "venta_neta.png": "Venta neta de un local nuevo y los 10 mejores sitios por margen",
        "validacion.png": "Validación dejando una tienda fuera",
        "comparacion.png": "De la venta al margen de contribución en los tres mejores sitios",
        "sensibilidad.png": "Sensibilidad del margen del sitio 1 y de su ventaja sobre el 2",
        **TITULOS_ANALISIS,
    }
    for ruta in figuras:
        lineas += [f"![{titulos[ruta.name]}]({raiz_figuras}/{ruta.name})", ""]
    return "\n".join(lineas)


def actualizar_readme(ruta: Path, res: Resultado, dec: Decision) -> bool:
    """Reemplaza los bloques de cifras del README. Devuelve False si no encuentra el principal.

    Cada bloque va entre sus marcas (:func:`marcas`); los que no están en el README se saltean.
    """
    if not ruta.exists():
        return False
    texto = ruta.read_text(encoding="utf-8")
    nuevo = texto
    encontrado = False
    for nombre, contenido in bloques(res, dec).items():
        inicio_m, fin_m = marcas(nombre)
        inicio, fin = nuevo.find(inicio_m), nuevo.find(fin_m)
        if inicio < 0 or fin < inicio:
            continue
        encontrado = encontrado or nombre == ""
        nuevo = nuevo[: inicio + len(inicio_m)] + "\n" + contenido + "\n" + nuevo[fin:]
    if not encontrado:
        return False
    if nuevo != texto:
        ruta.write_text(nuevo, encoding="utf-8", newline="\n")
    return True
