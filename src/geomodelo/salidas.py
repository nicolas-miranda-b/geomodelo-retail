"""Archivos que escribe ``python -m geomodelo build`` en ``outputs/``.

* ``hexagonos.geojson``: un polígono por hexágono con todos sus atributos y resultados; con la
  población del censo, también ``cobertura_censo`` (``hexagono``, ``grupo_r7``, ``sin_dato`` o
  ``sin_manzanos``);
* ``mejores_sitios.csv``: los 10 mejores sitios libres por margen de contribución;
* ``validacion.csv``: venta observada y predicha (dejando la tienda fuera) por tienda y modelo;
* ``tiendas.csv``: tiendas propias y de la competencia, con atributos y efectos simulados;
* ``comparacion.csv``: los tres mejores sitios por margen, lado a lado;
* ``linea_base.csv``: los sitios de las dos reglas simples y el del modelo;
* ``sensibilidad.csv``: el ganador con cada valor de cada supuesto;
* ``quiebres.csv``: con qué multiplicador otro sitio supera al primero;
* ``decision.json``: supuestos, comparación, sensibilidad, quiebres, línea base y cobertura del
  censo (con la cota de lo que el INE no publica), con las frases;
* ``resumen.json``: parámetros, cifras de la ciudad, de la red y de la validación.

Los montos son Bs al mes en la categoría; el alquiler, Bs por m² al mes. **Todo menos la
red vial es simulado; los costos son supuestos.**
"""

from __future__ import annotations

import csv
import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

from geomodelo import __version__
from geomodelo.censo import ESTADOS, NOMBRE_ESTADO, SIN_DATO
from geomodelo.cobertura import RADIO_CERCA_KM, Cobertura
from geomodelo.comparacion import Ficha
from geomodelo.decision import Analisis, Decision, decidir
from geomodelo.explicacion import CON_EFECTO
from geomodelo.formato import bs
from geomodelo.geo import zona
from geomodelo.grilla import contorno
from geomodelo.incertidumbre import CUANTILES
from geomodelo.linea_base import CRITERIO_DISTANCIA, texto_regla, texto_regla_gasto
from geomodelo.pipeline import Resultado
from geomodelo.replicas import METODOS as METODOS_REPLICA
from geomodelo.replicas import NOMBRE_METODO as NOMBRE_METODO_REPLICA
from geomodelo.replicas import Replicas
from geomodelo.sensibilidad import NOMBRE_FACTOR, Quiebre
from geomodelo.ventas import ATRIBUTOS, MODELOS, NOMBRE_MODELO, ajustar_final, columna
from geomodelo.verdad import NOMBRE_METODO as NOMBRE_METODO_VERDAD
from geomodelo.vias import CLASES, NOMBRE_CLASE

AVISO_SIMULADA = (
    "Red vial real (© colaboradores de OpenStreetMap, ODbL). Población, ingreso, tiendas y ventas "
    "simulados con semilla fija: no son datos de ningún cliente."
)
AVISO_CENSO = (
    "Red vial real (© colaboradores de OpenStreetMap, ODbL). Población e índice de ingreso del Censo 2024 "
    "(INE; elaboración propia por hexágono, censo-h3-bolivia). Tiendas y ventas simuladas con semilla fija: no son "
    "datos de ningún cliente."
)


def aviso(res: Resultado) -> str:
    """Qué es real y qué es simulado, según de dónde salió la población."""
    return AVISO_CENSO if res.params.poblacion == "censo" else AVISO_SIMULADA


AVISO_COSTOS = (
    "Alquiler simulado; local tipo, margen bruto y costo fijo son supuestos a confirmar con corredores "
    "y con el negocio."
)
UNIDADES = {"moneda": "Bs (bolivianos)", "horizonte": "mensual", "alquiler": "Bs por m² al mes", "distancias": "km"}
UNIDAD_UMBRAL = {
    "alquiler": "Bs por m² al mes del sitio 1",
    "demanda": "multiplicador del gasto",
    "alquiler_sitio": "Bs por m² al mes del sitio 1",
    "venta_sitio": "Bs al mes de venta nueva del sitio 1",
}


def _escribir_json(ruta: Path, datos: object, compacto: bool = False) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    if compacto:
        texto = json.dumps(datos, ensure_ascii=False, separators=(",", ":"))
    else:
        texto = json.dumps(datos, ensure_ascii=False, indent=2) + "\n"
    ruta.write_text(texto, encoding="utf-8", newline="\n")


def _escribir_csv(ruta: Path, filas: list[dict[str, Any]]) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("w", encoding="utf-8", newline="") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=list(filas[0]), lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(filas)


def puestos(mejores: list[int]) -> dict[int, int]:
    """Celda -> puesto en un ranking (1 = mejor)."""
    return {celda: i + 1 for i, celda in enumerate(mejores)}


def afectadas_texto(res: Resultado, k: int) -> str:
    """Tiendas propias más afectadas, en palabras: «n.º 3 (−Bs 118.420); n.º 2 (−Bs 57.823)»."""
    return "; ".join(f"n.º {i + 1} ({bs(-perdida)})" for i, perdida in res.evaluacion.afectadas[k])


def hexagonos_geojson(res: Resultado) -> dict[str, Any]:
    g, p, e = res.grilla, res.poblacion, res.evaluacion
    propia = {int(c): i for i, c in enumerate(res.tiendas.propias)}
    rivales_en_celda = np.bincount(res.tiendas.competencia, minlength=len(g))
    puesto, puesto_neta = puestos(res.mejores_margen), puestos(res.mejores)
    c, margen = res.costos, res.margen
    censo = res.censo
    features = []
    for k, celda in enumerate(g.celdas):
        props: dict[str, Any] = {
            "h3": celda,
            "lat": round(float(g.lat[k]), 6),
            "lon": round(float(g.lon[k]), 6),
            "dist_centro_km": round(float(g.dist_centro_km[k]), 3),
            "indice_vial": round(float(g.peso_vial[k]), 1),
            **{f"vias_km_{NOMBRE_CLASE[c]}": round(float(g.vias_km[c][k]), 3) for c in CLASES},
            "poblacion": int(p.poblacion[k]),
            **({"cobertura_censo": censo.estado(celda)} if censo is not None else {}),
            "ingreso": round(float(p.ingreso[k]), 3),
            "gasto_pc_bs": round(float(p.gasto_pc[k]), 2),
            "demanda_bs": round(float(p.demanda[k])),
            "competidores_1km": int(e.competidores[k]),
            "tienda_propia": propia[k] + 1 if k in propia else None,
            "competidores_en_celda": int(rivales_en_celda[k]),
            "venta_huff_bs": round(float(e.venta_huff[k])),
            "correccion": round(float(e.correccion[k]), 4),
            "venta_bs": round(float(e.venta[k])),
            "canibalizacion_bs": round(float(e.canibalizacion[k])),
            "venta_neta_bs": round(float(e.neta[k])),
            "alquiler_bs_m2": round(float(c.alquiler_m2[k]), 1),
            "alquiler_bs": round(float(c.alquiler_mes[k])),
            "margen_bs": round(float(margen[k])),
            "afectadas": [[i + 1, round(perdida)] for i, perdida in e.afectadas[k]],
            "puesto": puesto.get(k),
            "puesto_venta_neta": puesto_neta.get(k),
        }
        features.append(
            {
                "type": "Feature",
                "id": celda,
                "geometry": {"type": "Polygon", "coordinates": [contorno(celda)]},
                "properties": props,
            }
        )
    return {"type": "FeatureCollection", "aviso": aviso(res), "features": features}


def filas_mejores(res: Resultado) -> list[dict[str, Any]]:
    """El ranking principal, por margen de contribución; el puesto por venta neta va como columna."""
    g, p, e, c = res.grilla, res.poblacion, res.evaluacion, res.costos
    margen, puesto_neta = res.margen, puestos(res.mejores)
    filas = []
    for puesto, k in enumerate(res.mejores_margen, start=1):
        filas.append(
            {
                "puesto": puesto,
                "h3": g.celdas[k],
                "lat": round(float(g.lat[k]), 5),
                "lon": round(float(g.lon[k]), 5),
                "zona": zona(float(g.lat[k]), float(g.lon[k]), res.params.centro),
                "venta_bs": round(float(e.venta[k])),
                "canibalizacion_bs": round(float(e.canibalizacion[k])),
                "venta_neta_bs": round(float(e.neta[k])),
                "alquiler_bs_m2": round(float(c.alquiler_m2[k]), 1),
                "alquiler_bs": round(float(c.alquiler_mes[k])),
                "margen_bs": round(float(margen[k])),
                "puesto_venta_neta": puesto_neta.get(k, ""),
                "venta_huff_bs": round(float(e.venta_huff[k])),
                "correccion": round(float(e.correccion[k]), 3),
                "competidores_1km": int(e.competidores[k]),
                "poblacion": int(p.poblacion[k]),
                "ingreso": round(float(p.ingreso[k]), 2),
                "tiendas_afectadas": afectadas_texto(res, k),
            }
        )
    return filas


def filas_validacion(res: Resultado) -> list[dict[str, Any]]:
    g, v = res.grilla, res.validacion
    filas = []
    for i, k in enumerate(res.tiendas.propias):
        fila: dict[str, Any] = {
            "tienda": i + 1,
            "h3": g.celdas[k],
            "zona": zona(float(g.lat[k]), float(g.lon[k]), res.params.centro),
            "venta_observada_bs": round(float(v.observada[i])),
            "venta_huff_bs": round(float(v.venta_huff[i])),
        }
        for m in MODELOS:
            fila[f"prediccion_{m}_bs"] = round(float(v.predicciones[m][i]))
        for m in MODELOS:
            fila[f"error_{m}_pct"] = round(float(100 * (v.predicciones[m][i] / v.observada[i] - 1)), 2)
        filas.append(fila)
    return filas


def filas_tiendas(res: Resultado) -> list[dict[str, Any]]:
    g, t, o = res.grilla, res.tiendas, res.observadas
    filas: list[dict[str, Any]] = []
    for i, k in enumerate(t.propias):
        fila: dict[str, Any] = {
            "tipo": "propia",
            "numero": i + 1,
            "h3": g.celdas[k],
            "lat": round(float(g.lat[k]), 5),
            "lon": round(float(g.lon[k]), 5),
            "atraccion": 1.0,
            "venta_huff_bs": round(float(res.venta_huff_propias[i])),
            "venta_observada_bs": round(float(o.venta[i])),
            "efecto_visibilidad": round(float(o.efecto_visibilidad[i]), 4),
            "efecto_ingreso": round(float(o.efecto_ingreso[i]), 4),
            "efecto_saturacion": round(float(o.efecto_saturacion[i]), 4),
            "ruido": round(float(o.ruido[i]), 4),
        }
        for a in ATRIBUTOS:
            fila[a] = round(float(columna(res.atributos_propias, a)[i]), 4)
        filas.append(fila)
    vacias = {clave: "" for clave in filas[0] if clave not in {"tipo", "numero", "h3", "lat", "lon", "atraccion"}}
    for j, k in enumerate(t.competencia):
        filas.append(
            {
                "tipo": "competencia",
                "numero": j + 1,
                "h3": g.celdas[k],
                "lat": round(float(g.lat[k]), 5),
                "lon": round(float(g.lon[k]), 5),
                "atraccion": round(float(t.atraccion_competencia[j]), 4),
                **vacias,
                "venta_huff_bs": round(float(res.reparto.ventas[len(t.propias) + j])),
            }
        )
    return filas


def resumen(res: Resultado) -> dict[str, Any]:
    g, p, e, v = res.grilla, res.poblacion, res.evaluacion, res.validacion
    importancia = sorted(res.modelo.importancia().items(), key=lambda kv: -kv[1])
    if not importancia:  # el elegido no es el boosting: se muestra igual la del boosting
        boosting = ajustar_final("gbm", res.atributos_propias, res.venta_huff_propias, v.observada, res.params.semilla)
        importancia = sorted(boosting.importancia().items(), key=lambda kv: -kv[1])
    demanda_total = float(p.demanda.sum())
    return {
        "proyecto": "Geomodelo de expansión — Santa Cruz de la Sierra",
        "version": __version__,
        "aviso": aviso(res),
        "parametros": {
            "semilla": res.params.semilla,
            "resolucion_h3": res.params.resolucion,
            "radio_km": res.params.radio_km,
            "tiendas_propias": res.params.n_propias,
            "tiendas_competencia": res.params.n_competencia,
            "huff": {
                "alcance_km": res.params.alcance_km,
                "desfase_km": res.params.desfase_km,
                "fuga": res.params.fuga,
                "exponente_distancia": res.params.exponente_distancia,
            },
            "separacion_ranking_km": res.params.separacion_ranking_km,
            "corregido_con_modelo_de_ventas": res.corregido,
            "ranking": "por margen de contribución mensual (la venta neta va como columna)",
            "supuestos_costo": asdict(res.params.costos),
        },
        "red_vial": res.resumen_vias,
        "ciudad": {
            "hexagonos": len(g),
            "area_hexagono_km2": round(g.area_km2, 4),
            "poblacion": int(p.poblacion.sum()),
            "demanda_bs_mes": round(demanda_total),
            **({"cobertura_censo": conteo_cobertura(res)} if res.censo is not None else {}),
        },
        "red_propia": {
            "tiendas": len(res.tiendas.propias),
            "venta_observada_bs_mes": round(float(v.observada.sum())),
            "venta_huff_bs_mes": round(float(v.venta_huff.sum())),
            "cuota_de_la_demanda": round(float(v.observada.sum()) / demanda_total, 4),
        },
        "validacion": {
            "metodo": "dejando una tienda fuera (leave-one-out)",
            "tiendas": len(v.observada),
            "modelos": {
                m: {
                    "nombre": NOMBRE_MODELO[m],
                    "mape": round(v.metricas[m].mape, 4),
                    "sesgo": round(v.metricas[m].sesgo, 4),
                    "mae_bs_mes": round(v.metricas[m].mae_bs),
                }
                for m in MODELOS
            },
            "elegido": v.elegido,
            "importancia_gbm": {a: round(x, 3) for a, x in importancia},
        },
        "candidatos": {
            "evaluados": len(g),
            "correccion_min": round(float(e.correccion.min()), 3),
            "correccion_mediana": round(float(np.median(e.correccion)), 3),
            "correccion_max": round(float(e.correccion.max()), 3),
            "canibalizacion_negativa": int((e.canibalizacion < 0).sum()),
        },
        "costos": {
            "aviso": AVISO_COSTOS,
            "alquiler_bs_m2_min": round(float(res.costos.alquiler_m2.min()), 1),
            "alquiler_bs_m2_mediana": round(float(np.median(res.costos.alquiler_m2)), 1),
            "alquiler_bs_m2_max": round(float(res.costos.alquiler_m2.max()), 1),
            "hexagonos_libres_con_margen_positivo": int(
                sum(1 for k in range(len(g)) if k not in res.ocupadas and res.margen[k] > 0)
            ),
            "hexagonos_libres": len(g) - len(res.ocupadas),
        },
        "mejores": filas_mejores(res),
    }


# --------------------------------------------------------------------------- #
# Decisión: comparación, línea base, sensibilidad y quiebres
# --------------------------------------------------------------------------- #


def fila_ficha(f: Ficha) -> dict[str, Any]:
    """Un sitio, con las mismas columnas en la comparación y en la línea base."""
    return {
        "h3": f.h3,
        "zona": f.zona,
        "lat": round(f.lat, 5),
        "lon": round(f.lon, 5),
        "puesto_margen": f.puesto if f.puesto is not None else "",
        "puesto_venta_neta": f.puesto_neta if f.puesto_neta is not None else "",
        "puesto_entre_libres": f.puesto_libres,
        "venta_bs": round(f.venta),
        "canibalizacion_bs": round(f.canibalizacion),
        "venta_neta_bs": round(f.neta),
        "margen_bruto_venta_bs": round(f.margen_venta),
        "margen_perdido_canibalizacion_bs": round(f.margen_perdido),
        "alquiler_bs_m2": round(f.alquiler_m2, 1),
        "alquiler_bs": round(f.alquiler_mes),
        "costo_fijo_bs": round(f.costo_fijo),
        "margen_bs": round(f.margen),
        "competidores_1km": f.competidores_1km,
        "propia_mas_cercana_km": round(f.propia_km, 2),
        "troncal_1km_km": round(f.troncal_km, 2),
        "poblacion_2km": f.poblacion_cerca,
    }


def filas_comparacion(dec: Decision) -> list[dict[str, Any]]:
    return [{"sitio": i, **fila_ficha(f)} for i, f in enumerate(dec.comparacion.fichas, start=1)]


def filas_linea_base(dec: Decision) -> list[dict[str, Any]]:
    if dec.linea_base is None or dec.ficha_regla is None or dec.ficha_regla_gasto is None:
        return [{"criterio": "regla", "h3": "", "zona": "ningún hexágono cumple la regla"}]
    modelo = dec.comparacion.fichas[0]
    return [
        {"criterio": "regla", **fila_ficha(dec.ficha_regla)},
        {"criterio": "regla_gasto", **fila_ficha(dec.ficha_regla_gasto)},
        {"criterio": "modelo", **fila_ficha(modelo)},
    ]


def filas_sensibilidad(res: Resultado, dec: Decision) -> list[dict[str, Any]]:
    g = res.grilla
    filas = []
    for e in dec.sensibilidad.escenarios:
        fila: dict[str, Any] = {
            "factor": e.factor,
            "supuesto": NOMBRE_FACTOR[e.factor],
            "multiplicador": round(e.multiplicador, 4),
            "valor": round(e.valor, 4),
            "ganador_h3": g.celdas[e.ganador],
            "ganador_zona": zona(float(g.lat[e.ganador]), float(g.lon[e.ganador]), res.params.centro),
            "margen_ganador_bs": round(e.margen_ganador),
            "cambia_el_ganador": "sí" if e.cambia else "no",
        }
        for i, m in enumerate(e.margen_sitios, start=1):
            fila[f"margen_sitio_{i}_bs"] = round(m)
        fila["ventaja_sitio_1_sobre_2_bs"] = round(e.margen_sitios[0] - e.margen_sitios[1])
        filas.append(fila)
    return filas


def contra(q: Quiebre) -> str:
    """Contra quién es un quiebre, en palabras."""
    if q.contra_cualquiera:
        return "cualquier hexágono libre"
    return f"sitio {q.puesto_rival}"


def umbral_redondeado(q: Quiebre) -> float | int | None:
    """El dato en el quiebre: un multiplicador con 4 decimales, o Bs enteros."""
    if q.umbral is None:
        return None
    return round(q.umbral, 4) if q.factor == "demanda" else round(q.umbral)


def filas_quiebres(res: Resultado, dec: Decision) -> list[dict[str, Any]]:
    g = res.grilla
    filas = []
    for q in dec.sensibilidad.quiebres:
        rival = q.rival
        filas.append(
            {
                "factor": q.factor,
                "dato": NOMBRE_FACTOR[q.factor],
                "contra": contra(q),
                "rival_h3": g.celdas[rival] if rival is not None else "",
                "rival_zona": zona(float(g.lat[rival]), float(g.lon[rival]), res.params.centro)
                if rival is not None
                else "",
                "multiplicador": round(q.multiplicador, 4) if q.multiplicador is not None else "",
                "sentido": q.sentido or "",
                "umbral": umbral_redondeado(q) if q.umbral is not None else "",
                "unidad_umbral": UNIDAD_UMBRAL[q.factor],
                "dentro_del_rango": "sí" if q.en_rango else "no",
            }
        )
    return filas


def conteo_cobertura(res: Resultado) -> dict[str, int]:
    """Hexágonos de la grilla en cada estado del censo (vacío con la población simulada)."""
    if res.censo is None:
        return {}
    estados = [res.censo.estado(celda) for celda in res.grilla.celdas]
    return {estado: estados.count(estado) for estado in ESTADOS}


def cambio_margen(res: Resultado, margen: NDArray[np.float64]) -> float:
    """Cambio relativo del margen del sitio 1 en otro escenario (fracción)."""
    sitio = res.mejores_margen[0]
    return float(margen[sitio] / res.margen[sitio] - 1)


def mismos_sitios(res: Resultado, mejores: tuple[int, ...]) -> bool:
    """Los sitios comparados (los primeros del ranking) son los mismos y en el mismo orden."""
    n = res.params.n_comparar
    return list(mejores[:n]) == res.mejores_margen[:n]


def cobertura_json(res: Resultado, cob: Cobertura | None) -> dict[str, Any] | None:
    """Cobertura del censo en la grilla y la cota de lo que el INE no publica (None sin censo)."""
    if cob is None:
        return None
    g, sitio = res.grilla, res.mejores_margen[0]
    cota = cob.cota
    medidas = (
        {}
        if cota is None
        else {"modelo_fijo": (cota.margen, cota.mejores), "todo_rehecho": (cota.margen_rehecho, cota.mejores_rehecho)}
    )
    return {
        "estados": {
            e: {"nombre": NOMBRE_ESTADO[e], "hexagonos": cob.conteo[e], "poblacion_en_el_modelo": cob.poblacion[e]}
            for e in ESTADOS
        },
        "area_metropolitana": {
            "personas_sin_ubicar": cob.sin_ubicar,
            "hexagonos_sin_dato": cob.celdas_sin_dato_area,
        },
        "hexagonos_libres": len(cob.libres),
        "libres_sin_dato": sum(1 for k in cob.libres if cob.estados[k] == SIN_DATO),
        "libres_con_uno_sin_dato_cerca": cob.libres_cerca,
        "radio_cerca_km": RADIO_CERCA_KM,
        "distancia_minima_del_ranking_km": None
        if cob.distancia_mejores_km is None
        else round(cob.distancia_mejores_km, 2),
        "mejor_puesto_sin_dato": cob.mejor_sin_dato(),
        "cota": None
        if cota is None
        else {
            "criterio": "el total sin ubicar del área, entero, en cada hexágono sin dato de la grilla",
            "personas_por_hexagono": cota.por_celda,
            "personas": cota.poblacion,
            "demanda_bs_mes": round(cota.demanda),
            **{
                nombre: {
                    "ranking_margen": [g.celdas[k] for k in mejores],
                    "mismos_sitios_comparados": mismos_sitios(res, mejores),
                    "margen_sitio_1_bs": round(float(margen[sitio])),
                    "cambio_margen_sitio_1": round(cambio_margen(res, margen), 4),
                    "mejor_puesto_sin_dato": cob.mejor_sin_dato(margen),
                }
                for nombre, (margen, mejores) in medidas.items()
            },
        },
    }


def _sin_vacios(fila: dict[str, Any]) -> dict[str, Any]:
    """Para el JSON: las celdas vacías de los CSV pasan a null."""
    return {k: (None if v == "" else v) for k, v in fila.items()}


def decision_json(res: Resultado, dec: Decision) -> dict[str, Any]:
    """Todo lo de la decisión en un archivo: supuestos, comparación, sensibilidad y línea base."""
    s = res.params.sensibilidad
    base = dec.linea_base
    return {
        "aviso": aviso(res),
        "aviso_costos": AVISO_COSTOS,
        "unidades": UNIDADES,
        "supuestos_costo": asdict(res.params.costos),
        "supuestos_sensibilidad": {
            "alquiler": s.alquiler,
            "demanda": s.demanda,
            "exponente": s.exponente,
            "pasos": s.pasos,
            "rango_quiebre": list(s.rango_quiebre),
        },
        "ranking_margen": [_sin_vacios(f) for f in filas_mejores(res)],
        "comparacion": {
            "sitios": [_sin_vacios(f) for f in filas_comparacion(dec)],
            "por_que_gana": dec.comparacion.por_que,
            "dato_de_campo": dec.comparacion.dato_campo,
        },
        "sensibilidad": [_sin_vacios(f) for f in filas_sensibilidad(res, dec)],
        "quiebres": [_sin_vacios(f) for f in filas_quiebres(res, dec)],
        "linea_base": None
        if base is None
        else {
            "regla": texto_regla(base),
            "radio_poblacion_km": base.radio_poblacion_km,
            "distancia_minima_km": base.distancia_minima_km,
            "criterio_distancia": CRITERIO_DISTANCIA,
            "sitios": [_sin_vacios(f) for f in filas_linea_base(dec)],
            "perdida_bs_mes": round(base.perdida_mes),
            "puesto_regla_entre_libres": base.puesto_regla,
            "hexagonos_libres": base.libres,
            "regla_gasto": {
                "regla": texto_regla_gasto(base),
                "radio_km": base.radio_gasto_km,
                "perdida_bs_mes": round(base.perdida_gasto_mes),
                "puesto_entre_libres": base.puesto_gasto,
            },
        },
        "cobertura_censo": cobertura_json(res, dec.cobertura),
    }


def escribir_salidas(res: Resultado, directorio: Path, dec: Decision | None = None) -> list[Path]:
    """Escribe todos los archivos de ``build`` y devuelve sus rutas."""
    dec = dec or decidir(res)
    rutas = {
        nombre: directorio / nombre
        for nombre in (
            "hexagonos.geojson",
            "mejores_sitios.csv",
            "validacion.csv",
            "tiendas.csv",
            "comparacion.csv",
            "linea_base.csv",
            "sensibilidad.csv",
            "quiebres.csv",
            "decision.json",
            "resumen.json",
        )
    }
    _escribir_json(rutas["hexagonos.geojson"], hexagonos_geojson(res), compacto=True)
    _escribir_csv(rutas["mejores_sitios.csv"], filas_mejores(res))
    _escribir_csv(rutas["validacion.csv"], filas_validacion(res))
    _escribir_csv(rutas["tiendas.csv"], filas_tiendas(res))
    _escribir_csv(rutas["comparacion.csv"], filas_comparacion(dec))
    _escribir_csv(rutas["linea_base.csv"], filas_linea_base(dec))
    _escribir_csv(rutas["sensibilidad.csv"], filas_sensibilidad(res, dec))
    _escribir_csv(rutas["quiebres.csv"], filas_quiebres(res, dec))
    _escribir_json(rutas["decision.json"], decision_json(res, dec))
    _escribir_json(rutas["resumen.json"], resumen(res))
    if dec.analisis is not None:
        an = dec.analisis
        for nombre in ("incertidumbre.csv", "aperturas.csv", "replicas.csv", "gravedades.csv", "analisis.json"):
            rutas[nombre] = directorio / nombre
        _escribir_csv(rutas["incertidumbre.csv"], filas_incertidumbre(res, an))
        _escribir_csv(rutas["aperturas.csv"], filas_aperturas(res, an))
        if an.replicas.ciudades:
            _escribir_csv(rutas["replicas.csv"], filas_replicas(an))
            _escribir_csv(rutas["gravedades.csv"], filas_gravedades(res, an))
        else:
            del rutas["replicas.csv"], rutas["gravedades.csv"]
        _escribir_json(rutas["analisis.json"], analisis_json(res, an))
    return list(rutas.values())


# --------------------------------------------------------------------------- #
# Análisis: incertidumbre, varias aperturas, explicación, verdad de la simulación y réplicas
# --------------------------------------------------------------------------- #

AVISO_VERDAD = (
    "La «verdad» es la regla con que la simulación genera las ventas: mide si el método recupera una regla "
    "conocida, no dice nada sobre el mercado de Santa Cruz."
)


def filas_incertidumbre(res: Resultado, an: Analisis) -> list[dict[str, Any]]:
    """Los sitios del ranking con su intervalo, su probabilidad de ganar y los cuantiles de su margen."""
    g, e, inc = res.grilla, res.evaluacion, an.incertidumbre
    filas = []
    for i, k in enumerate(inc.sitios):
        cuantiles = {
            f"margen_p{round(100 * q):02d}_bs": round(v) for q, v in zip(CUANTILES, inc.cuantiles[i], strict=True)
        }
        filas.append(
            {
                "puesto": i + 1,
                "h3": g.celdas[k],
                "zona": zona(float(g.lat[k]), float(g.lon[k]), res.params.centro),
                "venta_bs": round(float(e.venta[k])),
                "venta_baja_bs": round(float(inc.venta_baja[k])),
                "venta_alta_bs": round(float(inc.venta_alta[k])),
                "margen_bs": round(float(res.margen[k])),
                "margen_bajo_bs": round(float(inc.margen_bajo[k])),
                "margen_alto_bs": round(float(inc.margen_alto[k])),
                "prob_mejor": round(inc.prob_primero[i], 4),
                "prob_entre_3_mejores": round(inc.prob_primeros[i], 4),
                **cuantiles,
                "margen_verdadero_bs": round(float(an.verdad.margen[k])),
            }
        )
    return filas


def filas_aperturas(res: Resultado, an: Analisis) -> list[dict[str, Any]]:
    g = res.grilla
    return [
        {
            "apertura": i,
            "h3": g.celdas[p.sitio],
            "zona": zona(float(g.lat[p.sitio]), float(g.lon[p.sitio]), res.params.centro),
            "puesto_ranking_individual": res.mejores_margen.index(p.sitio) + 1 if p.sitio in res.mejores_margen else "",
            "margen_individual_bs": round(float(res.margen[p.sitio])),
            "margen_marginal_bs": round(p.marginal),
            "margen_plan_bs": round(p.acumulado),
            "margen_plan_verdadero_bs": round(p.acumulado_verdadero) if p.acumulado_verdadero is not None else "",
        }
        for i, p in enumerate(an.plan.pasos, start=1)
    ]


def filas_replicas(an: Analisis) -> list[dict[str, Any]]:
    filas = []
    for c in an.replicas.ciudades:
        fila: dict[str, Any] = {"semilla": c.semilla, "modelo_elegido": c.elegido}
        for m in METODOS_REPLICA:
            fila[f"arrepentimiento_{m}_bs"] = round(c.arrepentimiento[m]) if m in c.arrepentimiento else ""
            fila[f"puesto_verdadero_{m}"] = c.puesto.get(m, "")
        fila["cobertura_jackknife"] = round(c.cobertura, 4)
        fila["prob_sitio_1_mejor"] = round(c.prob_primero, 4)
        fila["sitio_1_es_el_mejor_del_ranking"] = "sí" if c.primero_acierta else "no"
        fila["puesto_del_mejor_en_el_ranking"] = c.mejor_en_ranking if c.mejor_en_ranking is not None else ""
        fila["arrepentimiento_mejor_del_ranking_bs"] = round(c.arrepentimiento_lista)
        fila["arrepentimiento_sitio_1_en_el_ranking_bs"] = round(c.arrepentimiento_ranking)
        fila["arrepentimiento_esperado_bs"] = round(c.arrepentimiento_esperado)
        fila["venta_sitio_1_en_su_intervalo"] = "sí" if c.venta_en_intervalo else "no"
        filas.append(fila)
    return filas


def filas_gravedades(res: Resultado, an: Analisis) -> list[dict[str, Any]]:
    """Las réplicas por gravedad de la verdad: primero la que usa el modelo, después las otras."""
    p, con = res.params, an.contraste
    aqui_modelo = {m: con.arrepentimiento(m) for m in con.puesto}
    casos = [(p.alcance_km, p.exponente_distancia, an.replicas, aqui_modelo, an.contraste.puesto)]
    casos += [
        (o.alcance_km, o.exponente, o.replicas, o.aqui.arrepentimiento, o.aqui.puesto) for o in an.otras_gravedades
    ]
    filas = []
    for alcance, exponente, rep, aqui, puesto in casos:
        for m in METODOS_REPLICA:
            valores = rep.de(m)
            if not valores:
                continue
            filas.append(
                {
                    "alcance_km": alcance,
                    "exponente": exponente,
                    "conocida_por_el_modelo": "sí" if rep is an.replicas else "no",
                    "metodo": m,
                    "nombre": NOMBRE_METODO_REPLICA[m],
                    "ciudades": len(valores),
                    "arrepentimiento_mediano_bs": round(float(np.median(valores))),
                    "arrepentimiento_medio_bs": round(float(np.mean(valores))),
                    "elige_el_mejor": rep.entre_primeros(m, 1),
                    "elige_uno_de_los_3_mejores": rep.entre_primeros(m, 3),
                    "cobertura_jackknife_media": round(float(np.mean([c.cobertura for c in rep.ciudades])), 4),
                    "arrepentimiento_en_esta_ciudad_bs": round(aqui[m]) if m in puesto else "",
                    "puesto_en_esta_ciudad": puesto.get(m, ""),
                }
            )
    return filas


def resumen_replicas(rep: Replicas) -> list[dict[str, Any]]:
    """Por método: arrepentimiento medio, mediano y percentil 90, aciertos y el duelo con el modelo elegido.

    ``modelo_gana``, ``modelo_empata`` y ``modelo_pierde``: ciudades en que el modelo elegido por la
    validación deja de ganar menos, lo mismo o más que el método de la fila.
    """
    salida = []
    for m in METODOS_REPLICA:
        valores = np.array(rep.de(m))
        if len(valores) == 0:
            continue
        gana, empata, pierde = rep.duelo("modelo", m)
        salida.append(
            {
                "id": m,
                "nombre": NOMBRE_METODO_REPLICA[m],
                "ciudades": len(valores),
                "arrepentimiento_medio_bs": round(float(valores.mean())),
                "arrepentimiento_mediano_bs": round(float(np.median(valores))),
                "arrepentimiento_p90_bs": round(float(np.quantile(valores, 0.9))),
                "arrepentimiento_relativo_medio": round(float(np.mean(rep.relativos(m))), 4),
                "elige_el_mejor": rep.entre_primeros(m, 1),
                "elige_uno_de_los_3_mejores": rep.entre_primeros(m, 3),
                "modelo_gana": gana,
                "modelo_empata": empata,
                "modelo_pierde": pierde,
            }
        )
    return salida


def lista_corta(res: Resultado, rep: Replicas) -> dict[str, Any]:
    """El ranking del modelo como lista corta, en las réplicas (ver ``veredicto.py``)."""
    valores = rep.de_lista()
    return {
        "sitios": len(res.mejores_margen),
        "ciudades_con_el_mejor_dentro": rep.con_el_mejor_en_ranking(),
        "arrepentimiento_mediano_bs": round(float(np.median(valores))) if valores else None,
        "arrepentimiento_medio_bs": round(float(np.mean(valores))) if valores else None,
    }


def sitio_1_en_replicas(rep: Replicas) -> dict[str, Any]:
    """El sitio 1 de cada réplica: si su intervalo cubrió la venta y lo esperado contra lo realizado."""
    ciudades = rep.ciudades
    return {
        "ciudades_con_la_venta_en_su_intervalo": sum(1 for c in ciudades if c.venta_en_intervalo),
        "arrepentimiento_esperado_medio_bs": (
            round(float(np.mean([c.arrepentimiento_esperado for c in ciudades]))) if ciudades else None
        ),
        "arrepentimiento_en_el_ranking_medio_bs": (
            round(float(np.mean([c.arrepentimiento_ranking for c in ciudades]))) if ciudades else None
        ),
        "ciudades_en_que_supera_lo_esperado": sum(
            1 for c in ciudades if round(c.arrepentimiento_ranking) > round(c.arrepentimiento_esperado)
        ),
    }


def _media(valores: list[float]) -> float | None:
    return round(float(np.mean(valores)), 4) if valores else None


def analisis_json(res: Resultado, an: Analisis) -> dict[str, Any]:
    """Todo lo nuevo de la decisión en un archivo (``outputs/analisis.json``)."""
    g, v = res.grilla, res.validacion
    inc, plan, ex, con, rep = an.incertidumbre, an.plan, an.explicacion, an.contraste, an.replicas
    a = res.params.analisis
    sitio = res.mejores_margen[0]
    coberturas = [c.cobertura for c in rep.ciudades]
    return {
        "aviso": aviso(res),
        "aviso_verdad": AVISO_VERDAD,
        "unidades": UNIDADES,
        "supuestos": asdict(a),
        "incertidumbre": {
            "metodo": "jackknife+ con los modelos de la validación dejando una tienda fuera",
            "nivel": inc.nivel,
            "simulaciones": a.simulaciones,
            "sitios": [_sin_vacios(f) for f in filas_incertidumbre(res, an)],
            "arrepentimiento_esperado_bs": round(inc.arrepentimiento_esperado),
            "cobertura_fuera_de_muestra": [
                {
                    "nivel": c.nivel,
                    "jackknife": round(c.jackknife, 4),
                    "normal": round(c.normal, 4),
                    "ancho_jackknife": round(c.ancho_jackknife, 4),
                    "ancho_normal": round(c.ancho_normal, 4),
                }
                for c in inc.cobertura
            ],
        },
        "verdad": {
            "error_venta_nueva_libres": {
                m: {"nombre": NOMBRE_MODELO[m], "mape": round(x.mape, 4), "sesgo": round(x.sesgo, 4)}
                for m, x in con.error.items()
            },
            "mape_dejando_una_tienda_fuera": round(v.metricas[v.elegido].mape, 4),
            "sitio_1": {
                "h3": g.celdas[sitio],
                "margen_estimado_bs": round(float(res.margen[sitio])),
                "margen_verdadero_bs": round(float(an.verdad.margen[sitio])),
                "venta_estimada_bs": round(float(res.evaluacion.venta[sitio])),
                "venta_verdadera_bs": round(float(an.verdad.venta[sitio])),
                "puesto_verdadero": con.puesto["modelo"],
                "venta_en_su_intervalo": an.veredicto.venta_en_intervalo,
                "margen_en_su_intervalo": an.veredicto.margen_en_intervalo,
                "arrepentimiento_en_el_ranking_bs": round(an.veredicto.arrepentimiento_ranking),
                "veces_el_arrepentimiento_esperado": (
                    round(an.veredicto.veces_esperado, 2) if an.veredicto.veces_esperado is not None else None
                ),
                "replicas_que_dejan_de_ganar_mas": rep.peores_que(an.veredicto.arrepentimiento),
            },
            "oraculo": {
                "h3": g.celdas[con.oraculo],
                "margen_verdadero_bs": round(con.margen_oraculo),
                "puesto_en_el_ranking": an.veredicto.mejor_en_ranking,
            },
            "metodos": {
                m: {
                    "nombre": NOMBRE_METODO_VERDAD[m],
                    "h3": g.celdas[k],
                    "margen_verdadero_bs": round(con.margen[m]),
                    "puesto_verdadero": con.puesto[m],
                    "arrepentimiento_bs": round(con.arrepentimiento(m)),
                }
                for m, k in con.elegido.items()
            },
        },
        "aperturas": {
            "pasos": [_sin_vacios(f) for f in filas_aperturas(res, an)],
            "convienen": plan.convienen,
            "exacto": {
                "candidatos": len(plan.instancia),
                "planes": [
                    {
                        "aperturas": x.aperturas,
                        "planes_enumerados": x.planes,
                        "greedy_bs": round(x.greedy),
                        "optimo_bs": round(x.optimo),
                        "plan_optimo": [g.celdas[k] for k in x.plan_optimo],
                    }
                    for x in plan.exacto
                ],
            },
            "ingenuo": [
                {
                    "aperturas": x.aperturas,
                    "suma_de_margenes_individuales_bs": round(x.suma_individual),
                    "margen_del_plan_bs": round(x.valor),
                    "margen_del_plan_greedy_bs": round(x.greedy),
                }
                for x in plan.ingenuo
            ],
        },
        "explicacion": {
            "mape_dejando_una_tienda_fuera": round(ex.mape_base, 4),
            "importancia_permutacion": [
                {
                    "atributo": i.atributo,
                    "aumento_mape": round(i.aumento_mape, 4),
                    "desvio": round(i.desvio, 4),
                    "importancia_impureza": round(i.impureza, 4) if i.impureza is not None else None,
                    "tiene_efecto_en_la_simulacion": i.atributo in CON_EFECTO,
                }
                for i in ex.importancia
            ],
            "dependencia_parcial": [
                {
                    "atributo": d.atributo,
                    "valores": [round(float(x), 4) for x in d.valores],
                    "modelo": [round(float(x), 4) for x in d.modelo],
                    "simulacion": [round(float(x), 4) for x in d.verdad],
                    "rango_tiendas": [round(x, 3) for x in d.rango_tiendas],
                    "rango_libres": [round(x, 3) for x in d.rango_libres],
                }
                for d in ex.dependencia
            ],
            "cascada_sitio_1": {paso: round(valor) for paso, valor in ex.cascada.items()},
        },
        "replicas": {
            "ciudades": len(rep.ciudades),
            "semillas_probadas": rep.semillas_probadas,
            "metodos": resumen_replicas(rep),
            "cobertura_jackknife": {
                "nivel": inc.nivel,
                "media": _media(coberturas),
                "minima": round(min(coberturas), 4) if coberturas else None,
                "maxima": round(max(coberturas), 4) if coberturas else None,
            },
            "prob_sitio_1_mejor": {
                "estimada_media": _media([c.prob_primero for c in rep.ciudades]),
                "frecuencia_real": _media([float(c.primero_acierta) for c in rep.ciudades]),
            },
            "lista_corta": lista_corta(res, rep),
            "sitio_1": sitio_1_en_replicas(rep),
        },
        "otras_gravedades": [_sin_vacios(f) for f in filas_gravedades(res, an) if f["conocida_por_el_modelo"] == "no"],
    }
