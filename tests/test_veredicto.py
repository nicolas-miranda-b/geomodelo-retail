"""El sitio 1 contra la verdad de la simulación: el veredicto, el duelo entre métodos y lo que dice el README."""

from __future__ import annotations

import re
from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from geomodelo import verdad, veredicto
from geomodelo.comparacion import dato_de_campo, grado_del_error
from geomodelo.decision import Decision
from geomodelo.figuras_analisis import FIGURAS_ANALISIS, titulo_incertidumbre
from geomodelo.pipeline import Resultado
from geomodelo.replicas import Ciudad, Replicas
from geomodelo.reporte import (
    BLOQUES,
    FIGURAS,
    bloque_ingles,
    bloque_linea_base,
    bloque_recomendacion,
    bloque_sensibilidad,
    marcas,
)
from geomodelo.reporte_analisis import (
    RECOMENDACION,
    RECOMENDACION_EN,
    bloque_incertidumbre,
    bloque_tecnicas,
    bloque_titular,
    bloque_verdad,
    dato_campo,
    frase_veredicto,
    ordinal,
    ordinal_en,
    sentencia,
)
from geomodelo.salidas import analisis_json, filas_replicas
from geomodelo.verdad import Verdad
from geomodelo.web import CLAVES_VEREDICTO, geomodelo_json

RAIZ = Path(__file__).resolve().parents[1]

# Las claves de ``verdad`` y ``replicas`` que la página ya tenía antes del veredicto: no pueden faltar ni
# cambiar de lugar. Todo lo demás que haya dentro tiene que estar en ``CLAVES_VEREDICTO``.
CLAVES_DE_ANTES = {
    "$.verdad.aviso",
    "$.verdad.error",
    "$.verdad.error[].id",
    "$.verdad.error[].nombre",
    "$.verdad.error[].mape",
    "$.verdad.error[].sesgo",
    "$.verdad.mape_loo",
    "$.verdad.sitio_1",
    "$.verdad.sitio_1.h",
    "$.verdad.sitio_1.margen",
    "$.verdad.sitio_1.margen_verdad",
    "$.verdad.sitio_1.venta",
    "$.verdad.sitio_1.venta_verdad",
    "$.verdad.sitio_1.puesto_verdad",
    "$.verdad.oraculo",
    "$.verdad.oraculo.h",
    "$.verdad.oraculo.lon",
    "$.verdad.oraculo.lat",
    "$.verdad.oraculo.margen_verdad",
    "$.verdad.metodos",
    "$.verdad.metodos[].id",
    "$.verdad.metodos[].nombre",
    "$.verdad.metodos[].h",
    "$.verdad.metodos[].margen_verdad",
    "$.verdad.metodos[].puesto_verdad",
    "$.verdad.metodos[].arrepentimiento",
    "$.replicas.ciudades",
    "$.replicas.semillas_probadas",
    "$.replicas.metodos",
    "$.replicas.metodos[].id",
    "$.replicas.metodos[].nombre",
    "$.replicas.metodos[].media",
    "$.replicas.metodos[].mediana",
    "$.replicas.metodos[].p90",
    "$.replicas.metodos[].relativo",
    "$.replicas.metodos[].mejor",
    "$.replicas.metodos[].top3",
    "$.replicas.metodos[].valores",
    "$.replicas.cobertura",
    "$.replicas.cobertura.nivel",
    "$.replicas.cobertura.valores",
    "$.replicas.p_sitio_1",
    "$.replicas.p_sitio_1.estimada",
    "$.replicas.p_sitio_1.acierta",
}


def _ciudad(semilla: int, arrepentimiento: dict[str, float], **otros: Any) -> Ciudad:
    datos: dict[str, Any] = {
        "semilla": semilla,
        "elegido": "gbm",
        "arrepentimiento": arrepentimiento,
        "relativo": dict.fromkeys(arrepentimiento, 0.0),
        "puesto": dict.fromkeys(arrepentimiento, 1),
        "cobertura": 0.9,
        "prob_primero": 0.5,
        "primero_acierta": True,
        "mejor_en_ranking": 1,
        "arrepentimiento_lista": 0.0,
        "arrepentimiento_ranking": 0.0,
        "arrepentimiento_esperado": 1.0,
        "venta_en_intervalo": True,
    }
    return Ciudad(**{**datos, **otros})


def _con_verdad(res: Resultado, dec: Decision, ver: Verdad) -> Decision:
    """La misma decisión, pero medida contra otra verdad (para probar cada veredicto a mano)."""
    an = dec.analisis
    assert an is not None
    con = verdad.contrastar(res, ver)
    uno = veredicto.evaluar(res, ver, con, an.incertidumbre)
    return replace(dec, analisis=replace(an, verdad=ver, contraste=con, veredicto=uno))


def _verdad_igual_a_lo_estimado(res: Resultado, dec: Decision) -> Verdad:
    an = dec.analisis
    assert an is not None
    return Verdad(log_correccion=an.verdad.log_correccion, venta=res.evaluacion.venta.copy(), margen=res.margen.copy())


def _verdad_con_el_sitio_1_hundido(res: Resultado, dec: Decision) -> Verdad:
    """Todo como lo estima el modelo, salvo el sitio 1: vende la mitad del extremo bajo de su intervalo."""
    an = dec.analisis
    assert an is not None
    uno = res.mejores_margen[0]
    venta = res.evaluacion.venta.copy()
    venta[uno] = 0.5 * float(an.incertidumbre.venta_baja[uno])
    margen = res.costos.margen(venta - res.evaluacion.canibalizacion)
    return Verdad(log_correccion=an.verdad.log_correccion, venta=venta, margen=margen)


def _rutas(valor: Any, ruta: str) -> set[str]:
    """Las rutas de todas las claves de un valor JSON (``$.a.b``, ``$.lista[].c``)."""
    if isinstance(valor, dict):
        return {f"{ruta}.{k}" for k in valor} | {r for k, v in valor.items() for r in _rutas(v, f"{ruta}.{k}")}
    if isinstance(valor, list):
        return {r for v in valor for r in _rutas(v, f"{ruta}[]")}
    return set()


def test_ordinales() -> None:
    assert ordinal(27) == "27.º"
    assert ordinal(1234) == "1.234.º"
    esperados = {1: "1st", 2: "2nd", 3: "3rd", 4: "4th", 11: "11th", 12: "12th", 13: "13th", 21: "21st", 27: "27th"}
    assert {n: ordinal_en(n) for n in esperados} == esperados
    assert ordinal_en(112) == "112th"
    assert ordinal_en(1023) == "1,023rd"


def test_el_duelo_cuenta_ciudad_por_ciudad() -> None:
    rep = Replicas(
        ciudades=(
            _ciudad(1, {"modelo": 100.0, "gbm": 200.0, "regla": 900.0}),
            _ciudad(2, {"modelo": 300.2, "gbm": 300.4, "regla": 800.0}),  # el mismo Bs: empate
            _ciudad(3, {"modelo": 500.0, "gbm": 50.0, "regla": 700.0}),
            _ciudad(4, {"modelo": 0.0, "gbm": 0.0}),  # ningún hexágono cumple la regla
        ),
        semillas_probadas=4,
    )
    assert rep.duelo("modelo", "gbm") == (1, 2, 1)
    assert rep.duelo("gbm", "modelo") == (1, 2, 1)
    assert rep.duelo("modelo", "modelo") == (0, 4, 0)
    assert rep.duelo("modelo", "regla") == (3, 0, 0)  # solo las ciudades en que los dos eligen
    assert rep.peores_que(250.0) == 2
    assert rep.peores_que(500.0) == 0
    assert rep.peores_que(300.4) == 1  # 300,2 y 300,4 son el mismo Bs


def test_la_lista_corta_en_las_replicas() -> None:
    rep = Replicas(
        ciudades=(
            _ciudad(1, {"modelo": 100.0}, mejor_en_ranking=4, arrepentimiento_ranking=100.0),
            _ciudad(2, {"modelo": 300.0}, mejor_en_ranking=None, arrepentimiento_lista=120.0),
            _ciudad(3, {"modelo": 0.0}),
        ),
        semillas_probadas=3,
    )
    assert rep.con_el_mejor_en_ranking() == 2
    assert rep.de_lista() == [0.0, 120.0, 0.0]


def test_grado_del_error() -> None:
    assert grado_del_error(0.054, 0.147) == "Es menos que el error"
    assert grado_del_error(0.054, 0.073) == "Es del orden del error"
    assert grado_del_error(0.200, 0.073) == "Es más que el error"


def test_veredicto_del_sitio_1(resultado_chico: Resultado, decision_chica: Decision) -> None:
    res, an = resultado_chico, decision_chica.analisis
    assert an is not None
    v, con, inc = an.veredicto, an.contraste, an.incertidumbre
    ranking = list(res.mejores_margen)
    uno = ranking[0]
    assert v.sitio == uno
    assert v.puesto == con.puesto["modelo"]
    assert v.libres == len(verdad.libres(res))
    assert v.caida_venta == pytest.approx(1 - float(an.verdad.venta[uno]) / float(res.evaluacion.venta[uno]))
    assert v.arrepentimiento == pytest.approx(con.arrepentimiento("modelo"))
    assert v.arrepentimiento_esperado == inc.arrepentimiento_esperado
    mejor_del_ranking = max(float(an.verdad.margen[k]) for k in ranking)
    assert v.arrepentimiento_ranking == pytest.approx(mejor_del_ranking - float(an.verdad.margen[uno]))
    assert 0 <= v.arrepentimiento_ranking <= v.arrepentimiento + 1e-6
    assert v.arrepentimiento_lista == pytest.approx(con.margen_oraculo - mejor_del_ranking)
    assert (v.mejor_en_ranking is None) == (con.oraculo not in ranking)
    if v.mejor_en_ranking is not None:
        assert ranking[v.mejor_en_ranking - 1] == con.oraculo
        assert v.arrepentimiento_lista == pytest.approx(0.0, abs=1e-6)
    dentro = float(inc.venta_baja[uno]) <= float(an.verdad.venta[uno]) <= float(inc.venta_alta[uno])
    assert v.venta_en_intervalo == dentro


def test_veredicto_cuando_el_modelo_acierta(resultado_chico: Resultado, decision_chica: Decision) -> None:
    res = resultado_chico
    dec = _con_verdad(res, decision_chica, _verdad_igual_a_lo_estimado(res, decision_chica))
    an = dec.analisis
    assert an is not None
    v = an.veredicto
    assert (v.puesto, v.mejor_en_ranking) == (1, 1)
    assert v.caida_venta == 0.0
    assert v.arrepentimiento == v.arrepentimiento_ranking == v.arrepentimiento_lista == 0.0
    assert v.veces_esperado == 0.0
    assert sentencia(v) == "acierta"
    titular = bloque_titular(res, dec)
    assert "en esta ciudad, acierta**" in titular
    assert "| Dónde está el mejor de verdad | Es el sitio 1: " in titular
    assert f"**Recomendación: {RECOMENDACION}.**" in titular  # la recomendación no depende de cómo salió
    assert "**Contra la verdad de la simulación, el sitio 1 es el mejor.**" in bloque_recomendacion(res, dec)
    ingles = bloque_ingles(res, dec)
    assert "**In this city that pick is right**" in ingles
    assert RECOMENDACION_EN in ingles
    assert titulo_incertidumbre(an).endswith("y su margen verdadero cae dentro del rango")


def test_veredicto_cuando_el_sitio_1_sale_mal(resultado_chico: Resultado, decision_chica: Decision) -> None:
    res = resultado_chico
    dec = _con_verdad(res, decision_chica, _verdad_con_el_sitio_1_hundido(res, decision_chica))
    an = dec.analisis
    assert an is not None
    v = an.veredicto
    ranking = list(res.mejores_margen)
    assert v.puesto > 1
    assert v.mejor_en_ranking != 1
    assert v.caida_venta > 0.5
    assert not v.venta_en_intervalo
    assert not v.margen_en_intervalo
    # Entre los del ranking, los demás valen lo estimado: el mejor de verdad es el sitio 2.
    assert v.arrepentimiento_ranking == pytest.approx(float(res.margen[ranking[1]] - an.verdad.margen[ranking[0]]))
    assert v.veces_esperado is not None
    assert v.veces_esperado > 1
    titular = bloque_titular(res, dec)
    assert f"en esta ciudad, {sentencia(v)}**" in titular
    assert sentencia(v) != "acierta"
    assert f"queda {ordinal(v.puesto)} de {v.libres} hexágonos libres" in titular
    assert "la venta verdadera cae fuera del intervalo" in titular
    assert f"**Recomendación: {RECOMENDACION}.**" in titular
    detalle = bloque_recomendacion(res, dec)
    assert "no cubre la verdad**: la venta verdadera queda por debajo de su extremo bajo" in detalle
    assert "veces el arrepentimiento esperado que calcula el modelo" in detalle
    assert "Abrir en el sitio 1" not in detalle
    ingles = bloque_ingles(res, dec)
    assert "below the model's own" in ingles
    assert f"ranks {ordinal_en(v.puesto)} of {v.libres} free hexagons" in ingles
    assert "open at site 1" not in ingles
    assert "cae **fuera** de su intervalo" in bloque_incertidumbre(res, dec)
    assert titulo_incertidumbre(an).endswith("pero su margen verdadero cae fuera del rango")
    assert frase_veredicto(res, dec, negrita=False) == frase_veredicto(res, dec).replace("**", "")


def test_el_dato_de_campo_de_la_pagina_no_cambia(resultado_chico: Resultado, decision_chica: Decision) -> None:
    """``comparacion.dato_campo`` sigue saliendo igual; el README usa el error donde no hay tiendas."""
    dec = decision_chica
    assert dato_de_campo(resultado_chico, dec.sensibilidad, dec.comparacion.fichas) == dec.comparacion.dato_campo
    assert "donde no hay tiendas" not in dec.comparacion.dato_campo
    sin_analisis = replace(dec, analisis=None)
    assert dato_campo(resultado_chico, sin_analisis) == dec.comparacion.dato_campo


def test_sin_modelo_de_ventas_no_hay_veredicto(resultado_chico: Resultado, decision_chica: Decision) -> None:
    dec = replace(decision_chica, analisis=None)
    assert frase_veredicto(resultado_chico, dec) == ""
    assert "no hay verdad de la simulación" in bloque_titular(resultado_chico, dec)
    ingles = bloque_ingles(resultado_chico, dec)
    assert "open at site 1" in ingles
    assert "ground truth" not in ingles


def test_las_claves_del_veredicto_solo_se_agregan(resultado_chico: Resultado, decision_chica: Decision) -> None:
    """Dentro de ``verdad`` y ``replicas``: las claves de antes siguen todas, y lo nuevo es ``CLAVES_VEREDICTO``."""
    datos = geomodelo_json(resultado_chico, decision_chica)
    rutas = _rutas(datos["verdad"], "$.verdad") | _rutas(datos["replicas"], "$.replicas")
    assert rutas >= CLAVES_DE_ANTES
    # Lo que cuelga de una clave nueva, sea un objeto o una lista, va con ella.
    dentro = tuple(f"{c}{hijo}" for c in CLAVES_VEREDICTO for hijo in (".", "[]"))
    nuevas = {r for r in rutas - CLAVES_DE_ANTES if not r.startswith(dentro)}
    assert nuevas == CLAVES_VEREDICTO
    an = decision_chica.analisis
    assert an is not None
    v, rep = an.veredicto, an.replicas
    sitio = datos["verdad"]["sitio_1"]
    assert sitio["venta_en_intervalo"] is v.venta_en_intervalo
    assert sitio["margen_en_intervalo"] is v.margen_en_intervalo
    assert sitio["arrepentimiento_ranking"] == round(v.arrepentimiento_ranking)
    assert sitio["replicas_peores"] == rep.peores_que(v.arrepentimiento)
    assert datos["verdad"]["oraculo"]["puesto_ranking"] == v.mejor_en_ranking
    assert datos["verdad"]["recomendacion"] == frase_veredicto(resultado_chico, decision_chica, negrita=False)
    assert "**" not in datos["verdad"]["recomendacion"]
    assert datos["verdad"]["dato_campo"] == dato_campo(resultado_chico, decision_chica)
    assert datos["comparacion"]["dato_campo"] == decision_chica.comparacion.dato_campo
    n = len(rep.ciudades)
    for metodo in datos["replicas"]["metodos"]:
        duelo = (metodo["modelo_gana"], metodo["modelo_empata"], metodo["modelo_pierde"])
        assert duelo == rep.duelo("modelo", metodo["id"])
        assert sum(duelo) == len(metodo["valores"])
    propio = next(m for m in datos["replicas"]["metodos"] if m["id"] == "modelo")
    assert (propio["modelo_gana"], propio["modelo_empata"], propio["modelo_pierde"]) == (0, n, 0)
    lista = datos["replicas"]["lista_corta"]
    assert lista["sitios"] == len(resultado_chico.mejores_margen)
    assert lista["mejor_dentro"] == sum(p is not None for p in lista["puesto_mejor"])
    assert len(lista["valores"]) == len(lista["puesto_mejor"]) == n
    assert all(x >= 0 for x in lista["valores"])
    assert all(x == 0 for x, p in zip(lista["valores"], lista["puesto_mejor"], strict=True) if p is not None)
    assert {len(x) for x in datos["replicas"]["sitio_1"].values()} == {n}


def test_el_veredicto_en_las_salidas(resultado_chico: Resultado, decision_chica: Decision) -> None:
    an = decision_chica.analisis
    assert an is not None
    datos = analisis_json(resultado_chico, an)
    assert datos["verdad"]["sitio_1"]["venta_en_su_intervalo"] is an.veredicto.venta_en_intervalo
    assert datos["verdad"]["oraculo"]["puesto_en_el_ranking"] == an.veredicto.mejor_en_ranking
    assert datos["replicas"]["lista_corta"]["ciudades_con_el_mejor_dentro"] == an.replicas.con_el_mejor_en_ranking()
    gbm = next(m for m in datos["replicas"]["metodos"] if m["id"] == "gbm")
    assert (gbm["modelo_gana"], gbm["modelo_empata"], gbm["modelo_pierde"]) == an.replicas.duelo("modelo", "gbm")
    filas = filas_replicas(an)
    assert len(filas) == len(an.replicas.ciudades)
    for fila, c in zip(filas, an.replicas.ciudades, strict=True):
        assert fila["arrepentimiento_mejor_del_ranking_bs"] == round(c.arrepentimiento_lista)
        assert fila["venta_sitio_1_en_su_intervalo"] == ("sí" if c.venta_en_intervalo else "no")
        # Lo que deja de ganar el modelo se parte en dos: dentro del ranking y fuera de él.
        assert c.arrepentimiento["modelo"] == pytest.approx(c.arrepentimiento_ranking + c.arrepentimiento_lista)


def test_la_ciudad_del_readme_sale_mal_y_el_readme_lo_dice(completo: Resultado, decision: Decision) -> None:
    """La semilla publicada: el sitio 1 sale mal contra la verdad, y cada bloque del README lo dice."""
    an = decision.analisis
    assert an is not None
    v, rep, con = an.veredicto, an.replicas, an.contraste
    assert v.puesto > 3
    assert not v.venta_en_intervalo
    assert not v.margen_en_intervalo
    assert v.caida_venta > 0
    assert v.mejor_en_ranking is not None
    assert v.mejor_en_ranking > 1
    assert v.arrepentimiento_ranking == pytest.approx(v.arrepentimiento)  # el mejor de verdad está en el ranking
    assert v.veces_esperado is not None
    assert v.veces_esperado > 1
    n = len(rep.ciudades)

    titular = bloque_titular(completo, decision)
    assert "en esta ciudad, se equivoca**" in titular
    assert f"queda {ordinal(v.puesto)} de {v.libres} hexágonos libres" in titular
    assert f"el mejor de verdad es el sitio {v.mejor_en_ranking} de su ranking" in titular
    assert f"**Puesto {v.puesto} de {v.libres}** hexágonos libres" in titular
    assert "la venta verdadera cae fuera del intervalo de 90 %" in titular
    assert f"Elige el mejor de verdad en {rep.entre_primeros('modelo', 1)} de {n} ciudades" in titular
    assert f"en {rep.con_el_mejor_en_ranking()} de {n} ciudades" in titular

    ingles = bloque_ingles(completo, decision)
    assert "**In this city that pick is wrong**" in ingles
    assert f"ranks {ordinal_en(v.puesto)} of {v.libres} free hexagons" in ingles
    assert f"the true best site is site {v.mejor_en_ranking} in the model's ranking" in ingles
    assert "below the model's own 90 % prediction interval" in ingles
    assert "open at site 1" not in ingles
    assert "Within the model, site 1 stays the winner" in ingles
    assert "the model's error where the chain has no stores" in ingles

    detalle = bloque_recomendacion(completo, decision)
    assert "**Contra la verdad de la simulación, el sitio 1 sale mal.**" in detalle
    assert "**el intervalo de 90 % del propio modelo no cubre la verdad**" in detalle
    assert "Abrir en el sitio 1" not in detalle
    assert "Por qué gana en el modelo" in detalle
    assert f"{rep.peores_que(v.arrepentimiento)} de las {n}" in detalle

    # La caída que cambia la decisión se compara con el error donde no hay tiendas; la página conserva la suya.
    elegido = completo.validacion.elegido
    libre, loo = con.error[elegido].mape, completo.validacion.metricas[elegido].mape
    assert libre > 1.5 * loo
    campo = dato_campo(completo, decision)
    assert "Es menos que el error del modelo donde no hay tiendas (MAPE " in campo
    assert "con una tienda que no vio" in decision.comparacion.dato_campo
    assert campo in bloque_sensibilidad(completo, decision)
    assert "Eso es **dentro del modelo**" in bloque_sensibilidad(completo, decision)

    gana, empata, pierde = rep.duelo("modelo", "gbm")
    assert gana + empata + pierde == n
    assert gana <= pierde  # el boosting fijo empata o le gana al modelo que elige la validación
    assert float(np.mean(rep.de("gbm"))) < float(np.mean(rep.de("modelo")))
    contra_verdad = bloque_verdad(completo, decision)
    assert "no le gana a usar siempre el boosting: empata o pierde.**" in contra_verdad
    assert f"menos que el boosting fijo en {gana} ciudades, lo mismo en {empata} y más en {pierde}" in contra_verdad
    assert "**La lista corta.**" in contra_verdad
    assert "cae **fuera** del intervalo de 90 % del modelo" in contra_verdad

    linea_base = bloque_linea_base(completo, decision)
    assert "**Según el modelo** (cifras estimadas)" in linea_base
    assert "**Contra la verdad de la simulación** (cifras verdaderas)" in linea_base
    assert "| Margen verdadero (verdad de la simulación) |" in linea_base

    assert "**Lo esperado contra lo realizado.**" in bloque_incertidumbre(completo, decision)
    tecnicas = bloque_tecnicas(completo, decision)
    assert f"queda **{ordinal(v.puesto)} de {v.libres}**" in tecnicas
    assert f"le gana en {gana}, empata en {empata} y pierde en {pierde}" in tecnicas
    assert "cae **fuera**" in tecnicas
    assert titulo_incertidumbre(an).endswith("pero su margen verdadero cae fuera del rango")


def test_el_readme_abre_con_la_decision_y_no_repite_figuras() -> None:
    texto = (RAIZ / "README.md").read_text(encoding="utf-8")
    for nombre in BLOQUES:
        inicio, fin = marcas(nombre)
        assert texto.count(inicio) == texto.count(fin) == 1, nombre
    figuras = re.findall(r"!\[[^\]]*\]\(docs/img/([^)]+)\)", texto)
    assert sorted(figuras) == sorted({*FIGURAS, *FIGURAS_ANALISIS})  # cada figura, una sola vez
    # Primer pantallazo: título, insignia, un párrafo corto y el titular con la recomendación en español.
    titular = texto.index(marcas("titular")[0])
    assert len(texto[:titular].splitlines()) <= 10
    assert "**Recomendación: " in texto[titular : texto.index(marcas("titular")[1])]
    orden = [
        titular,
        texto.index("](docs/img/incertidumbre.png)"),
        texto.index("**In English.**"),
        texto.index(marcas("ingles")[0]),
        texto.index("## La pregunta"),
        texto.index(marcas("")[0]),
    ]
    assert orden == sorted(orden)
    assert "## Galería" not in texto
