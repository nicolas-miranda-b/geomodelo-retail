"""Bloques del README y del reporte con las cifras del análisis.

Incertidumbre, varias aperturas, explicación y el contraste con la verdad de la simulación,
incluidas las réplicas en otras ciudades. Igual que en ``reporte.py``, ninguna cifra ni frase está
escrita a mano: si cambian la semilla o los supuestos, cambian solas.
"""

from __future__ import annotations

import numpy as np

from geomodelo.decision import Analisis, Decision
from geomodelo.explicacion import CON_EFECTO
from geomodelo.formato import bs, decimal, miles, pct
from geomodelo.geo import zona
from geomodelo.pipeline import Resultado
from geomodelo.replicas import METODOS as METODOS_REPLICA
from geomodelo.replicas import NOMBRE_METODO as NOMBRE_METODO_REPLICA
from geomodelo.ventas import ATRIBUTOS, MODELOS, NOMBRE_MODELO, columna
from geomodelo.verdad import NOMBRE_METODO as NOMBRE_METODO_VERDAD
from geomodelo.verdad import libres

BAJO_INGRESO = 2.5  # centro de la curva en S del ingreso en la simulación (CENTRO_INGRESO)
PRIMEROS_VERDAD = 3  # el sitio 1 «sale mal» si de verdad no queda entre estos primeros
SIN_ANALISIS = "Esta corrida no tiene modelo de ventas: no hay análisis que informar."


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


def parrafo_recomendacion(res: Resultado, dec: Decision) -> str:
    """«Cuánto creerle», para el bloque principal del README."""
    an = dec.analisis
    if an is None:
        return ""
    inc, rep = an.incertidumbre, an.replicas
    uno = res.mejores_margen[0]
    texto = (
        f"**Cuánto creerle.** La venta nueva del sitio 1 está, con un {pct(inc.nivel, 0)} de confianza nominal, entre "
        f"Bs {decimal(float(inc.venta_baja[uno]) / 1e6, 2)} y {decimal(float(inc.venta_alta[uno]) / 1e6, 2)} "
        "millones al mes (jackknife+), y su margen entre "
        f"{bs(float(inc.margen_bajo[uno]))} y {bs(float(inc.margen_alto[uno]))}. En "
        f"{miles(res.params.analisis.simulaciones)} escenarios es el mejor de los {len(inc.sitios)} sitios del ranking "
        f"en el {pct(inc.prob_primero[0], 0)} y queda entre los 3 primeros en el {pct(inc.prob_primeros[0], 0)}: es la "
        "mejor apuesta, no una certeza."
    )
    if rep.ciudades:
        modelo = float(np.median(rep.de("modelo")))
        texto += (
            f" Repetida en {len(rep.ciudades)} ciudades simuladas y medida contra la verdad de la simulación, la "
            f"decisión del modelo deja de ganar una mediana de {bs(modelo)} al mes frente al mejor sitio"
        )
        if rep.de("regla"):
            texto += f"; la regla simple, {bs(float(np.median(rep.de('regla'))))}"
        texto += " (ver «Contra la verdad de la simulación»)."
    con, ver = an.contraste, an.verdad
    caida = 1 - float(ver.venta[uno] / res.evaluacion.venta[uno])
    if con.puesto["modelo"] > PRIMEROS_VERDAD:
        texto += (
            f" **En esta ciudad, el sitio 1 sale mal**: según la regla de la simulación vendería un "
            f"{pct(abs(caida), 0)} {'menos' if caida > 0 else 'más'} que lo estimado y dejaría "
            f"{bs(float(ver.margen[uno]))} al mes (puesto {miles(con.puesto['modelo'])} de "
            f"{miles(len(libres(res)))} hexágonos libres)"
        )
        quiebre = dec.sensibilidad.mas_cercano()
        if (
            quiebre is not None
            and quiebre.factor == "venta_sitio"
            and quiebre.multiplicador is not None
            and caida > 1 - quiebre.multiplicador
        ):
            texto += (
                f". Es más que la caída de {pct(1 - quiebre.multiplicador)} que cambiaría la decisión: el dato "
                "de campo de arriba es justo el que habría evitado el error"
            )
        texto += "."
    return texto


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
        + f") deja {bs(con.margen_oraculo)}.",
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
        if rep.de("gbm"):
            media_modelo, media_gbm = float(np.mean(rep.de("modelo"))), float(np.mean(rep.de("gbm")))
            texto += (
                f" Elegir el modelo con la validación de {len(res.validacion.observada)} tiendas tiene su costo: usar "
                f"siempre el boosting deja de ganar en promedio {bs(media_gbm)} al mes, contra {bs(media_modelo)} "
                "eligiendo"
                if media_gbm < media_modelo
                else f" Elegir el modelo con la validación deja de ganar en promedio {bs(media_modelo)} al mes, contra "
                f"{bs(media_gbm)} usando siempre el boosting"
            ) + "."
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
    return "\n".join(lineas)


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
        texto += (
            f" Across {len(rep.ciudades)} other simulated cities, scored against the simulation's ground truth, the "
            f"model's pick leaves a median of Bs {round(float(np.median(rep.de('modelo')))):,} per month on the table "
            f"versus the best site; the rule of thumb, Bs {round(float(np.median(rep.de('regla')))):,}."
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
                f"{pct(inc.nivel, 0)}. Cubren {pct(jk, 0)} aquí{promedio}",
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
            f"quedar entre los 3 primeros",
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
        filas.append(
            _fila(
                "**Verdad de la simulación** y réplicas en otras ciudades",
                "¿Cuánto margen se pierde decidiendo con el modelo?",
                f"Mediana de {bs(float(np.median(rep.de('modelo'))))} al mes frente al mejor sitio en "
                f"{len(rep.ciudades)} ciudades; MAPE fuera de muestra {pct(con.error[v.elegido].mape)}",
                f"Regla simple: {bs(float(np.median(rep.de('regla'))))}; solo gravedad: "
                f"{bs(float(np.median(rep.de('huff'))))}"
                if rep.de("regla")
                else "—",
            )
        )
    return "\n".join(filas)
