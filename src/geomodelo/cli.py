"""Línea de comandos: ``python -m geomodelo {build,report,export-web,reproducir}``.

Cada subcomando corre el cálculo completo (determinista con la semilla) y escribe sus
archivos, así ninguno depende de salidas viejas de otro. ``reproducir`` hace los tres con un
solo cálculo: es lo que corre ``make reproducir`` (las réplicas en otras ciudades simuladas
son lo que más tarda, y así se calculan una vez).
"""

from __future__ import annotations

import argparse
import sys
import time
from collections.abc import Callable, Sequence
from dataclasses import replace
from pathlib import Path

from geomodelo import __version__, config
from geomodelo.censo import cargar_censo
from geomodelo.config import Parametros, escenario_chico
from geomodelo.decision import Decision, decidir
from geomodelo.formato import bs, millones, pct
from geomodelo.geo import zona
from geomodelo.pipeline import Resultado, ejecutar
from geomodelo.reporte import actualizar_readme, escribir_figuras, reporte_md
from geomodelo.salidas import escribir_salidas
from geomodelo.ventas import NOMBRE_MODELO
from geomodelo.vias import Via, cargar_vias
from geomodelo.web import claves_agregadas, comparar_con, exportar, leer_referencia, referencia_incluida


def _argumentos() -> argparse.ArgumentParser:
    comun = argparse.ArgumentParser(add_help=False)
    comun.add_argument("--semilla", type=int, default=config.SEMILLA, help="semilla de la simulación (%(default)s)")
    comun.add_argument("--vias", type=Path, default=config.RUTA_VIAS, help="red vial de OSM (%(default)s)")
    comun.add_argument(
        "--poblacion",
        choices=config.FUENTES_POBLACION,
        default="censo",
        help="población e ingreso: Censo 2024 del INE (censo-h3-bolivia) o la ciudad simulada (%(default)s)",
    )
    comun.add_argument("--censo", type=Path, default=config.RUTA_CENSO, help="censo por hexágono (%(default)s)")
    comun.add_argument(
        "--replicas",
        type=int,
        help="ciudades simuladas en que se repite la decisión (por defecto 20; 3 con --rapido)",
    )
    comun.add_argument(
        "--rapido",
        action="store_true",
        help="ciudad chica de 4 km de radio (pruebas); las cifras no son las del README",
    )

    parser = argparse.ArgumentParser(
        prog="python -m geomodelo",
        description="Geomodelo de expansión de Santa Cruz de la Sierra "
        "(red vial de OpenStreetMap y población del Censo 2024; tiendas, ventas y alquiler simulados).",
    )
    parser.add_argument("--version", action="version", version=f"geomodelo {__version__}")
    sub = parser.add_subparsers(dest="comando", required=True)

    build = sub.add_parser("build", parents=[comun], help="calcula todo y escribe outputs/")
    build.add_argument("--salidas", type=Path, default=config.DIR_SALIDAS, help="carpeta de salida (%(default)s)")

    report = sub.add_parser("report", parents=[comun], help="figuras en docs/img/, outputs/reporte.md y el README")
    report.add_argument("--figuras", type=Path, default=config.DIR_FIGURAS, help="carpeta de figuras (%(default)s)")
    report.add_argument("--salidas", type=Path, default=config.DIR_SALIDAS, help="carpeta del reporte (%(default)s)")
    report.add_argument("--readme", type=Path, default=Path("README.md"), help="README con los bloques de cifras")

    web = sub.add_parser("export-web", parents=[comun], help="JSON para la página, con las mismas claves")
    web.add_argument("--destino", type=Path, default=config.DIR_WEB, help="carpeta de salida (%(default)s)")
    web.add_argument(
        "--referencia",
        type=Path,
        help="carpeta con los geomodelo.json y vias.json publicados para comparar claves "
        "(por defecto, la muestra incluida en el paquete)",
    )
    web.add_argument("--solo-huff", action="store_true", help="sin el modelo de ventas: idéntico a la demo publicada")

    todo = sub.add_parser("reproducir", parents=[comun], help="build + report + export-web con un solo cálculo")
    todo.add_argument("--salidas", type=Path, default=config.DIR_SALIDAS, help="carpeta de salida (%(default)s)")
    todo.add_argument("--figuras", type=Path, default=config.DIR_FIGURAS, help="carpeta de figuras (%(default)s)")
    todo.add_argument("--readme", type=Path, default=Path("README.md"), help="README con los bloques de cifras")
    todo.add_argument("--destino", type=Path, default=config.DIR_WEB, help="carpeta del JSON de la página")
    todo.add_argument("--referencia", type=Path, help="carpeta con los archivos publicados de la página")
    return parser


def _correr(args: argparse.Namespace, corregir: bool = True) -> tuple[Resultado, list[Via]]:
    if args.rapido:
        params = escenario_chico(args.semilla, args.poblacion)
    else:
        params = Parametros(semilla=args.semilla, poblacion=args.poblacion)
    if args.replicas is not None:
        params = replace(params, analisis=replace(params.analisis, replicas=args.replicas))
    vias = cargar_vias(args.vias)
    censo = cargar_censo(args.censo) if args.poblacion == "censo" else None
    inicio = time.perf_counter()
    res = ejecutar(params, vias, corregir=corregir, censo=censo)
    v = res.validacion
    print(
        f"Geomodelo (semilla {params.semilla}{', escenario rápido' if args.rapido else ''}): "
        f"{len(res.grilla)} hexágonos, {len(res.tiendas.propias)} tiendas propias, "
        f"{len(res.tiendas.competencia)} de la competencia ({time.perf_counter() - inicio:.1f} s)."
    )
    print(
        "  Validación dejando una tienda fuera, MAPE: "
        + ", ".join(f"{NOMBRE_MODELO[m]} {pct(x.mape)}" for m, x in v.metricas.items())
        + f". Elegido: {NOMBRE_MODELO[v.elegido]}."
    )
    primero, g = res.mejores_margen[0], res.grilla
    print(
        f"  Mejor sitio por margen de contribución: {bs(float(res.margen[primero]))} al mes "
        f"(venta neta {millones(float(res.evaluacion.neta[primero]), 2)}; "
        f"{zona(float(g.lat[primero]), float(g.lon[primero]), params.centro).lower()})."
    )
    return res, vias


def build(args: argparse.Namespace, calculo: tuple[Resultado, Decision] | None = None) -> int:
    res, dec = calculo or _decidir(args)
    for ruta in escribir_salidas(res, args.salidas, dec):
        print(f"  {ruta}")
    return 0


def _decidir(args: argparse.Namespace) -> tuple[Resultado, Decision]:
    res, _ = _correr(args)
    inicio = time.perf_counter()
    dec = decidir(res)
    if dec.analisis is not None:
        an = dec.analisis
        print(
            f"  Decisión y análisis ({time.perf_counter() - inicio:.1f} s): el sitio 1 es el mejor del ranking en "
            f"{pct(an.incertidumbre.prob_primero[0], 0)} de los escenarios; réplicas en "
            f"{len(an.replicas.ciudades)} ciudades simuladas."
        )
    return res, dec


def report(args: argparse.Namespace, calculo: tuple[Resultado, Decision] | None = None) -> int:
    res, dec = calculo or _decidir(args)
    vias = cargar_vias(args.vias)
    figuras = escribir_figuras(res, vias, args.figuras, dec)
    args.salidas.mkdir(parents=True, exist_ok=True)
    ruta_md = args.salidas / "reporte.md"
    raiz = Path("..") / args.figuras if not args.figuras.is_absolute() else args.figuras
    ruta_md.write_text(reporte_md(res, dec, figuras, raiz.as_posix()) + "\n", encoding="utf-8", newline="\n")
    for ruta in [*figuras, ruta_md]:
        print(f"  {ruta}")
    if args.rapido:
        print("  README sin tocar: el escenario rápido no da las cifras del README.")
    elif actualizar_readme(args.readme, res, dec):
        print(f"  {args.readme} (bloques de cifras)")
    return 0


def export_web(args: argparse.Namespace, calculo: tuple[Resultado, Decision] | None = None) -> int:
    if calculo is None:
        res, vias = _correr(args, corregir=not args.solo_huff)
        dec = decidir(res) if res.corregido else None
    else:
        (res, dec), vias = calculo, cargar_vias(args.vias)
    contenido = exportar(res, vias, args.destino, dec)
    referencia = leer_referencia(args.referencia) if args.referencia else referencia_incluida()
    origen = args.referencia or "la muestra incluida en el paquete"
    for nombre in contenido:
        print(f"  {args.destino / nombre}")
    problemas = comparar_con(contenido, referencia)
    if problemas:
        print(f"Las claves no coinciden con {origen}:", file=sys.stderr)
        for problema in problemas:
            print(f"  - {problema}", file=sys.stderr)
        return 1
    agregadas = claves_agregadas(contenido)
    extra = f"; agrega {', '.join(agregadas)}" if agregadas else ""
    print(f"  Mismas claves y tipos que {origen}{extra}.")
    return 0


def reproducir(args: argparse.Namespace) -> int:
    """build + report + export-web sobre un solo cálculo (el de ``make reproducir``)."""
    calculo = _decidir(args)
    args.solo_huff = False
    for paso in (build, report, export_web):
        codigo = paso(args, calculo)
        if codigo:
            return codigo
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    args = _argumentos().parse_args(argv)
    comandos: dict[str, Callable[[argparse.Namespace], int]] = {
        "build": build,
        "report": report,
        "export-web": export_web,
        "reproducir": reproducir,
    }
    return comandos[args.comando](args)
