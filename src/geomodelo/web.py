"""Exportación para la página: ``geomodelo.json`` y ``vias.json`` con la estructura que ya usa.

La demo interactiva (https://nicolas-miranda-b.github.io/proyectos/geomodelo/) lee dos
archivos. Este módulo los escribe con **exactamente las mismas claves** y compara la
estructura contra una referencia: por defecto la muestra que viene en
``geomodelo/referencia/`` (recortada de los archivos publicados), o los archivos que se
indiquen con ``--referencia``.

Diferencia con la demo publicada: ``propias[].venta`` y ``resumen.venta_red`` son la
venta observada (simulada) y la venta de un local nuevo lleva la corrección del modelo
de ventas. Además se **agregan** (sin tocar las de antes) las claves ``comparacion``,
``sensibilidad``, ``linea_base``, ``validacion`` y ``cobertura``, y ``alquiler``, ``margen`` y ``cob`` en
cada hexágono; su forma está en el README. ``cobertura`` y ``cob`` solo van con la población del
censo. Con ``--solo-huff --poblacion simulada`` se exporta la versión de solo gravedad, sin claves
nuevas, idéntica byte a byte a la publicada. ``mejores`` sigue siendo el ranking por venta
neta, como en la demo; el ranking por margen está en ``comparacion.ranking``.
"""

from __future__ import annotations

import json
from importlib import resources
from pathlib import Path
from typing import Any

from geomodelo.cobertura import Cobertura
from geomodelo.comparacion import Ficha
from geomodelo.decision import Decision, decidir
from geomodelo.linea_base import CRITERIO_DISTANCIA, texto_regla
from geomodelo.pipeline import Resultado
from geomodelo.salidas import UNIDAD_UMBRAL, cambio_margen, contra, mismos_sitios, umbral_redondeado
from geomodelo.sensibilidad import FACTORES, NOMBRE_FACTOR
from geomodelo.ventas import MODELOS, NOMBRE_MODELO
from geomodelo.vias import Via, vias_para_dibujar

ARCHIVOS = ("geomodelo.json", "vias.json")
# Claves que se agregan a las de la demo publicada (con el modelo de ventas; ``cob`` y
# ``cobertura``, con la población del censo). La comparación de estructura no las cuenta como
# sobrantes; las de antes no pueden faltar.
CLAVES_NUEVAS = frozenset(
    {
        "$.comparacion",
        "$.sensibilidad",
        "$.linea_base",
        "$.validacion",
        "$.cobertura",
        "$.hexagonos[].alquiler",
        "$.hexagonos[].margen",
        "$.hexagonos[].cob",
    }
)


def sitio_web(f: Ficha) -> dict[str, Any]:
    """Un sitio para la página (Bs al mes; alquiler en Bs por m² al mes)."""
    return {
        "h": f.h3,
        "lon": round(f.lon, 5),
        "lat": round(f.lat, 5),
        "zona": f.zona,
        "puesto": f.puesto,
        "puesto_neta": f.puesto_neta,
        "puesto_libres": f.puesto_libres,
        "venta": round(f.venta),
        "canibal": round(f.canibalizacion),
        "neta": round(f.neta),
        "alquiler": round(f.alquiler_m2, 1),
        "alquiler_mes": round(f.alquiler_mes),
        "costo_fijo": round(f.costo_fijo),
        "margen": round(f.margen),
        "comp": f.competidores_1km,
        "propia_km": round(f.propia_km, 2),
        "troncal_km": round(f.troncal_km, 2),
        "pob_2km": f.poblacion_cerca,
    }


def claves_decision(res: Resultado, dec: Decision) -> dict[str, Any]:
    """Las claves nuevas de nivel superior: ``comparacion``, ``sensibilidad``, ``linea_base`` y ``validacion``."""
    g, c, s = res.grilla, res.costos, res.params.sensibilidad
    sens, base = dec.sensibilidad, dec.linea_base
    comparacion = {
        "unidades": "Bs al mes; alquiler en Bs por m² al mes; distancias en km",
        "supuestos": {"local_m2": c.local_m2, "margen_bruto": c.margen_bruto, "costo_fijo": round(c.costo_fijo)},
        "ranking": [g.celdas[k] for k in dec.comparacion.ranking],
        "sitios": [sitio_web(f) for f in dec.comparacion.fichas],
        "por_que": dec.comparacion.por_que,
        "dato_campo": dec.comparacion.dato_campo,
    }
    sensibilidad = {
        "rango_quiebre": list(s.rango_quiebre),
        "factores": [
            {
                "id": factor,
                "nombre": NOMBRE_FACTOR[factor],
                "valores": [
                    {
                        "mult": round(e.multiplicador, 4),
                        "valor": round(e.valor, 4),
                        "ganador": g.celdas[e.ganador],
                        "margen": round(e.margen_ganador),
                        "cambia": e.cambia,
                        "sitios": [round(m) for m in e.margen_sitios],
                    }
                    for e in sens.de(factor)
                ],
            }
            for factor in FACTORES
        ],
        "quiebres": [
            {
                "factor": q.factor,
                "nombre": NOMBRE_FACTOR[q.factor],
                "contra": contra(q),
                "rival": g.celdas[q.rival] if q.rival is not None else None,
                "mult": round(q.multiplicador, 4) if q.multiplicador is not None else None,
                "umbral": umbral_redondeado(q),
                "unidad": UNIDAD_UMBRAL[q.factor],
                "en_rango": q.en_rango,
            }
            for q in sens.quiebres
        ],
    }
    linea_base = None
    if base is not None and dec.ficha_regla is not None:
        linea_base = {
            "regla": texto_regla(base),
            "criterio": CRITERIO_DISTANCIA,
            "radio_km": base.radio_poblacion_km,
            "distancia_km": base.distancia_minima_km,
            "regla_sitio": sitio_web(dec.ficha_regla),
            "modelo_sitio": sitio_web(dec.comparacion.fichas[0]),
            "perdida": round(base.perdida_mes),
            "puesto": base.puesto_regla,
            "libres": base.libres,
        }
    v = res.validacion
    validacion = {
        "metodo": "dejando una tienda fuera",
        "tiendas": len(v.observada),
        "modelos": [
            {
                "id": m,
                "nombre": NOMBRE_MODELO[m],
                "mape": round(v.metricas[m].mape, 4),
                "sesgo": round(v.metricas[m].sesgo, 4),
            }
            for m in MODELOS
        ],
        "elegido": v.elegido,
    }
    return {
        "comparacion": comparacion,
        "sensibilidad": sensibilidad,
        "linea_base": linea_base,
        "validacion": validacion,
        **({"cobertura": cobertura_web(res, dec.cobertura)} if dec.cobertura is not None else {}),
    }


def cobertura_web(res: Resultado, cob: Cobertura) -> dict[str, Any]:
    """La clave ``cobertura``: hexágonos en cada estado del censo y la cota de los sin dato."""
    cota = cob.cota
    return {
        "hexagonos": cob.conteo,
        "sin_ubicar": cob.sin_ubicar,
        "hexagonos_sin_dato_area": cob.celdas_sin_dato_area,
        "cota": None
        if cota is None
        else {
            "por_hexagono": cota.por_celda,
            "personas": cota.poblacion,
            "mismos_sitios": mismos_sitios(res, cota.mejores) and mismos_sitios(res, cota.mejores_rehecho),
            "cambio_margen_fijo": round(cambio_margen(res, cota.margen), 4),
            "cambio_margen_rehecho": round(cambio_margen(res, cota.margen_rehecho), 4),
        },
    }


def geomodelo_json(res: Resultado, dec: Decision | None = None) -> dict[str, Any]:
    """El JSON que consume ``GeomodeloDemo`` en la página.

    Con el modelo de ventas lleva además las claves nuevas (``CLAVES_NUEVAS``); solo con
    gravedad (``corregido=False``) es exactamente el de la demo publicada.
    """
    g, p, e = res.grilla, res.poblacion, res.evaluacion
    hexagonos = [
        {
            "h": celda,
            "pob": int(p.poblacion[k]),
            "ing": round(float(p.ingreso[k]), 2),
            "dem": round(float(p.demanda[k])),
            "comp": int(e.competidores[k]),
            "venta": round(float(e.venta[k])),
            "canibal": round(float(e.canibalizacion[k])),
            "neta": round(float(e.neta[k])),
            "afecta": [[i, round(perdida)] for i, perdida in e.afectadas[k]],
        }
        for k, celda in enumerate(g.celdas)
    ]
    if res.corregido:
        alquiler, margen = res.costos.alquiler_m2, res.margen
        for k, hexagono in enumerate(hexagonos):
            hexagono["alquiler"] = round(float(alquiler[k]), 1)
            hexagono["margen"] = round(float(margen[k]))
    if res.censo is not None:
        for celda, hexagono in zip(g.celdas, hexagonos, strict=True):
            hexagono["cob"] = res.censo.estado(celda)
    venta = res.venta_propias
    datos: dict[str, Any] = {
        "centro": [res.params.centro[1], res.params.centro[0]],
        "resolucion": res.params.resolucion,
        "hexagonos": hexagonos,
        "propias": [
            {
                "h": g.celdas[k],
                "lon": round(float(g.lon[k]), 5),
                "lat": round(float(g.lat[k]), 5),
                "venta": round(float(venta[i])),
            }
            for i, k in enumerate(res.tiendas.propias)
        ],
        "competencia": [[round(float(g.lon[k]), 5), round(float(g.lat[k]), 5)] for k in res.tiendas.competencia],
        "mejores": [g.celdas[k] for k in res.mejores],
        "resumen": {
            "hexagonos": len(g),
            "poblacion": int(p.poblacion.sum()),
            "demanda": round(float(p.demanda.sum())),
            "venta_red": round(float(venta.sum())),
        },
    }
    if res.corregido:
        datos.update(claves_decision(res, dec or decidir(res)))
    return datos


def estructura(valor: Any) -> Any:
    """Forma de un valor JSON: claves de los objetos y tipo de las hojas.

    En una lista se juntan las formas de sus elementos (una lista vacía no aporta forma).
    Enteros y decimales cuentan los dos como ``"número"``.
    """
    if isinstance(valor, dict):
        return {clave: estructura(v) for clave, v in valor.items()}
    if isinstance(valor, list):
        formas = [estructura(v) for v in valor]
        distintas = []
        for forma in formas:
            if forma not in distintas and forma != ["*"]:
                distintas.append(forma)
        return distintas or ["*"]
    if isinstance(valor, bool):
        return "booleano"
    if isinstance(valor, int | float):
        return "número"
    if valor is None:
        return "nulo"
    return "texto"


def diferencias(nuevo: Any, referencia: Any, ruta: str = "$", nuevas: frozenset[str] = frozenset()) -> list[str]:
    """Diferencias de estructura (claves y tipos) entre dos valores JSON, en palabras.

    ``nuevas`` son las rutas (``$.clave``, ``$.lista[].clave``) que pueden sobrar: claves que
    se agregan a propósito. Una clave de la referencia nunca puede faltar.
    """
    a, b = estructura(nuevo), estructura(referencia)
    return _comparar(a, b, ruta, nuevas)


def _comparar(a: Any, b: Any, ruta: str, nuevas: frozenset[str]) -> list[str]:
    salida: list[str] = []
    if isinstance(a, dict) and isinstance(b, dict):
        salida += [f"{ruta}: falta la clave {k!r}" for k in b if k not in a]
        salida += [f"{ruta}: sobra la clave {k!r}" for k in a if k not in b and f"{ruta}.{k}" not in nuevas]
        for k in a:
            if k in b:
                salida += _comparar(a[k], b[k], f"{ruta}.{k}", nuevas)
    elif isinstance(a, list) and isinstance(b, list):
        if a == ["*"] or b == ["*"]:  # una lista vacía calza con cualquiera
            return []
        for forma in a:
            intentos = [_comparar(forma, otra, f"{ruta}[]", nuevas) for otra in b]
            if all(intentos):  # ningún elemento de la referencia tiene esta forma
                mas_parecido: list[str] = min(intentos, key=len)
                salida += mas_parecido
    elif a != b:
        salida.append(f"{ruta}: se esperaba {_tipo(b)} y hay {_tipo(a)}")
    return salida


def _tipo(forma: Any) -> str:
    if isinstance(forma, dict):
        return "un objeto"
    if isinstance(forma, list):
        return "una lista"
    return str(forma)


def referencia_incluida() -> dict[str, Any]:
    """La muestra de los archivos publicados que viene con el paquete."""
    carpeta = resources.files("geomodelo") / "referencia"
    return {nombre: json.loads((carpeta / nombre).read_text(encoding="utf-8")) for nombre in ARCHIVOS}


def leer_referencia(directorio: Path) -> dict[str, Any]:
    """Los archivos publicados de la página (por ejemplo, ``public/demos/``)."""
    return {nombre: json.loads((directorio / nombre).read_text(encoding="utf-8")) for nombre in ARCHIVOS}


def exportar(res: Resultado, vias: list[Via], destino: Path, dec: Decision | None = None) -> dict[str, Any]:
    """Escribe los dos archivos (JSON compacto, como los publicados) y devuelve su contenido."""
    destino.mkdir(parents=True, exist_ok=True)
    contenido = {"geomodelo.json": geomodelo_json(res, dec), "vias.json": vias_para_dibujar(vias)}
    for nombre, datos in contenido.items():
        (destino / nombre).write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return contenido


def comparar_con(contenido: dict[str, Any], referencia: dict[str, Any]) -> list[str]:
    """Diferencias de estructura archivo por archivo (lista vacía = mismas claves y tipos)."""
    salida = []
    for nombre in ARCHIVOS:
        nuevas = CLAVES_NUEVAS if nombre == "geomodelo.json" else frozenset()
        salida += [f"{nombre} {d}" for d in diferencias(contenido[nombre], referencia[nombre], nuevas=nuevas)]
    return salida


def claves_agregadas(contenido: dict[str, Any]) -> list[str]:
    """Las claves nuevas que lleva un ``geomodelo.json`` (para el mensaje de ``export-web``)."""
    datos = contenido["geomodelo.json"]
    salida = [k for k in ("comparacion", "sensibilidad", "linea_base", "validacion", "cobertura") if k in datos]
    hexagonos = datos["hexagonos"]
    salida += [f"hexagonos[].{k}" for k in ("alquiler", "margen", "cob") if hexagonos and k in hexagonos[0]]
    return salida
