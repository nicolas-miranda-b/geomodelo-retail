"""Bloques del README y del reporte con las cifras del análisis.

Incertidumbre, varias aperturas, explicación y el contraste con la verdad de la simulación,
incluidas las réplicas en otras ciudades. Igual que en ``reporte.py``, ninguna cifra ni frase está
escrita a mano: si cambian la semilla o los supuestos, cambian solas.
"""

from __future__ import annotations

import numpy as np

from geomodelo.comparacion import dato_de_campo
from geomodelo.decision import Analisis, Decision
from geomodelo.explicacion import CON_EFECTO
from geomodelo.formato import bs, decimal, miles, pct
from geomodelo.geo import zona
from geomodelo.linea_base import texto_regla_gasto
from geomodelo.pipeline import Resultado
from geomodelo.replicas import METODOS as METODOS_REPLICA
from geomodelo.replicas import NOMBRE_METODO as NOMBRE_METODO_REPLICA
from geomodelo.replicas import OtraGravedad, Replicas
from geomodelo.ventas import ATRIBUTOS, MODELOS, NOMBRE_MODELO, columna
from geomodelo.verdad import NOMBRE_METODO as NOMBRE_METODO_VERDAD
from geomodelo.verdad import libres
from geomodelo.veredicto import Veredicto

BAJO_INGRESO = 2.5  # centro de la curva en S del ingreso en la simulación (CENTRO_INGRESO)
PRIMEROS_VERDAD = 3  # el sitio 1 «sale mal» si de verdad no queda entre estos primeros
SIN_ANALISIS = "Esta corrida no tiene modelo de ventas: no hay análisis que informar."
# La recomendación no depende de cómo salió esta ciudad (en un proyecto real no se sabe): la sostienen
# las réplicas. Lo que cambia con la ciudad es el veredicto que la acompaña.
RECOMENDACION = (
    "usar el ranking del modelo como lista corta y verificar en campo la venta de cada finalista antes de firmar"
)
RECOMENDACION_EN = "use the model's ranking as a shortlist and verify each finalist's sales in the field before signing"


def _fila(*celdas: str) -> str:
    return "| " + " | ".join(celdas) + " |"


def _zona(res: Resultado, k: int) -> str:
    g = res.grilla
    return zona(float(g.lat[k]), float(g.lon[k]), res.params.centro)


def _millones(valor: float) -> str:
    return f"Bs {decimal(valor / 1e6, 2)} millones"


def _rango(bajo: float, alto: float) -> str:
    """«Bs 5,88 a 9,17 millones»."""
    return f"Bs {decimal(bajo / 1e6, 2)} a {decimal(alto / 1e6, 2)} millones"


def _cobertura_90(an: Analisis) -> tuple[float, float] | None:
    """Cobertura real del jackknife+ y del intervalo normal al nivel principal, en esta ciudad."""
    inc = an.incertidumbre
    for c in inc.cobertura:
        if abs(c.nivel - inc.nivel) < 1e-9:
            return c.jackknife, c.normal
    return None


def ordinal(n: int) -> str:
    """27 -> «27.º»."""
    return f"{miles(n)}.º"


def ordinal_en(n: int) -> str:
    """27 -> «27th»."""
    if n % 100 in (11, 12, 13):
        return f"{n:,}th"
    return f"{n:,}{ {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th') }"


def _de(n: int, total: int, verbo: str) -> str:
    """«Ninguna de las 30 deja», «Solo 1 de las 30 deja», «7 de las 30 dejan»."""
    if n == 0:
        return f"Ninguna de las {total} {verbo}"
    if n == 1:
        return f"Solo 1 de las {total} {verbo}"
    return f"{n} de las {total} {verbo}n"


def _mediana(rep: Replicas, metodo: str) -> str:
    """Lo que deja de ganar un método en la mediana de las ciudades: «Bs 108.293»."""
    return bs(float(np.median(rep.de(metodo))))


def _veces(que: str, n: int, total: int) -> str:
    """«no elige el mejor en ninguna de las 30» o «elige el mejor en 8 de las 30»."""
    return f"no {que} en ninguna de las {total}" if n == 0 else f"{que} en {n} de las {total}"


def _cobertura_media(rep: Replicas) -> float:
    """Qué parte de los hexágonos libres cubre el intervalo jackknife+, en promedio de las ciudades."""
    return float(np.mean([c.cobertura for c in rep.ciudades]))


def _si_la_gravedad(res: Resultado, o: OtraGravedad) -> str:
    """Lo que cambia de la gravedad del modelo: «el alcance real fuera de 5 km»."""
    partes = []
    if o.alcance_km != res.params.alcance_km:
        partes.append(f"el alcance real fuera de {decimal(o.alcance_km, 0)} km")
    if o.exponente != res.params.exponente_distancia:
        partes.append(f"el exponente real fuera {decimal(o.exponente, 1)}")
    return " y ".join(partes)


def peor_gravedad(an: Analisis) -> OtraGravedad | None:
    """La otra gravedad con que el modelo más deja de ganar, en la mediana de las ciudades."""
    return max(an.otras_gravedades, key=lambda o: float(np.median(o.replicas.de("modelo"))), default=None)


def frase_gasto_aqui(an: Analisis) -> str:
    """La regla de gasto por tienda contra el modelo, en esta ciudad."""
    con = an.contraste
    modelo, gasto = round(con.arrepentimiento("modelo")), round(con.arrepentimiento("regla_gasto"))
    if gasto < modelo:
        return (
            "**En esta ciudad pasa lo contrario: la regla de gasto por tienda elige mejor que el modelo**, y deja de "
            f"ganar {bs(gasto)} contra {bs(modelo)}."
        )
    if gasto == modelo:
        return f"En esta ciudad la regla de gasto por tienda deja de ganar lo mismo que el modelo ({bs(modelo)})."
    return f"En esta ciudad también elige mejor el modelo: {bs(modelo)} contra {bs(gasto)}."


def frase_gravedad(res: Resultado, an: Analisis) -> str:
    """La ventaja del modelo: conoce la gravedad que generó las ventas. Y cuánto pierde sin ella."""
    peor = peor_gravedad(an)
    if peor is None:
        return ""
    rep, p = peor.replicas, res.params
    n = len(rep.ciudades)
    return (
        "**El modelo juega con ventaja:** usa la misma gravedad con que se simularon las ventas (alcance de "
        f"{decimal(p.alcance_km, 0)} km, exponente {decimal(p.exponente_distancia, 0)}), y en un caso real nadie la "
        f"conoce. Si {_si_la_gravedad(res, peor)} y el modelo no lo supiera, dejaría de ganar una mediana de "
        f"{_mediana(rep, 'modelo')} y {_veces('acertaría el mejor sitio', rep.entre_primeros('modelo', 1), n)} "
        "ciudades."
    )


def sentencia(v: Veredicto) -> str:
    """Cómo le fue al sitio 1 contra la verdad: «acierta», «queda cerca» o «se equivoca»."""
    if v.puesto == 1:
        return "acierta"
    return "queda cerca" if v.puesto <= PRIMEROS_VERDAD else "se equivoca"


def _diferencia(v: Veredicto) -> str:
    """La venta verdadera del sitio 1 contra la estimada: «un 23 % menos que lo estimado»."""
    if round(100 * abs(v.caida_venta)) == 0:
        return "lo estimado"
    return f"un {pct(abs(v.caida_venta), 0)} {'menos' if v.caida_venta > 0 else 'más'} que lo estimado"


def _vende(v: Veredicto) -> str:
    """«vende un 23 % menos que lo estimado»."""
    return f"vende {_diferencia(v)}"


def _donde_el_mejor(res: Resultado, v: Veredicto) -> str:
    """«es el sitio 5 de su ranking» o «no está entre los 10 de su ranking»."""
    if v.mejor_en_ranking is not None:
        return f"es el sitio {v.mejor_en_ranking} de su ranking"
    return f"no está entre los {len(res.mejores_margen)} de su ranking"


def frase_veredicto(res: Resultado, dec: Decision, negrita: bool = True) -> str:
    """La recomendación en tres frases: qué elige el modelo, cómo le va contra la verdad y qué hacer con eso."""
    an = dec.analisis
    if an is None:
        return ""
    v, rep = an.veredicto, an.replicas
    lugar = _zona(res, v.sitio).lower()
    if v.puesto == 1:
        texto = (
            f"**El modelo elige el sitio 1 ({lugar}) y, en esta ciudad, acierta**: contra la verdad de la simulación "
            f"ese sitio {_vende(v)} y es el mejor de los {miles(v.libres)} hexágonos libres."
        )
    else:
        texto = (
            f"**El modelo elige el sitio 1 ({lugar}) y, en esta ciudad, {sentencia(v)}**: contra la verdad de la "
            f"simulación ese sitio {_vende(v)} y queda {ordinal(v.puesto)} de {miles(v.libres)} hexágonos libres; el "
            f"mejor de verdad {_donde_el_mejor(res, v)}."
        )
    texto += f" **Recomendación: {RECOMENDACION}.**"
    if rep.ciudades:
        texto += (
            f" En {len(rep.ciudades)} ciudades simuladas, decidir con el modelo deja de ganar una mediana de "
            f"{bs(float(np.median(rep.de('modelo'))))} al mes frente al mejor sitio de verdad"
        )
        if rep.de("regla"):
            texto += f"; con la regla simple, {bs(float(np.median(rep.de('regla'))))}"
        texto += f"; con la regla de gasto por tienda, {_mediana(rep, 'regla_gasto')}. {frase_gasto_aqui(an)}"
        if ventaja := frase_gravedad(res, an):
            texto += f" {ventaja}"
    return texto if negrita else texto.replace("**", "")


def bloque_titular(res: Resultado, dec: Decision) -> str:
    """Lo primero que se lee: la recomendación con su veredicto y la tabla titular."""
    an = dec.analisis
    if an is None:
        uno = res.mejores_margen[0]
        return (
            f"**El modelo elige el sitio 1 ({_zona(res, uno).lower()})**, con un margen de contribución estimado de "
            f"{bs(float(res.margen[uno]))} al mes. Esta corrida no tiene modelo de ventas: no hay verdad de la "
            "simulación contra la que medir la decisión."
        )
    v, inc, con, rep = an.veredicto, an.incertidumbre, an.contraste, an.replicas
    uno = v.sitio
    if v.mejor_en_ranking == 1:
        mejor = f"Es el sitio 1: {bs(con.margen_oraculo)} al mes"
    elif v.mejor_en_ranking is not None:
        mejor = (
            f"Sitio {v.mejor_en_ranking} del ranking del modelo ({_zona(res, con.oraculo).lower()}): "
            f"{bs(con.margen_oraculo)} al mes"
        )
    else:
        mejor = (
            f"Fuera de los {len(res.mejores_margen)} del ranking del modelo ({_zona(res, con.oraculo).lower()}): "
            f"{bs(con.margen_oraculo)} al mes"
        )
    filas = [
        _fila("", "Esta corrida"),
        "|---|---|",
        _fila(
            "Sitio que elige el modelo",
            f"Sitio 1 ({_zona(res, uno).lower()}): margen estimado de **{bs(float(res.margen[uno]))} al mes**",
        ),
        _fila(
            "Probabilidad de que sea el mejor",
            f"{pct(inc.prob_primero[0], 0)} de ser el mejor de los {len(inc.sitios)} del ranking; "
            f"{pct(inc.prob_primeros[0], 0)} de quedar entre los 3 primeros",
        ),
        _fila(
            "Contra la verdad de la simulación",
            f"**Puesto {miles(v.puesto)} de {miles(v.libres)}** hexágonos libres: margen verdadero de "
            f"{bs(float(an.verdad.margen[uno]))} al mes; la venta verdadera cae "
            f"{'dentro' if v.venta_en_intervalo else 'fuera'} del intervalo de {pct(inc.nivel, 0)}",
        ),
        _fila("Dónde está el mejor de verdad", mejor),
    ]
    if rep.ciudades:
        n = len(rep.ciudades)
        mediana = f"Modelo: **{bs(float(np.median(rep.de('modelo'))))} al mes**"
        if rep.de("regla"):
            mediana += f"; regla simple: {bs(float(np.median(rep.de('regla'))))}"
        mediana += f"; regla de gasto por tienda: {_mediana(rep, 'regla_gasto')}"
        peor = peor_gravedad(an)
        otra = (
            [
                _fila(
                    f"Si {_si_la_gravedad(res, peor)}, y no de {decimal(res.params.alcance_km, 0)} km"
                    if peor.exponente == res.params.exponente_distancia
                    else f"Si {_si_la_gravedad(res, peor)}",
                    f"El modelo deja de ganar **{_mediana(peor.replicas, 'modelo')} al mes**, "
                    f"{_veces('elige el mejor de verdad', peor.replicas.entre_primeros('modelo', 1), n)} y sus "
                    f"intervalos de {pct(inc.nivel, 0)} cubren {pct(_cobertura_media(peor.replicas), 0)}",
                )
            ]
            if peor is not None
            else []
        )
        filas += [
            _fila(f"En {n} ciudades simuladas, lo que se deja de ganar (mediana)", mediana),
            _fila(
                "Cuántas veces acierta el modelo",
                f"Elige el mejor de verdad en {rep.entre_primeros('modelo', 1)} de {n} ciudades; uno de los 3 "
                f"mejores, en {rep.entre_primeros('modelo', 3)}",
            ),
            _fila(
                "El ranking como lista corta",
                f"El mejor de verdad está entre los {len(res.mejores_margen)} del ranking en "
                f"{rep.con_el_mejor_en_ranking()} de {n} ciudades; abriendo el mejor de esos "
                f"{len(res.mejores_margen)} se dejaría de ganar una mediana de "
                f"{bs(float(np.median(rep.de_lista())))} al mes",
            ),
            *otra,
        ]
    return "\n".join([frase_veredicto(res, dec), "", *filas])


def dato_campo(res: Resultado, dec: Decision) -> str:
    """«Qué dato de campo cambiaría la decisión», comparado con el error que corresponde a un local nuevo.

    Con el análisis, el error contra la verdad de la simulación en los hexágonos sin tienda; sin él, la frase
    de ``comparacion.py`` (el error dejando una tienda fuera).
    """
    an = dec.analisis
    if an is None:
        return dec.comparacion.dato_campo
    error = an.contraste.error[res.validacion.elegido]
    return dato_de_campo(res, dec.sensibilidad, dec.comparacion.fichas, error_libres=error)


def nota_sensibilidad(dec: Decision) -> str:
    """Los escenarios de la sensibilidad son dentro del modelo: lo que dice la verdad del sitio 1."""
    an = dec.analisis
    if an is None:
        return ""
    v = an.veredicto
    verdad = (
        f"el sitio 1 es el mejor de los {miles(v.libres)} hexágonos libres"
        if v.puesto == 1
        else f"el sitio 1 queda {ordinal(v.puesto)} de {miles(v.libres)} hexágonos libres"
    )
    return (
        " Eso es **dentro del modelo**: los escenarios mueven supuestos (alquiler, gasto, exponente de Huff), no el "
        f"error de la venta estimada de cada sitio. Contra la verdad de la simulación, {verdad} (ver «Contra la "
        "verdad de la simulación»)."
    )


def linea_base_verdad(dec: Decision) -> tuple[str, str] | None:
    """La regla simple contra el modelo con cifras verdaderas: la fila de la tabla y el párrafo.

    La tabla de la línea base es toda estimada por el modelo; esto es lo mismo medido contra la verdad de
    la simulación, para que no se lea una cifra por la otra.
    """
    an, base = dec.analisis, dec.linea_base
    if an is None or base is None or "regla" not in an.contraste.elegido:
        return None
    con = an.contraste
    ventaja = con.margen["modelo"] - con.margen["regla"]
    fila = _fila(
        "Margen verdadero (verdad de la simulación)",
        bs(con.margen["regla"]),
        bs(con.margen["regla_gasto"]),
        bs(con.margen["modelo"]),
    )
    if round(ventaja) >= 0:
        compara = (
            f"la ventaja verdadera del sitio del modelo sobre el de la regla es de **{bs(ventaja)} al mes**; la "
            f"estimada, {bs(base.perdida_mes)}"
        )
    else:
        compara = (
            f"de verdad, el sitio de la regla deja **{bs(-ventaja)} más al mes** que el del modelo, que estimaba una "
            f"ventaja de {bs(base.perdida_mes)}"
        )
    parrafo = (
        "**Contra la verdad de la simulación** (cifras verdaderas), el sitio de la regla deja "
        f"{bs(con.margen['regla'])} al mes (puesto {miles(con.puesto['regla'])} de {miles(base.libres)}) y el del "
        "modelo, "
        f"{bs(con.margen['modelo'])} (puesto {miles(con.puesto['modelo'])}): {compara}. Frente al mejor sitio de "
        f"verdad, la regla deja de ganar {bs(con.arrepentimiento('regla'))} y el modelo, "
        f"{bs(con.arrepentimiento('modelo'))} (ver «Contra la verdad de la simulación»)."
    )
    segunda = f"**La segunda regla es más difícil de ganar** ({texto_regla_gasto(base)}). {frase_gasto_aqui(an)}"
    if an.replicas.ciudades:
        rep = an.replicas
        gana, empata, pierde = rep.duelo("modelo", "regla_gasto")
        segunda += (
            f" En la mediana de {len(rep.ciudades)} ciudades simuladas, el modelo deja de ganar "
            f"{_mediana(rep, 'modelo')} y esta regla, {_mediana(rep, 'regla_gasto')}: ciudad por ciudad, el modelo "
            f"elige mejor en {gana}, igual en {empata} y peor en {pierde}."
        )
    return fila, f"{parrafo}\n\n{segunda}"


def _contra_esperado(v: Veredicto) -> str:
    """El arrepentimiento realizado entre los del ranking, contra el esperado: «5,0 veces el ... (Bs 107.369)»."""
    veces = v.veces_esperado
    if veces is None:
        return ""
    esperado = f"el arrepentimiento esperado que calcula el modelo ({bs(v.arrepentimiento_esperado)})"
    return f"{decimal(veces, 1)} veces {esperado}" if veces > 1 else f"menos que {esperado}"


def _intervalo_del_sitio(res: Resultado, an: Analisis) -> str:
    """Si el intervalo del sitio 1 cubre su venta y su margen verdaderos, y por qué lado se escapan."""
    v, inc, ver = an.veredicto, an.incertidumbre, an.verdad
    uno = v.sitio
    nivel = pct(inc.nivel, 0)
    if v.venta_en_intervalo and v.margen_en_intervalo:
        return f"dentro del intervalo de {nivel} del modelo"
    abajo = float(ver.venta[uno]) < float(inc.venta_baja[uno])
    return (
        f"**el intervalo de {nivel} del propio modelo no cubre la verdad**: la venta verdadera queda por "
        f"{'debajo' if abajo else 'encima'} de su extremo {'bajo' if abajo else 'alto'} "
        f"({_millones(float(inc.venta_baja[uno] if abajo else inc.venta_alta[uno]))}) y el margen verdadero, por "
        f"{'debajo' if abajo else 'encima'} de {bs(float(inc.margen_bajo[uno] if abajo else inc.margen_alto[uno]))}"
    )


def parrafos_recomendacion(res: Resultado, dec: Decision) -> list[str]:
    """«Cuánto creerle», el sitio 1 contra la verdad y las otras ciudades, para el bloque principal del README."""
    an = dec.analisis
    if an is None:
        return []
    inc, rep, v, ver, con = an.incertidumbre, an.replicas, an.veredicto, an.verdad, an.contraste
    uno = v.sitio
    creer = (
        f"**Cuánto creerle.** La venta nueva del sitio 1 está, con un {pct(inc.nivel, 0)} de confianza nominal, entre "
        f"Bs {decimal(float(inc.venta_baja[uno]) / 1e6, 2)} y {decimal(float(inc.venta_alta[uno]) / 1e6, 2)} "
        "millones al mes (jackknife+), y su margen entre "
        f"{bs(float(inc.margen_bajo[uno]))} y {bs(float(inc.margen_alto[uno]))}. En "
        f"{miles(res.params.analisis.simulaciones)} escenarios es el mejor de los {len(inc.sitios)} sitios del ranking "
        f"en el {pct(inc.prob_primero[0], 0)} y queda entre los 3 primeros en el {pct(inc.prob_primeros[0], 0)}: es la "
        "mejor apuesta del modelo, no una certeza."
    )
    titulo = {
        "acierta": "el sitio 1 es el mejor",
        "queda cerca": "el sitio 1 queda cerca del mejor",
        "se equivoca": "el sitio 1 sale mal",
    }[sentencia(v)]
    verdad = (
        f"**Contra la verdad de la simulación, {titulo}.** Vendería {bs(float(ver.venta[uno]))} al mes, "
        f"{_diferencia(v)}: {_intervalo_del_sitio(res, an)}. Dejaría {bs(float(ver.margen[uno]))} al mes"
    )
    if v.puesto == 1:
        verdad += f": es el mejor de los {miles(v.libres)} hexágonos libres."
    else:
        verdad += f": puesto {miles(v.puesto)} de {miles(v.libres)} hexágonos libres."
        quiebre = dec.sensibilidad.mas_cercano()
        if (
            quiebre is not None
            and quiebre.factor == "venta_sitio"
            and quiebre.multiplicador is not None
            and v.caida_venta > 1 - quiebre.multiplicador
        ):
            verdad += (
                f" La caída es más que el {pct(1 - quiebre.multiplicador)} que cambiaría la decisión: el dato de campo "
                "de arriba es justo el que habría evitado el error."
            )
        verdad += f" El mejor de verdad ({bs(con.margen_oraculo)}) {_donde_el_mejor(res, v)}"
        if v.mejor_en_ranking is not None:
            verdad += f": con el sitio 1 se dejan de ganar {bs(v.arrepentimiento)} al mes"
            if esperado := _contra_esperado(v):
                verdad += f", {esperado}"
        else:
            verdad += (
                f": con el sitio 1 se dejan de ganar {bs(v.arrepentimiento)} al mes "
                f"({bs(v.arrepentimiento_ranking)} frente al mejor de verdad del ranking"
            )
            if esperado := _contra_esperado(v):
                verdad += f", {esperado}"
            verdad += ")"
        verdad += "."
    parrafos = [creer, verdad]
    if rep.ciudades:
        n = len(rep.ciudades)
        otras = (
            f"**En otras ciudades.** Una ciudad es un solo sorteo. Repetida en {n} ciudades simuladas y medida contra "
            "la verdad de la simulación, la decisión del modelo deja de ganar una mediana de "
            f"{bs(float(np.median(rep.de('modelo'))))} al mes frente al mejor sitio"
        )
        if rep.de("regla"):
            otras += f"; la regla simple, {bs(float(np.median(rep.de('regla'))))}"
        otras += f"; la de gasto por tienda, {_mediana(rep, 'regla_gasto')}"
        otras += (
            f". El modelo elige el mejor de verdad en {rep.entre_primeros('modelo', 1)} de {n} y uno de los 3 mejores "
            f"en {rep.entre_primeros('modelo', 3)}. {_esta_ciudad(an)} (ver «Contra la verdad de la simulación»)."
        )
        if ventaja := frase_gravedad(res, an):
            otras += f" {ventaja}"
        parrafos.append(otras)
    return parrafos


def _esta_ciudad(an: Analisis) -> str:
    """Dónde queda esta ciudad entre las réplicas: «Solo 1 de las 30 deja de ganar más que esta: es un mal sorteo»."""
    rep, v = an.replicas, an.veredicto
    n = len(rep.ciudades)
    peores = rep.peores_que(v.arrepentimiento)
    frase = f"{_de(peores, n, 'deja')} de ganar más que esta ciudad ({bs(v.arrepentimiento)})"
    if 10 * peores <= n:
        frase += ": es un mal sorteo, no el caso típico"
    return frase


def bloque_incertidumbre(res: Resultado, dec: Decision) -> str:
    an = dec.analisis
    if an is None:
        return SIN_ANALISIS
    inc = an.incertidumbre
    n = len(res.validacion.observada)
    lineas = [
        f"Intervalos de predicción **jackknife+** al {pct(inc.nivel, 0)} con los {n} modelos de la validación dejando "
        f"una tienda fuera, y {miles(res.params.analisis.simulaciones)} escenarios para la probabilidad de que cada "
        "sitio del ranking sea el mejor. Canibalización y alquiler fijos. Bs al mes.",
        "",
        _fila(
            "#",
            "Zona",
            "Venta nueva",
            f"Intervalo de {pct(inc.nivel, 0)}",
            "Margen",
            f"Intervalo de {pct(inc.nivel, 0)}",
            "El mejor",
            "Entre los 3 mejores",
        ),
        "|---:|---|---:|---:|---:|---:|---:|---:|",
    ]
    for i, k in enumerate(inc.sitios):
        lineas.append(
            _fila(
                str(i + 1),
                _zona(res, k),
                bs(float(res.evaluacion.venta[k])),
                _rango(float(inc.venta_baja[k]), float(inc.venta_alta[k])),
                bs(float(res.margen[k])),
                f"{bs(float(inc.margen_bajo[k]))} a {bs(float(inc.margen_alto[k]))}",
                pct(inc.prob_primero[i], 0),
                pct(inc.prob_primeros[i], 0),
            )
        )
    lineas += [
        "",
        f"Elegir el sitio 1 deja de ganar, en promedio sobre los escenarios, **{bs(inc.arrepentimiento_esperado)} al "
        "mes** frente al mejor sitio de cada escenario (arrepentimiento esperado): es lo que valdría saber la venta "
        "de antemano, el techo de lo que conviene gastar en estudios de campo de estos sitios.",
        "",
        *_esperado_y_realizado(res, an),
    ]
    if inc.cobertura:
        candidatos = libres(res)
        lineas += [
            "",
            f"**Calibración fuera de muestra.** Fracción de los {miles(len(candidatos))} hexágonos libres cuya venta "
            "verdadera (la de la simulación) cae dentro de su intervalo, contra un intervalo normal con el desvío de "
            "los residuos dejando una tienda fuera (línea base):",
            "",
            _fila("Nivel nominal", "Jackknife+", "Ancho mediano", "Normal (línea base)", "Ancho mediano"),
            "|---:|---:|---:|---:|---:|",
            *(
                _fila(
                    pct(c.nivel, 0),
                    pct(c.jackknife, 0),
                    f"{pct(c.ancho_jackknife, 0)} de la venta",
                    pct(c.normal, 0),
                    f"{pct(c.ancho_normal, 0)} de la venta",
                )
                for c in inc.cobertura
            ),
        ]
        coberturas = [c.cobertura for c in an.replicas.ciudades]
        principal = _cobertura_90(an)
        if principal is not None:
            jk, normal = principal
            frase = (
                f"Al {pct(inc.nivel, 0)} nominal, jackknife+ cubre {pct(jk, 0)} en esta ciudad"
                + (
                    f" y {pct(float(np.mean(coberturas)), 0)} en promedio de {len(coberturas)} ciudades simuladas "
                    f"(entre {pct(min(coberturas), 0)} y {pct(max(coberturas), 0)})"
                    if coberturas
                    else ""
                )
                + f"; el intervalo normal, {pct(normal, 0)} en esta ciudad."
            )
            if jk < inc.nivel - 0.05:
                frase += (
                    " **Los intervalos cubren menos de lo que dicen.** La garantía de jackknife+ supone que un local "
                    "nuevo se parece a las tiendas con que aprende el modelo, y muchos candidatos están en barrios "
                    "donde la cadena no tiene tiendas (ver «Por qué el modelo estima lo que estima»): ahí el error es "
                    "sistemático, no ruido."
                )
            lineas += ["", frase]
    return "\n".join(lineas)


def _esperado_y_realizado(res: Resultado, an: Analisis) -> list[str]:
    """El arrepentimiento esperado contra el realizado y el intervalo del sitio 1 contra su verdad."""
    v, inc, ver, rep = an.veredicto, an.incertidumbre, an.verdad, an.replicas
    uno, n, m = v.sitio, len(rep.ciudades), len(inc.sitios)
    realizado = (
        f"**Lo esperado contra lo realizado.** Contra la verdad de la simulación, el sitio 1 deja de ganar "
        f"{bs(v.arrepentimiento_ranking)} al mes frente al mejor de los {m} del ranking"
    )
    if esperado := _contra_esperado(v):
        realizado += f": {esperado}"
    realizado += "."
    if n:
        medio = float(np.mean([c.arrepentimiento_ranking for c in rep.ciudades]))
        medio_esperado = float(np.mean([c.arrepentimiento_esperado for c in rep.ciudades]))
        supera = sum(1 for c in rep.ciudades if round(c.arrepentimiento_ranking) > round(c.arrepentimiento_esperado))
        razon = medio / medio_esperado if medio_esperado > 0 else float("inf")
        if razon > 1.5:
            lectura = "en promedio, lo esperado se queda corto"
        elif razon < 1 / 1.5:
            lectura = "en promedio, lo esperado exagera"
        else:
            lectura = "en promedio lo esperado es del orden de lo realizado, pero no avisa cuándo toca un mal sorteo"
        realizado += (
            f" En las {n} ciudades simuladas lo realizado promedia {bs(medio)} contra {bs(medio_esperado)} esperados, "
            f"y lo supera en {supera}: {lectura}. Los dos se miden solo entre los {m} del ranking: frente al mejor "
            f"hexágono libre, lo que se deja de ganar promedia {bs(float(np.mean(rep.de('modelo'))))}."
        )
    cubre = v.venta_en_intervalo and v.margen_en_intervalo
    intervalo = (
        f"**El intervalo del sitio 1.** La venta verdadera del sitio 1 ({bs(float(ver.venta[uno]))}) cae "
        f"**{'dentro' if cubre else 'fuera'}** de su intervalo de {pct(inc.nivel, 0)} "
        f"({_rango(float(inc.venta_baja[uno]), float(inc.venta_alta[uno]))}), y su margen verdadero "
        f"({bs(float(ver.margen[uno]))}), {'dentro' if cubre else 'fuera'} del suyo."
    )
    if n:
        cubiertas = sum(1 for c in rep.ciudades if c.venta_en_intervalo)
        intervalo += (
            f" En las {n} ciudades simuladas, el intervalo del sitio 1 cubre su venta verdadera en {cubiertas} "
            f"({pct(cubiertas / n, 0)}; el nivel nominal es {pct(inc.nivel, 0)})."
        )
    return [realizado, "", intervalo]


def bloque_aperturas(res: Resultado, dec: Decision) -> str:
    an = dec.analisis
    if an is None:
        return SIN_ANALISIS
    plan = an.plan
    ultimo = plan.ingenuo[-1]
    lineas = [
        f"El ranking son alternativas. Si se abren varios locales, se quitan venta entre ellos: abrir los "
        f"{ultimo.aperturas} primeros del ranking deja **{bs(ultimo.valor)} al mes**, no los "
        f"{bs(ultimo.suma_individual)} "
        f"que suman sus márgenes en la tabla. El **plan conjunto** (greedy: cada apertura se elige con las anteriores "
        f"ya abiertas, recalculando Huff con la red ampliada) deja **{bs(ultimo.greedy)}**. De sus "
        f"{len(plan.pasos)} aperturas, {plan.convienen} suman margen.",
        "",
        _fila(
            "Aperturas",
            "Suma de la tabla (lo que se cree)",
            "Los primeros del ranking, juntos",
            "Plan conjunto (greedy)",
            "Plan conjunto, verdad de la simulación",
        ),
        "|---:|---:|---:|---:|---:|",
    ]
    for x, paso in zip(plan.ingenuo, plan.pasos, strict=False):
        verdad = bs(paso.acumulado_verdadero) if paso.acumulado_verdadero is not None else "—"
        lineas.append(_fila(str(x.aperturas), bs(x.suma_individual), bs(x.valor), f"**{bs(x.greedy)}**", verdad))
    lineas += [
        "",
        "**El plan, en orden** (margen que suma cada apertura con las anteriores ya abiertas):",
        "",
        _fila(
            "#", "Zona", "Puesto en el ranking individual", "Margen si se abriera solo", "Margen que suma en el plan"
        ),
        "|---:|---|---:|---:|---:|",
    ]
    for i, p in enumerate(plan.pasos, start=1):
        puesto = str(res.mejores_margen.index(p.sitio) + 1) if p.sitio in res.mejores_margen else "—"
        lineas.append(_fila(str(i), _zona(res, p.sitio), puesto, bs(float(res.margen[p.sitio])), bs(p.marginal)))
    if plan.exacto:
        lineas += [
            "",
            f"**Greedy contra el óptimo exacto.** En una instancia chica (los {len(plan.instancia)} mejores hexágonos "
            "por margen individual) se enumeran todos los planes y se compara el mejor con el greedy sobre los mismos "
            "candidatos:",
            "",
            _fila("Aperturas", "Planes enumerados", "Greedy", "Óptimo", "Brecha"),
            "|---:|---:|---:|---:|---:|",
        ]
        for e in plan.exacto:
            brecha = (e.optimo - e.greedy) / e.optimo if e.optimo else 0.0
            lineas.append(
                _fila(str(e.aperturas), miles(e.planes), bs(e.greedy), bs(e.optimo), pct(brecha, 1) if brecha else "0")
            )
        peor = max(plan.exacto, key=lambda e: e.optimo - e.greedy)
        if peor.optimo > peor.greedy:
            lineas += [
                "",
                f"El greedy no es óptimo siempre: con {peor.aperturas} aperturas queda a "
                f"{bs(peor.optimo - peor.greedy)} "
                f"al mes del mejor plan de la instancia ({pct((peor.optimo - peor.greedy) / peor.optimo, 1)}). Sobre "
                f"todos los hexágonos, el greedy de {peor.aperturas} aperturas deja "
                f"{bs(plan.pasos[peor.aperturas - 1].acumulado)}: más que el óptimo de la instancia, porque el mejor "
                "complemento de un plan no tiene por qué estar entre los mejores sitios solos.",
            ]
        else:
            lineas += ["", "En la instancia, el greedy encuentra el óptimo exacto en todos los tamaños de plan."]
    return "\n".join(lineas)


def bloque_explicacion(res: Resultado, dec: Decision) -> str:
    an = dec.analisis
    if an is None:
        return SIN_ANALISIS
    ex = an.explicacion
    lineas = [
        f"**Importancia por permutación dejando una tienda fuera** (cuánto sube el MAPE de {pct(ex.mape_base)} al "
        "barajar cada atributo entre las tiendas, con los modelos que no vieron cada tienda), contra la importancia "
        "por reducción de impureza del boosting (medida sobre las mismas tiendas de entrenamiento):",
        "",
        _fila("Atributo", "Sube el MAPE", "Impureza", "¿Tiene efecto en la simulación?"),
        "|---|---:|---:|:-:|",
    ]
    for imp in ex.importancia:
        impureza = decimal(imp.impureza, 2) if imp.impureza is not None else "—"
        signo = "+" if imp.aumento_mape >= 0 else "−"
        lineas.append(
            _fila(
                f"`{imp.atributo}`",
                f"{signo}{decimal(abs(100 * imp.aumento_mape), 1)} pp (± {decimal(100 * imp.desvio, 1)})",
                impureza,
                "sí" if imp.atributo in CON_EFECTO else "no",
            )
        )
    espurios = [imp for imp in ex.importancia[:4] if imp.atributo not in CON_EFECTO]
    con_efecto = [imp.atributo for imp in ex.importancia[:3] if imp.atributo in CON_EFECTO]
    frase = (
        f"De los tres atributos que más pesan con tiendas que el modelo no vio, "
        f"{_y([f'`{a}`' for a in con_efecto])} {'es un efecto' if len(con_efecto) == 1 else 'son efectos'} de la "
        "simulación"
        if con_efecto
        else "Ninguno de los tres atributos que más pesan tiene efecto en la simulación"
    )
    if espurios:
        frase += (
            f"; pero `{espurios[0].atributo}`, que no tiene ninguno, sube el MAPE "
            f"{decimal(100 * espurios[0].aumento_mape, 1)} puntos: con {len(res.validacion.observada)} tiendas, una "
            "correlación espuria que el modelo usa"
        )
    lineas += ["", frase + "."]
    ingreso = next((d for d in ex.dependencia if d.atributo == "ingreso_1500m"), None)
    if ingreso is not None:
        j = int(np.argmin(np.abs(ingreso.valores - ingreso.rango_libres[0])))
        brecha = float(np.exp(ingreso.modelo[j] - ingreso.verdad[j]) - 1)
        corte = BAJO_INGRESO
        abajo = int((columna(res.atributos_propias, "ingreso_1500m") < corte).sum())
        candidatos = libres(res)
        bajos = int((columna(res.atributos_candidatos, "ingreso_1500m")[candidatos] < corte).sum())
        comparados = res.mejores_margen[: res.params.n_comparar]
        en_zona = sum(1 for k in comparados if res.atributos_candidatos[k, ATRIBUTOS.index("ingreso_1500m")] < corte)
        frase = (
            f"**Dependencia parcial.** De las {len(res.validacion.observada)} tiendas, {abajo} están en barrios con "
            f"índice de ingreso menor que {decimal(corte, 1)}, contra {miles(bajos)} de los {miles(len(candidatos))} "
            f"hexágonos libres. Con el índice en {decimal(float(ingreso.valores[j]), 1)}, el modelo "
            f"{'sobreestima' if brecha > 0 else 'subestima'} la venta en {pct(abs(brecha), 0)} frente a la regla de la "
            "simulación"
        )
        if abs(brecha) > 0.1:
            frase += ": donde no hay tiendas, extrapola plano lo que vio en las de ingreso más bajo"
        if en_zona:
            frase += (
                f". {en_zona} de los {len(comparados)} sitios comparados están en esa zona (ver «Contra la verdad "
                "de la simulación»)"
            )
        lineas += ["", frase + "."]
    c = ex.cascada
    lineas += [
        "",
        f"**Cascada del sitio 1.** A {decimal(res.params.alcance_km, 0)} km del sitio 1 se gastan "
        f"{_millones(c['gasto'])} al mes en la categoría. Con el local abierto, {_millones(-c['competencia'])} se "
        f"compran en la competencia, {_millones(-c['fuga'])} se fugan a otros canales y {_millones(-c['propias'])} "
        f"siguen en las tiendas propias: el local nuevo se queda con {_millones(c['huff'])} (Huff). El modelo de "
        f"ventas le suma {_millones(c['correccion'])} (venta nueva: {_millones(c['venta'])}) y la canibalización le "
        f"resta {_millones(-c['canibalizacion'])}: venta neta, **{_millones(c['neta'])}**.",
    ]
    return "\n".join(lineas)


def bloque_verdad(res: Resultado, dec: Decision) -> str:
    an = dec.analisis
    if an is None:
        return SIN_ANALISIS
    con, ver, rep = an.contraste, an.verdad, an.replicas
    v = res.validacion
    candidatos = libres(res)
    con_venta = int((res.evaluacion.venta_huff[candidatos] > 0).sum())
    sitio = res.mejores_margen[0]
    lineas = [
        "**Error fuera de muestra.** Venta nueva estimada por cada modelo (entrenado con todas las tiendas) contra la "
        f"verdadera, en los {miles(con_venta)} hexágonos libres con alguien al alcance:",
        "",
        _fila("Modelo", "MAPE en hexágonos libres", "Sesgo", "MAPE dejando una tienda fuera"),
        "|---|---:|---:|---:|",
        *(
            _fila(
                NOMBRE_MODELO[m],
                pct(con.error[m].mape),
                pct(con.error[m].sesgo, signo=True),
                pct(v.metricas[m].mape),
            )
            for m in MODELOS
        ),
        "",
        f"El error del modelo elegido en locales que no existen es "
        f"{decimal(con.error[v.elegido].mape / v.metricas[v.elegido].mape, 1)} "
        "veces el que promete la validación dejando una tienda fuera, y con sesgo hacia arriba: las tiendas no son una "
        "muestra de la ciudad (están más cerca del centro y en barrios de más ingreso) y la validación solo mide "
        "dentro de ese rango.",
        "",
        f"**El sitio 1, de verdad.** Estimado: {bs(float(res.margen[sitio]))} al mes de margen. Verdadero: "
        f"{bs(float(ver.margen[sitio]))} (venta nueva de {bs(float(ver.venta[sitio]))} en vez de "
        f"{bs(float(res.evaluacion.venta[sitio]))}): queda **{miles(con.puesto['modelo'])}.º** entre los "
        f"{miles(len(candidatos))} hexágonos libres. El mejor de verdad ({_zona(res, con.oraculo)}"
        + (
            f", el sitio {res.mejores_margen.index(con.oraculo) + 1} del ranking"
            if con.oraculo in res.mejores_margen
            else ""
        )
        + f") deja {bs(con.margen_oraculo)}. La venta verdadera del sitio 1 cae "
        f"{'dentro' if an.veredicto.venta_en_intervalo else '**fuera**'} del intervalo de "
        f"{pct(an.incertidumbre.nivel, 0)} del modelo "
        f"({_rango(float(an.incertidumbre.venta_baja[sitio]), float(an.incertidumbre.venta_alta[sitio]))}).",
        "",
        "Todas las cifras de esta tabla son verdaderas (de la simulación), no estimadas por el modelo"
        + (
            f"; los {bs(dec.linea_base.perdida_mes)} que pierde la regla en «Línea base» son la diferencia estimada"
            if dec.linea_base is not None and "regla" in con.elegido
            else ""
        )
        + ":",
        "",
        _fila("Quién elige", "Sitio", "Margen verdadero", "Puesto verdadero", "Deja de ganar"),
        "|---|---|---:|---:|---:|",
        *(
            _fila(
                NOMBRE_METODO_VERDAD[m],
                _zona(res, k),
                bs(con.margen[m]),
                miles(con.puesto[m]),
                bs(con.arrepentimiento(m)),
            )
            for m, k in con.elegido.items()
        ),
    ]
    if rep.ciudades:
        lineas += [
            "",
            f"**Réplicas.** Una ciudad es un solo sorteo. En {len(rep.ciudades)} ciudades simuladas más "
            "(otras semillas: "
            "otras tiendas, otras ventas, otro alquiler, otra validación; la misma población del censo), lo que deja "
            "de ganar cada método frente al mejor hexágono libre de verdad, en Bs al mes:",
            "",
            _fila(
                "Método",
                "Mediana",
                "Media",
                "Percentil 90",
                "% del mejor margen",
                "Elige el mejor",
                "Entre los 3 mejores",
            ),
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
        for m in METODOS_REPLICA:
            valores = rep.de(m)
            if not valores:
                continue
            nombre = f"**{NOMBRE_METODO_REPLICA[m]}**" if m == "modelo" else NOMBRE_METODO_REPLICA[m]
            lineas.append(
                _fila(
                    nombre,
                    bs(float(np.median(valores))),
                    bs(float(np.mean(valores))),
                    bs(float(np.quantile(valores, 0.9))),
                    pct(float(np.mean(rep.relativos(m))), 0),
                    f"{rep.entre_primeros(m, 1)} de {len(valores)}",
                    f"{rep.entre_primeros(m, 3)} de {len(valores)}",
                )
            )
        elegidos = [c.elegido for c in rep.ciudades]
        estimada = float(np.mean([c.prob_primero for c in rep.ciudades]))
        real = float(np.mean([c.primero_acierta for c in rep.ciudades]))
        conservador = float(np.median(rep.de("conservador"))) if rep.de("conservador") else None
        modelo = float(np.median(rep.de("modelo")))
        texto = (
            f"La validación elige el boosting en {elegidos.count('gbm')} ciudades, Ridge en {elegidos.count('ridge')} "
            f"y solo gravedad en {elegidos.count('huff')}. La probabilidad estimada de que el sitio 1 sea el mejor del "
            f"ranking promedia {pct(estimada, 0)}; de verdad lo es en {pct(real, 0)} de las ciudades."
        )
        if conservador is not None:
            texto += (
                " Elegir por el extremo bajo del intervalo (conservador) "
                + (
                    "no mejora: deja de ganar más que el modelo"
                    if conservador >= modelo
                    else "deja de ganar menos que el modelo"
                )
                + f" ({bs(conservador)} de mediana contra {bs(modelo)})."
            )
        lineas += ["", texto]
        if rep.de("gbm"):
            lineas += ["", _duelo_con_el_boosting(an)]
        lineas += [
            "",
            _lista_corta(res, an),
            "",
            f"**Esta ciudad, entre las {len(rep.ciudades)}.** {_esta_ciudad(an)}.",
            *_tabla_gravedades(res, an),
        ]
    return "\n".join(lineas)


def _tabla_gravedades(res: Resultado, an: Analisis) -> list[str]:
    """Las réplicas con otra gravedad en la verdad, contra las publicadas."""
    if not an.otras_gravedades:
        return []
    p, nivel = res.params, an.incertidumbre.nivel

    def fila(nombre: str, rep: Replicas) -> str:
        n = len(rep.ciudades)
        return _fila(
            nombre,
            f"**{_mediana(rep, 'modelo')}**",
            f"{rep.entre_primeros('modelo', 1)} de {n}",
            f"{rep.entre_primeros('modelo', 3)} de {n}",
            _mediana(rep, "regla") if rep.de("regla") else "—",
            _mediana(rep, "regla_gasto"),
            pct(_cobertura_media(rep), 0),
        )

    def nombre(alcance: float, exponente: float) -> str:
        return f"Alcance de {decimal(alcance, 0)} km, exponente {decimal(exponente, 1)}"

    todas = [an.replicas, *(o.replicas for o in an.otras_gravedades)]
    gana_siempre = all(
        float(np.median(rep.de("modelo"))) < float(np.median(rep.de(regla)))
        for rep in todas
        for regla in ("regla", "regla_gasto")
        if rep.de(regla)
    )
    peor = peor_gravedad(an)
    cierre = (
        "En la mediana, el modelo deja de ganar menos que las dos reglas simples con todas estas gravedades."
        if gana_siempre
        else "En la mediana, el modelo no siempre les gana a las dos reglas simples."
    )
    if peor is not None:
        aqui, rep = peor.aqui, peor.replicas
        cierre += (
            f" Lo que más le cuesta es que {_si_la_gravedad(res, peor)}: deja de ganar {_mediana(rep, 'modelo')}, "
            f"{_veces('elige el mejor sitio', rep.entre_primeros('modelo', 1), len(rep.ciudades))} y sus intervalos "
            f"cubren {pct(_cobertura_media(rep), 0)} en vez de {pct(nivel, 0)}. En esta ciudad, con esa verdad, el "
            f"sitio que elige el modelo queda {ordinal(aqui.puesto['modelo'])} y el de la regla de gasto por tienda, "
            f"{ordinal(aqui.puesto['regla_gasto'])}."
        )
    return [
        "",
        f"**Si la gravedad real fuera otra.** En todo lo anterior el modelo usa la gravedad que generó las ventas: la "
        f"misma forma, el mismo alcance ({decimal(p.alcance_km, 0)} km) y el mismo exponente "
        f"({decimal(p.exponente_distancia, 0)}). Aquí las ventas salen de otra y el modelo sigue con la suya, en las "
        "mismas ciudades (Bs al mes que se dejan de ganar, mediana):",
        "",
        _fila(
            "Gravedad que genera las ventas",
            "Modelo",
            "El modelo elige el mejor",
            "Uno de los 3 mejores",
            "Regla simple",
            "Regla de gasto por tienda",
            f"Cobertura del intervalo de {pct(nivel, 0)}",
        ),
        "|---|---:|---:|---:|---:|---:|---:|",
        fila(f"{nombre(p.alcance_km, p.exponente_distancia)} (la que usa el modelo)", an.replicas),
        *(fila(nombre(o.alcance_km, o.exponente), o.replicas) for o in an.otras_gravedades),
        "",
        cierre,
    ]


def _duelo_con_el_boosting(an: Analisis) -> str:
    """El modelo que elige la validación contra usar siempre el boosting, ciudad por ciudad y en resumen."""
    rep = an.replicas
    gana, empata, pierde = rep.duelo("modelo", "gbm")
    modelo, gbm = np.array(rep.de("modelo")), np.array(rep.de("gbm"))
    medidas = [
        ("mediana", float(np.median(modelo)), float(np.median(gbm))),
        ("media", float(np.mean(modelo)), float(np.mean(gbm))),
        ("percentil 90", float(np.quantile(modelo, 0.9)), float(np.quantile(gbm, 0.9))),
    ]
    mejores = sum(1 for _, a, b in medidas if round(a) < round(b))
    peores = sum(1 for _, a, b in medidas if round(a) > round(b))
    if gana > pierde and peores == 0:
        titulo = "Elegir el modelo con la validación le gana a usar siempre el boosting"
    elif gana <= pierde and peores >= mejores:
        titulo = "Elegir el modelo con la validación no le gana a usar siempre el boosting: empata o pierde"
    else:
        titulo = "Elegir el modelo con la validación no se distingue de usar siempre el boosting"
    detalle = "; ".join(f"{nombre}, {bs(a)} contra {bs(b)}" for nombre, a, b in medidas)
    return (
        f"**{titulo}.** Ciudad por ciudad, el modelo elegido por la validación deja de ganar menos que el boosting "
        f"fijo en {gana} ciudades, lo mismo en {empata} y más en {pierde}. Lo que deja de ganar el elegido contra el "
        f"boosting fijo: {detalle}. El elegido es mejor en {mejores} de esas {len(medidas)} medidas y peor en "
        f"{peores}. Se informa; el método publicado no se cambió."
    )


def _lista_corta(res: Resultado, an: Analisis) -> str:
    """Qué respalda usar el ranking como lista corta: dónde está el mejor de verdad y cuánto aportaría el campo."""
    rep, v = an.replicas, an.veredicto
    n, m = len(rep.ciudades), len(res.mejores_margen)
    dentro = rep.con_el_mejor_en_ranking()
    lista, modelo = np.array(rep.de_lista()), np.array(rep.de("modelo"))
    aqui = f"es el sitio {v.mejor_en_ranking}" if v.mejor_en_ranking is not None else "queda fuera"
    return (
        f"**La lista corta.** En {dentro} de {n} ciudades el mejor hexágono de verdad está entre los {m} del ranking "
        f"del modelo (en esta, {aqui}); en las otras {n - dentro} queda fuera. Si la verificación de campo acertara "
        f"cuál de los {m} es el mejor de verdad, se dejaría de ganar una mediana de {bs(float(np.median(lista)))} al "
        f"mes (media, {bs(float(np.mean(lista)))}) en vez de {bs(float(np.median(modelo)))} "
        f"({bs(float(np.mean(modelo)))}) abriendo el sitio 1 sin verificar. Es el techo de lo que puede aportar el "
        "campo sobre esa lista, con una verificación perfecta: no una promesa."
    )


def veredicto_ingles(res: Resultado, dec: Decision) -> str:
    """Cómo le va al sitio 1 contra la verdad de la simulación, en inglés."""
    an = dec.analisis
    if an is None:
        return ""
    v, inc, ver = an.veredicto, an.incertidumbre, an.verdad
    uno = v.sitio
    cambio = round(100 * abs(v.caida_venta))
    vende = (
        "sells what was estimated"
        if cambio == 0
        else f"sells {cambio} % {'less' if v.caida_venta > 0 else 'more'} than estimated"
    )
    lado = "inside" if v.venta_en_intervalo else ("below" if ver.venta[uno] < inc.venta_baja[uno] else "above")
    cuerpo = (
        f"against the simulation's ground truth site 1 {vende}, {lado} the model's own "
        f"{round(100 * inc.nivel)} % prediction interval, earns Bs {round(float(ver.margen[uno])):,} per month"
    )
    if v.puesto == 1:
        return f"**In this city that pick is right**: {cuerpo} and is the best of {v.libres:,} free hexagons."
    mejor = (
        f"the true best site is site {v.mejor_en_ranking} in the model's ranking"
        if v.mejor_en_ranking is not None
        else f"the true best site is not among the model's {len(res.mejores_margen)} ranked sites"
    )
    titulo = "close" if v.puesto <= PRIMEROS_VERDAD else "wrong"
    return (
        f"**In this city that pick is {titulo}**: {cuerpo} and ranks {ordinal_en(v.puesto)} of {v.libres:,} free "
        f"hexagons; {mejor}."
    )


def error_ingles(res: Resultado, dec: Decision, caida: float) -> str:
    """La caída de venta que cambia la decisión contra el error donde no hay tiendas, en inglés."""
    an = dec.analisis
    if an is None:
        return ""
    libre = an.contraste.error[res.validacion.elegido]
    mape = res.validacion.metricas[res.validacion.elegido].mape
    if caida < 0.7 * libre.mape:
        grado = "well within"
    elif caida <= 1.3 * libre.mape:
        grado = "about the size of"
    else:
        grado = "larger than"
    sesgo = f"{'+' if libre.sesgo >= 0 else '−'}{100 * abs(libre.sesgo):.1f}"
    return (
        f"That is {grado} the model's error where the chain has no stores: {100 * libre.mape:.1f} % (MAPE against "
        f"ground truth, {sesgo} % bias), versus {100 * mape:.1f} % leaving one store out. The field check that "
        "matters is the site's sales potential, not the rent."
    )


def regla_ingles(dec: Decision) -> str:
    """La regla simple y el modelo contra la verdad en esta ciudad, en inglés (va después de la cifra estimada)."""
    an = dec.analisis
    if an is None or "regla" not in an.contraste.elegido:
        return ""
    con = an.contraste
    return (
        f"; against ground truth in this city, the rule's site leaves Bs {round(con.arrepentimiento('regla')):,} "
        f"versus the true best and the model's pick Bs {round(con.arrepentimiento('modelo')):,}"
    )


def frase_ingles(res: Resultado, dec: Decision) -> str:
    an = dec.analisis
    if an is None:
        return ""
    inc, rep = an.incertidumbre, an.replicas
    texto = (
        f"Site 1 is the best of the {len(inc.sitios)} ranked sites in {round(100 * inc.prob_primero[0])} % of "
        f"{res.params.analisis.simulaciones:,} jackknife+ scenarios."
    )
    if rep.ciudades and rep.de("regla"):
        n = len(rep.ciudades)
        texto += (
            f" Across {n} other simulated cities, scored against the simulation's ground truth, the "
            f"model's pick leaves a median of Bs {round(float(np.median(rep.de('modelo')))):,} per month on the table "
            f"versus the best site (it picks the true best in {rep.entre_primeros('modelo', 1)} of {n} cities and "
            f"one of the top 3 in {rep.entre_primeros('modelo', 3)}); the rule of thumb, "
            f"Bs {round(float(np.median(rep.de('regla')))):,}; the spending-per-store rule, "
            f"Bs {round(float(np.median(rep.de('regla_gasto')))):,}."
        )
        con = an.contraste
        gasto, modelo = round(con.arrepentimiento("regla_gasto")), round(con.arrepentimiento("modelo"))
        if gasto < modelo:
            texto += (
                " In this city it is the other way round: the spending-per-store rule picks better than the model "
                f"(Bs {gasto:,} versus Bs {modelo:,})."
            )
        peor = peor_gravedad(an)
        if peor is not None:
            otras, p = peor.replicas, res.params
            aciertos = otras.entre_primeros("modelo", 1)
            texto += (
                " The model has an edge no real project has: it knows the gravity law that generated the sales "
                f"({p.alcance_km:.0f} km reach, exponent {p.exponente_distancia:.0f}). If the true law had a "
                f"{peor.alcance_km:.0f} km reach and exponent {peor.exponente:.1f}, its median loss would be "
                f"Bs {round(float(np.median(otras.de('modelo')))):,} per month, it would pick the true best in "
                f"{aciertos if aciertos else 'none'} of the {len(otras.ciudades)} cities and its "
                f"{round(100 * inc.nivel)} % intervals would cover {round(100 * _cobertura_media(otras))} %."
            )
    return texto


def _y(partes: list[str]) -> str:
    """«a», «a y b», «a, b y c»."""
    return partes[0] if len(partes) == 1 else ", ".join(partes[:-1]) + " y " + partes[-1]


def bloque_tecnicas(res: Resultado, dec: Decision) -> str:
    """Qué técnica responde qué pregunta, con su cifra y si le gana a su línea base."""
    an = dec.analisis
    if an is None:
        return SIN_ANALISIS
    inc, plan, ex, con, rep = an.incertidumbre, an.plan, an.explicacion, an.contraste, an.replicas
    uno = res.mejores_margen[0]
    v = res.validacion
    filas = [
        _fila("Técnica", "Pregunta", "Resultado", "Contra la línea base"),
        "|---|---|---|---|",
    ]
    principal = _cobertura_90(an)
    coberturas = [c.cobertura for c in rep.ciudades]
    if principal is not None:
        jk, normal = principal
        promedio = (
            f"; {pct(float(np.mean(coberturas)), 0)} en promedio de {len(coberturas)} ciudades" if coberturas else ""
        )
        filas.append(
            _fila(
                "Intervalos de predicción **jackknife+** (conformal, con los modelos dejando una tienda fuera)",
                "¿Entre qué valores está la venta de cada sitio?",
                f"Sitio 1: {_rango(float(inc.venta_baja[uno]), float(inc.venta_alta[uno]))} al "
                f"{pct(inc.nivel, 0)}; su venta verdadera ({_millones(float(an.verdad.venta[uno]))}) cae "
                f"{'dentro' if an.veredicto.venta_en_intervalo else '**fuera**'}. Cubren {pct(jk, 0)} de los "
                f"hexágonos libres aquí{promedio}",
                f"Intervalo normal: cubre {pct(normal, 0)} aquí. "
                + ("Jackknife+ cubre más, pero menos que lo nominal" if jk > normal else "No le gana"),
            )
        )
    estimada = float(np.mean([c.prob_primero for c in rep.ciudades])) if rep.ciudades else None
    real = float(np.mean([c.primero_acierta for c in rep.ciudades])) if rep.ciudades else None
    filas.append(
        _fila(
            "**Simulación** de escenarios de venta",
            "¿Con qué probabilidad el sitio 1 es el mejor?",
            f"{pct(inc.prob_primero[0], 0)} de ser el mejor de {len(inc.sitios)}; {pct(inc.prob_primeros[0], 0)} de "
            f"quedar entre los 3 primeros. De verdad, en esta ciudad "
            + (
                "lo es"
                if an.veredicto.arrepentimiento_ranking <= 0
                else f"no lo es: deja de ganar {bs(an.veredicto.arrepentimiento_ranking)} frente al mejor del ranking"
                + (f", {esperado}" if (esperado := _contra_esperado(an.veredicto)) else "")
            ),
            f"Calibrada en {len(rep.ciudades)} ciudades: estima {pct(estimada, 0)} y acierta {pct(real, 0)}"
            if estimada is not None and real is not None
            else "—",
        )
    )
    ultimo = plan.ingenuo[-1]
    peor = max(plan.exacto, key=lambda e: e.optimo - e.greedy) if plan.exacto else None
    brecha = (
        f"; a {pct((peor.optimo - peor.greedy) / peor.optimo, 1)} del óptimo exacto con {peor.aperturas} aperturas"
        if peor is not None and peor.optimo > peor.greedy
        else "; igual al óptimo exacto en la instancia chica"
    )
    filas.append(
        _fila(
            "**Optimización** de varias aperturas (greedy con Huff recalculado y enumeración exacta)",
            f"¿Dónde abrir {ultimo.aperturas} locales a la vez?",
            f"El plan conjunto deja {bs(ultimo.greedy)} al mes{brecha}",
            f"Abrir los {ultimo.aperturas} primeros del ranking: {bs(ultimo.valor)} (la tabla promete "
            f"{bs(ultimo.suma_individual)})",
        )
    )
    primero = ex.importancia[0]
    espurio = next((i for i in ex.importancia[:4] if i.atributo not in CON_EFECTO), None)
    filas.append(
        _fila(
            "**Explicabilidad**: importancia por permutación, dependencia parcial y cascada",
            "¿Qué usa el modelo y dónde falla?",
            f"`{primero.atributo}` sube el MAPE {decimal(100 * primero.aumento_mape, 1)} puntos"
            + (
                f"; `{espurio.atributo}`, sin efecto en la simulación, {decimal(100 * espurio.aumento_mape, 1)}"
                if espurio is not None
                else ""
            ),
            "La importancia por impureza no distingue lo espurio de lo real",
        )
    )
    if rep.ciudades:
        n = len(rep.ciudades)
        ve = an.veredicto
        aqui = (
            f"En esta ciudad el sitio 1 queda **{ordinal(ve.puesto)} de {miles(ve.libres)}**"
            if ve.puesto > 1
            else f"En esta ciudad el sitio 1 es el mejor de {miles(ve.libres)}"
        )
        base = "—"
        if rep.de("regla"):
            base = (
                f"Regla simple: {bs(float(np.median(rep.de('regla'))))}; regla de gasto por tienda: "
                f"{_mediana(rep, 'regla_gasto')}; solo gravedad: "
                f"{bs(float(np.median(rep.de('huff'))))}"
            )
            if rep.de("gbm"):
                gana, empata, pierde = rep.duelo("modelo", "gbm")
                base += (
                    f"; boosting fijo: {bs(float(np.median(rep.de('gbm'))))} (ciudad por ciudad, el modelo elegido "
                    f"le gana en {gana}, empata en {empata} y pierde en {pierde})"
                )
        filas.append(
            _fila(
                "**Verdad de la simulación** y réplicas en otras ciudades",
                "¿Cuánto margen se pierde decidiendo con el modelo?",
                f"{aqui}. En {n} ciudades, mediana de {bs(float(np.median(rep.de('modelo'))))} al mes frente al "
                f"mejor sitio. MAPE donde no hay tiendas: {pct(con.error[v.elegido].mape)} "
                f"({pct(v.metricas[v.elegido].mape)} dejando una tienda fuera)",
                base,
            )
        )
    return "\n".join(filas)
