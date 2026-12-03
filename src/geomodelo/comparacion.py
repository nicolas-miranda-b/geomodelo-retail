"""Los tres mejores sitios por margen, lado a lado, y dos frases generadas desde las cifras.

Para cada sitio: venta nueva, canibalización y venta neta; alquiler y margen de
contribución; competidores a 1 km y distancia a la tienda propia más cercana; km de vía
troncal a 1 km (accesibilidad). Montos en Bs al mes.

* «Por qué gana el primero»: descompone la diferencia de margen con el sitio 2 en lo que
  aporta la venta nueva, la canibalización y el alquiler, de mayor a menor.
* «Qué dato de campo cambiaría la decisión»: el quiebre más cercano de la sensibilidad
  (el que pide el menor cambio relativo), dicho como un dato que se puede ir a buscar.

Ninguna frase está escrita a mano: si cambian la semilla o los supuestos, cambian solas.
"""

from __future__ import annotations

from dataclasses import dataclass

from geomodelo.formato import bs, decimal, pct
from geomodelo.geo import zona
from geomodelo.pipeline import Resultado
from geomodelo.sensibilidad import Quiebre, Sensibilidad
from geomodelo.ventas import Metricas


@dataclass(frozen=True)
class Ficha:
    """Un sitio candidato con todas sus cifras (Bs al mes; alquiler también en Bs por m²)."""

    celda: int
    h3: str
    zona: str
    lat: float
    lon: float
    puesto: int | None  # en el ranking por margen (con separación), si está
    puesto_neta: int | None  # en el ranking por venta neta, si está
    puesto_libres: int  # entre todos los hexágonos libres, por margen
    venta: float
    canibalizacion: float
    neta: float
    alquiler_m2: float
    alquiler_mes: float
    costo_fijo: float
    margen_bruto: float  # fracción
    margen: float
    competidores_1km: int
    propia_km: float  # distancia a la tienda propia más cercana
    troncal_km: float  # km de vía troncal en los hexágonos a 1 km o menos
    poblacion_cerca: int  # habitantes a la distancia de la regla simple (2 km)

    @property
    def margen_venta(self) -> float:
        """Margen bruto de la venta nueva."""
        return self.venta * self.margen_bruto

    @property
    def margen_perdido(self) -> float:
        """Margen bruto que dejan de ganar las otras tiendas propias."""
        return self.canibalizacion * self.margen_bruto


@dataclass(frozen=True)
class Comparacion:
    ranking: tuple[int, ...]  # celdas del ranking por margen
    fichas: tuple[Ficha, ...]  # los sitios comparados, del 1 al 3
    por_que: str
    dato_campo: str


def ficha(res: Resultado, k: int) -> Ficha:
    g, e, c = res.grilla, res.evaluacion, res.costos
    margen = res.margen
    ocupadas = res.ocupadas
    libres = [i for i in range(len(g)) if i not in ocupadas]
    orden = sorted(libres, key=lambda i: (-round(float(margen[i])), i))
    cerca = g.distancias[k] <= res.params.radio_competidores_km
    poblacion = res.poblacion.poblacion[g.distancias[k] <= res.params.radio_poblacion_regla_km].sum()
    return Ficha(
        celda=k,
        h3=g.celdas[k],
        zona=zona(float(g.lat[k]), float(g.lon[k]), res.params.centro),
        lat=float(g.lat[k]),
        lon=float(g.lon[k]),
        puesto=res.mejores_margen.index(k) + 1 if k in res.mejores_margen else None,
        puesto_neta=res.mejores.index(k) + 1 if k in res.mejores else None,
        puesto_libres=orden.index(k) + 1 if k in libres else 0,
        venta=float(e.venta[k]),
        canibalizacion=float(e.canibalizacion[k]),
        neta=float(e.neta[k]),
        alquiler_m2=float(c.alquiler_m2[k]),
        alquiler_mes=float(c.alquiler_mes[k]),
        costo_fijo=c.costo_fijo,
        margen_bruto=c.margen_bruto,
        margen=float(margen[k]),
        competidores_1km=int(e.competidores[k]),
        propia_km=float(g.distancias[k, res.tiendas.propias].min()),
        troncal_km=float(g.vias_km["trunk"][cerca].sum()),
        poblacion_cerca=int(poblacion),
    )


def _y(partes: list[str]) -> str:
    """«a», «a y b», «a, b y c»."""
    return partes[0] if len(partes) == 1 else ", ".join(partes[:-1]) + " y " + partes[-1]


def por_que_gana(a: Ficha, b: Ficha, nombre_a: str = "", nombre_b: str = "") -> str:
    """Por qué el sitio ``a`` deja más margen que ``b``, de lo que más pesa a lo que menos.

    ``nombre_a`` y ``nombre_b`` sin artículo («sitio 1», «sitio de la regla»); por defecto,
    «sitio» y su puesto.
    """
    nombre_a = nombre_a or f"sitio {a.puesto}"
    nombre_b = nombre_b or f"sitio {b.puesto}"
    mb = a.margen_bruto
    d_venta, d_canibal = a.venta - b.venta, a.canibalizacion - b.canibalizacion
    d_alquiler = a.alquiler_mes - b.alquiler_mes
    piezas: list[tuple[float, str]] = []  # (aporte al margen de a frente a b, texto)
    if round(d_venta):
        mas = "más" if d_venta > 0 else "menos"
        detalle = ""
        if d_venta > 0 and a.competidores_1km < b.competidores_1km:
            tiene = "no tiene competidores" if a.competidores_1km == 0 else f"tiene {_competidores(a.competidores_1km)}"
            detalle = f"; {tiene} a 1 km y el {nombre_b}, {_competidores(b.competidores_1km)}"
        piezas.append((mb * d_venta, f"vende {bs(abs(d_venta))} {mas} ({bs(mb * abs(d_venta))} de margen{detalle})"))
    if round(d_canibal):
        mas = "menos" if d_canibal < 0 else "más"
        detalle = ""
        if d_canibal < 0 and a.propia_km > b.propia_km:
            detalle = (
                f"; su tienda propia más cercana está a {decimal(a.propia_km)} km "
                f"y la del {nombre_b}, a {decimal(b.propia_km)} km"
            )
        texto = f"le quita {bs(abs(d_canibal))} {mas} a las tiendas propias ({bs(mb * abs(d_canibal))} de margen"
        piezas.append((-mb * d_canibal, f"{texto}{detalle})"))
    if round(d_alquiler):
        mas = "más" if d_alquiler > 0 else "menos"
        piezas.append((-d_alquiler, f"paga {bs(abs(d_alquiler))} {mas} de alquiler"))
    piezas.sort(key=lambda p: -abs(p[0]))
    a_favor = [texto for aporte, texto in piezas if aporte > 0]
    en_contra = [texto for aporte, texto in piezas if aporte <= 0]
    frase = f"El {nombre_a} deja {bs(a.margen - b.margen)} más de margen al mes que el {nombre_b}"
    if a_favor:
        frase += ", sobre todo porque " + a_favor[0]
        if len(a_favor) > 1:
            frase += "; además, " + _y(a_favor[1:])
    if en_contra:
        frase += "; en contra, " + _y(en_contra)
    return frase + "."


def _competidores(n: int) -> str:
    return "ningún competidor" if n == 0 else ("1 competidor" if n == 1 else f"{n} competidores")


def _multiplicador(t: float) -> str:
    return f"×{decimal(t, 2)}"


def grado_del_error(caida: float, error: float) -> str:
    """Una caída de venta frente a un error medio: «Es menos que el error», «Es del orden del...» o «Es más que...»."""
    if caida < 0.7 * error:
        return "Es menos que el error"
    if caida <= 1.3 * error:
        return "Es del orden del error"
    return "Es más que el error"


def dato_de_campo(
    res: Resultado, sens: Sensibilidad, fichas: tuple[Ficha, ...], error_libres: Metricas | None = None
) -> str:
    """El quiebre más cercano, dicho como un dato que se puede ir a buscar antes de firmar.

    La caída de venta que cambia la decisión se compara con el error del modelo. Sin ``error_libres``,
    con el de la validación dejando una tienda fuera (lo único que se conoce en un proyecto real, y lo
    que lleva la clave ``comparacion.dato_campo`` de la página). Con ``error_libres`` (el error contra
    la verdad de la simulación en los hexágonos sin tienda), con ese: es el error que corresponde a un
    local nuevo, y es el que usa el README.
    """
    q = sens.mas_cercano()
    lider = fichas[0]
    bajo, alto = res.params.sensibilidad.rango_quiebre
    if q is None:
        return (
            f"Ningún supuesto movido de {_multiplicador(bajo)} a {_multiplicador(alto)}, ni el alquiler o la venta "
            f"del sitio 1 por separado, hace que otro de los sitios comparados lo supere."
        )
    rival = fichas[(q.puesto_rival or 2) - 1]
    conviene = f"conviene el sitio {rival.puesto} ({rival.zona.lower()})"
    if q.factor == "venta_sitio" and q.umbral is not None and q.multiplicador is not None:
        caida, mape = 1 - q.multiplicador, res.validacion.metricas[res.validacion.elegido].mape
        grado = grado_del_error(caida, mape if error_libres is None else error_libres.mape)
        if error_libres is None:
            error = f"{grado} medio del modelo con una tienda que no vio (MAPE {pct(mape)})"
        else:
            error = (
                f"{grado} del modelo donde no hay tiendas (MAPE {pct(error_libres.mape)} contra la verdad "
                f"de la simulación, con sesgo de {pct(error_libres.sesgo, signo=True)}; el {pct(mape)} de la "
                "validación dejando una tienda fuera solo mide entre tiendas)"
            )
        frase = (
            f"Si la venta nueva real del sitio 1 resulta un {pct(caida)} menor que la estimada "
            f"(menos de {bs(q.umbral)} al mes en vez de {bs(lider.venta)}), {conviene}. "
            f"{error}: el dato que hay que ir a buscar es el potencial de venta del sitio "
            "(un conteo de tráfico frente al local, una encuesta de gasto en el barrio)"
        )
        alquiler = _quiebre(sens, "alquiler_sitio", q.puesto_rival)
        if alquiler is not None and alquiler.umbral is not None:
            frase += (
                f", más que el alquiler, que tendría que pasar de Bs {decimal(lider.alquiler_m2, 0)} "
                f"a Bs {decimal(alquiler.umbral, 0)} por m² para cambiar la decisión"
            )
        return frase + "."
    if q.factor == "alquiler_sitio" and q.umbral is not None:
        return (
            f"Si el alquiler real del sitio 1 supera Bs {decimal(q.umbral, 0)} por m² al mes "
            f"(se supuso Bs {decimal(lider.alquiler_m2, 0)}), {conviene}."
        )
    if q.factor == "alquiler" and q.multiplicador is not None:
        sentido = "más altos" if q.multiplicador > 1 else "más bajos"
        return (
            f"Si los alquileres reales de toda la ciudad resultan un {pct(abs(q.multiplicador - 1))} {sentido} "
            f"que los supuestos (el del sitio 1, Bs {decimal(q.multiplicador * lider.alquiler_m2, 0)} por m²), "
            f"{conviene}."
        )
    sentido = "menor" if (q.multiplicador or 1) < 1 else "mayor"
    return (
        f"Si el gasto real en la categoría resulta un {pct(abs((q.multiplicador or 1) - 1))} {sentido} "
        f"que el simulado en toda la ciudad, {conviene}."
    )


def _quiebre(sens: Sensibilidad, factor: str, puesto: int | None) -> Quiebre | None:
    for q in sens.quiebres:
        if q.factor == factor and q.puesto_rival == puesto and not q.contra_cualquiera:
            return q
    return None


def comparar(res: Resultado, sens: Sensibilidad) -> Comparacion:
    """Fichas de los sitios comparados y las dos frases."""
    fichas = tuple(ficha(res, k) for k in sens.sitios)
    return Comparacion(
        ranking=tuple(res.mejores_margen),
        fichas=fichas,
        por_que=por_que_gana(fichas[0], fichas[1]),
        dato_campo=dato_de_campo(res, sens, fichas),
    )
