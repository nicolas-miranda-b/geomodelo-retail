# Geomodelo de expansión: dónde abrir la próxima tienda en Santa Cruz

[![CI](https://github.com/nicolas-miranda-b/proyecto-1/actions/workflows/ci.yml/badge.svg)](https://github.com/nicolas-miranda-b/proyecto-1/actions/workflows/ci.yml) · **Demo interactiva:** <https://nicolas-miranda-b.github.io/proyectos/geomodelo/>

Un caso de decisión, no solo un mapa: Santa Cruz de la Sierra (Bolivia) en hexágonos sobre la red vial
real, un modelo de gravedad y un modelo de ventas validado que estiman cuánto vendería un local nuevo y
cuánto les quitaría a las tiendas propias, el alquiler y los costos que lo vuelven margen, una regla
simple para comparar y una sensibilidad que dice qué dato cambiaría la recomendación.


> **Datos simulados.** La red vial es real (© colaboradores de OpenStreetMap, ODbL). La población, el
> ingreso, las tiendas, la competencia, las ventas y el alquiler son **simulados** con una semilla fija;
> el local tipo, el margen bruto y el costo fijo son **supuestos**. No son datos de ningún cliente ni de
> ninguna empresa.

**Moneda y horizonte.** Todo en bolivianos (Bs) **al mes**, con el local ya maduro; el alquiler, en Bs
por m² al mes; las distancias, en km en línea recta.

**In English.** A retail site-selection case for Santa Cruz de la Sierra, Bolivia. The city is an H3
hexagon grid built on the real OpenStreetMap road network; population, income, stores, sales and rent
are simulated with a fixed seed, and store costs are stated assumptions. A vectorized Huff gravity model
allocates demand to stores; a Ridge baseline and a gradient-boosting model, validated leaving one store
out, correct Huff with catchment features. Every hexagon is scored as a new store: new sales minus
cannibalization of the existing network, times gross margin, minus rent and fixed costs, gives a monthly
contribution margin that ranks the sites. The recommendation is checked against a simple rule of thumb
and stress-tested on rent, spending and the Huff distance exponent, with analytic tipping points.
`make reproducir` regenerates every number, sentence and figure below.

<!-- cifras-ingles:inicio -->
**Recommendation** (seed 20261128; simulated demand, sales and rent; amounts in bolivianos per month): open at site 1, 6.4 km north of the city centre, with a contribution margin of **Bs 440,423 per month** (net sales Bs 3,298,973 × 22 % gross margin, minus Bs 65,351 rent and Bs 220,000 staff and utilities). It stays the winner in all 15 one-at-a-time scenarios (rent ±30 %, spending ±20 %, Huff distance exponent ±25 %). The nearest tipping point: if site 1's actual new sales come in 7.5 % below the estimate, site 2 wins; the sales model's leave-one-store-out error is 7.5 % (MAPE), so the field check that matters is the site's sales potential, not the rent. A simple rule of thumb (2.0 km catchment with the most people, no own store closer than 2.1 km) picks a site ranked 73 of 474 and leaves Bs 292,223 per month on the table.
<!-- cifras-ingles:fin -->

## La pregunta

Una cadena con 24 locales quiere abrir uno más. La pregunta del directorio no es «¿dónde vende más un
local?» sino **«¿dónde deja más margen a la red, y qué tendría que pasar para que la respuesta cambie?»**.
Un local nuevo pegado a uno propio vende bien, pero buena parte de esa venta se la quita al vecino; un
local en una avenida cara puede vender más y dejar menos. Antes de firmar un alquiler hay que saber con
qué error se está estimando la venta y cuál es el dato que conviene ir a verificar.

## Recomendación

<!-- cifras:inicio -->
Semilla 20261128. Montos en **Bs al mes** (horizonte mensual, con el local ya maduro); alquiler en Bs por m² al mes. **Población, tiendas, ventas y alquiler simulados; local tipo, margen bruto y costo fijo, supuestos.**

**Abrir en el sitio 1: norte, a 6,4 km del centro** (hexágono H3 `888b221843fffff`). Deja un margen de contribución de **Bs 440.423 al mes**: venta neta de Bs 3.298.973 × 22 % de margen bruto, menos Bs 65.351 de alquiler (Bs 65 por m² × 1.000 m²) y Bs 220.000 de personal y servicios. Siguiendo la regla simple (ver «Línea base») se dejarían de ganar Bs 292.223 al mes.

**Por qué gana.** El sitio 1 deja Bs 59.675 más de margen al mes que el sitio 2, sobre todo porque le quita Bs 292.544 menos a las tiendas propias (Bs 64.360 de margen); además, vende Bs 40.255 más (Bs 8.856 de margen); en contra, paga Bs 13.541 más de alquiler. Al sitio 3 (noreste, a 6,3 km del centro) le saca Bs 86.678.

**Qué dato de campo cambiaría la decisión.** Si la venta nueva real del sitio 1 resulta un 7,5 % menor que la estimada (menos de Bs 3.354.894 al mes en vez de Bs 3.626.144), conviene el sitio 2 (norte, a 7,4 km del centro). Es del orden del error medio del modelo con una tienda que no vio (MAPE 7,5 %): el dato que hay que ir a buscar es el potencial de venta del sitio (un conteo de tráfico frente al local, una encuesta de gasto en el barrio), más que el alquiler, que tendría que pasar de Bs 65 a Bs 125 por m² para cambiar la decisión.

**Los 3 mejores sitios por margen, lado a lado:**

|  | Sitio 1 | Sitio 2 | Sitio 3 |
|---|---:|---:|---:|
| Zona | Norte, a 6,4 km del centro | Norte, a 7,4 km del centro | Noreste, a 6,3 km del centro |
| Venta nueva | Bs 3.626.144 | Bs 3.585.890 | Bs 2.868.296 |
| Canibalización (a las tiendas propias) | −Bs 327.171 | −Bs 619.715 | −Bs 46.037 |
| Venta neta | Bs 3.298.973 | Bs 2.966.175 | Bs 2.822.259 |
| Alquiler por m² | Bs 65 | Bs 52 | Bs 47 |
| Alquiler del local | Bs 65.351 | Bs 51.810 | Bs 47.152 |
| **Margen de contribución** | **Bs 440.423** | **Bs 380.748** | **Bs 353.745** |
| Competidores a 1 km | 0 | 0 | 0 |
| Tienda propia más cercana | 2,5 km | 3,2 km | 3,6 km |
| Vía troncal a 1 km o menos | 3,7 km | 3,8 km | 0,0 km |
| Puesto por venta neta | 1 | 2 | 3 |

**Los 10 mejores sitios por margen** (separados al menos 1,2 km, sin celdas que ya tienen tienda; la columna «puesto por venta neta» es el ranking sin costos):

| # | Zona | Venta nueva | Canibalización | Venta neta | Alquiler por m² | Margen de contribución | Puesto por venta neta | Competidores a 1 km |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | Norte, a 6,4 km del centro | Bs 3.626.144 | Bs 327.171 | Bs 3.298.973 | Bs 65 | **Bs 440.423** | 1 | 0 |
| 2 | Norte, a 7,4 km del centro | Bs 3.585.890 | Bs 619.715 | Bs 2.966.175 | Bs 52 | **Bs 380.748** | 2 | 0 |
| 3 | Noreste, a 6,3 km del centro | Bs 2.868.296 | Bs 46.037 | Bs 2.822.259 | Bs 47 | **Bs 353.745** | 3 | 0 |
| 4 | Norte, a 7,9 km del centro | Bs 3.515.625 | Bs 846.642 | Bs 2.668.983 | Bs 64 | **Bs 303.401** | 4 | 0 |
| 5 | Noreste, a 7,8 km del centro | Bs 2.786.335 | Bs 167.138 | Bs 2.619.198 | Bs 54 | **Bs 302.637** | 5 | 0 |
| 6 | Noreste, a 7,8 km del centro | Bs 2.586.603 | Bs 55.072 | Bs 2.531.531 | Bs 60 | **Bs 276.538** | 7 | 1 |
| 7 | Noreste, a 6,3 km del centro | Bs 2.794.103 | Bs 323.765 | Bs 2.470.338 | Bs 54 | **Bs 269.165** | 10 | 0 |
| 8 | Noroeste, a 5,3 km del centro | Bs 2.927.505 | Bs 411.892 | Bs 2.515.613 | Bs 65 | **Bs 268.811** | 9 | 1 |
| 9 | Noreste, a 8,1 km del centro | Bs 2.526.903 | Bs 10.815 | Bs 2.516.088 | Bs 66 | **Bs 267.622** | 8 | 0 |
| 10 | Norte, a 8,6 km del centro | Bs 3.266.241 | Bs 715.618 | Bs 2.550.623 | Bs 75 | **Bs 266.577** | 6 | 0 |
<!-- cifras:fin -->

![De la venta al margen de contribución en los tres mejores sitios](docs/img/comparacion.png)

Cada puente parte del margen bruto de la venta nueva y le resta el margen que pierden las tiendas
propias, el alquiler y el personal y los servicios. El sitio 2 vende casi lo mismo que el 1, pero le
quita casi el doble a la red; el sitio 3 casi no canibaliza, pero vende bastante menos.

## Recorrido de 3 minutos

1. **La respuesta (30 s).** Lee el primer párrafo de [Recomendación](#recomendación): el sitio, el
   margen y el dato que la cambiaría.
2. **Por qué ese sitio (45 s).** Mira la figura de los tres puentes (`docs/img/comparacion.png`): de
   dónde sale la diferencia entre el sitio 1 y los otros dos.
3. **Dónde queda (30 s).** Mira el mapa de venta neta (`docs/img/venta_neta.png`): los 10 mejores
   sitios por margen y por qué el centro, con más gasto, no conviene.
4. **Cuánto creerle a la venta (30 s).** Mira la validación (`docs/img/validacion.png`): el error del
   modelo con tiendas que no vio.
5. **Qué la cambiaría (30 s).** Mira el tornado (`docs/img/sensibilidad.png`) y la tabla de quiebres
   en [Sensibilidad](#sensibilidad).
6. **Cuánto vale tener el modelo (15 s).** Lee el párrafo final de
   [Línea base](#línea-base-una-regla-simple): cuánto se pierde por mes con una regla simple.

## Datos y licencias

<!-- cifras-datos:inicio -->
| Pieza | Cifra | Origen |
|---|---|---|
| Red vial: avenidas y calles principales | 3.935 vías, 977 km | **Real.** OpenStreetMap, ODbL |
| Hexágonos H3 de resolución 8 (0,72 km² cada uno) | 544 | **Real**, calculado de la red vial |
| Habitantes | 1.485.810 | **Simulado** |
| Gasto mensual en la categoría | Bs 168,0 millones | **Simulado** |
| Tiendas propias y de la competencia | 24 y 52 | **Simulado** |
| Venta observada de las tiendas propias | Bs 46,7 millones al mes | **Simulado** |
| Alquiler de un local | Bs 33 a 137 por m² al mes (mediana Bs 56) | **Simulado** sobre supuestos |
| Local tipo | 1.000 m² | **Supuesto** |
| Margen bruto de la categoría | 22 % de la venta | **Supuesto** |
| Personal y servicios del local | Bs 220.000 al mes | **Supuesto** |
| Alquiler de todos los locales | ×0,7 a ×1,3 | **Escenario** (sensibilidad) |
| Gasto en la categoría de toda la ciudad | ×0,8 a ×1,2 | **Escenario** (sensibilidad) |
| Exponente de distancia de Huff | 1,5 a 2,5 (base 2) | **Escenario** (sensibilidad) |

Con esos supuestos, 169 de los 474 hexágonos libres dejarían un margen de contribución positivo.
<!-- cifras-datos:fin -->

- **Real:** la red vial de OpenStreetMap (© colaboradores de OpenStreetMap, ODbL 1.0) y lo que se
  calcula de ella. Detalle, consulta y huella del archivo en [`data/LEEME.md`](data/LEEME.md).
- **Simulado:** todo lo que en un proyecto real son datos del cliente o del mercado. Las reglas están
  en `simulacion.py` y `costos.py`, y las fórmulas en [`docs/metodo.md`](docs/metodo.md). Como los
  efectos los pone la simulación, que el modelo los aprenda muestra que el método funciona; no descubre
  nada sobre Santa Cruz.
- **Supuesto:** el local tipo, el margen bruto, el costo fijo y los coeficientes del alquiler, con
  nombre en `src/geomodelo/config.py` (`SupuestosCosto`). Son órdenes de magnitud para un local
  comercial grande en Santa Cruz, **no relevados: hay que confirmarlos con corredores inmobiliarios y
  con el negocio** antes de usar una cifra en Bs.
- **Escenario:** los valores que mueve la sensibilidad (`SupuestosSensibilidad`).

Código bajo licencia MIT. Los datos viales y lo derivado de ellos se distribuyen bajo la ODbL (ver
[Licencia](#licencia)).

## Método

1. **La ciudad en hexágonos.** Grilla H3 de resolución 8 (0,72 km², unas siete cuadras) sobre la red
   vial real. Cada hexágono lleva su distancia al centro y los km de vía por clase.
2. **Cuánta gente y cuánto gasta** (simulado). Población según la distancia al centro y la presencia
   de vías; un índice de ingreso de 1 a 5, más alto hacia el noroeste; gasto en la categoría según el
   ingreso. Demanda = población × gasto.
3. **Las tiendas** (simuladas). 24 propias y 52 de la competencia, sobre avenidas y separadas entre sí.
4. **Gravedad (modelo de Huff), vectorizada con numpy.** Cada tienda atrae según atracción /
   distancia², con un alcance de 3 km y un 0,12 de «fuga» a otros canales.
5. **Lo que la gravedad no ve: aprendizaje automático.** Una regresión Ridge y un gradient boosting
   aprenden, de las ventas de las tiendas propias, el factor de corrección sobre Huff a partir de 10
   atributos del área de influencia. Se validan dejando una tienda fuera.
6. **Cada hexágono como local nuevo.** Venta nueva (Huff × corrección), menos la **canibalización** a
   cada tienda propia, igual a la **venta neta**: cuánto crece la red.
7. **Costo de ocupación y margen.** Alquiler simulado por hexágono (sube con el ingreso del barrio, la
   cercanía al centro y si está sobre una troncal). Margen de contribución mensual:

   ```
   margen = venta neta × margen bruto − alquiler por m² × m² del local − personal y servicios
   ```

   La canibalización ya va restada en la venta neta, así que el margen que pierden las otras tiendas
   propias queda incluido.
8. **Ranking.** Los 10 sitios de mayor margen, sin celdas ocupadas y separados al menos 1,2 km. El
   ranking por venta neta se conserva como columna (y es el de la demo publicada).

Las fórmulas, con el lugar del código donde está cada una, en [`docs/metodo.md`](docs/metodo.md).

![Venta neta de un local nuevo y los 10 mejores sitios por margen](docs/img/venta_neta.png)

El mapa de venta neta no se parece al de demanda: el centro tiene más gasto, pero ya está cubierto por
tiendas propias (canibalización alta) y por la competencia. Los mejores sitios quedan en el norte y el
noreste, con ingreso medio a medio-alto y sin ninguna tienda propia a 2 km o menos.

![Demanda mensual por hexágono, tiendas propias y competencia](docs/img/demanda.png)

## Línea base: una regla simple

¿Hace falta el modelo? Una cadena sin modelo podría usar una regla así: **abrir en el hexágono libre
con más población a 2 km, sin ninguna tienda propia a menos de X km**. X sale de la red y no de mirar
qué le conviene al modelo: es la mediana de la distancia de cada tienda propia a su vecina propia más
cercana, el espaciado que la cadena ya usa. La regla no ve la competencia, el ingreso, la
canibalización más allá de X ni el alquiler.

<!-- cifras-linea-base:inicio -->
La regla: **el hexágono libre con más población a 2,0 km y sin tienda propia a menos de 2,1 km**. X = 2,1 km, la mediana de la distancia de cada tienda propia a su tienda propia más cercana, redondeada a 0,1 km: el espaciado que la cadena ya usa.

|  | Regla simple | Modelo (sitio 1) |
|---|---:|---:|
| Zona | Noreste, a 4,7 km del centro | Norte, a 6,4 km del centro |
| Habitantes a 2,0 km | 98.025 | 68.228 |
| Venta nueva | Bs 2.145.534 | Bs 3.626.144 |
| Canibalización (a las tiendas propias) | −Bs 168.458 | −Bs 327.171 |
| Venta neta | Bs 1.977.076 | Bs 3.298.973 |
| Alquiler por m² | Bs 67 | Bs 65 |
| Alquiler del local | Bs 66.757 | Bs 65.351 |
| **Margen de contribución** | **Bs 148.200** | **Bs 440.423** |
| Competidores a 1 km | 2 | 0 |
| Tienda propia más cercana | 2,3 km | 2,5 km |
| Vía troncal a 1 km o menos | 4,1 km | 3,7 km |

Siguiendo la regla se dejan de ganar **Bs 292.223 al mes** de margen de contribución (66 % del margen del sitio 1). El sitio de la regla queda en el **puesto 73 de 474** hexágonos libres ordenados por margen. El sitio del modelo deja Bs 292.223 más de margen al mes que el sitio de la regla, sobre todo porque vende Bs 1.480.611 más (Bs 325.734 de margen; no tiene competidores a 1 km y el sitio de la regla, 2 competidores); además, paga Bs 1.405 menos de alquiler; en contra, le quita Bs 158.713 más a las tiendas propias (Bs 34.917 de margen).
<!-- cifras-linea-base:fin -->

## Validación del modelo de ventas

<!-- cifras-validacion:inicio -->
Validación dejando una tienda fuera (24 tiendas propias, 24 entrenamientos por modelo). Venta mensual en Bs.

| Modelo | MAPE | Sesgo (error medio) | Error absoluto medio | Tiendas con error > 20 % |
|---|---:|---:|---:|---:|
| Solo gravedad (Huff calibrado) | 13,0 % | +1,1 % | Bs 251.752 al mes | 5 de 24 |
| Huff + Ridge (línea base) | 10,5 % | +0,6 % | Bs 203.038 al mes | 1 de 24 |
| **Huff + gradient boosting** (elegido) | 7,5 % | −0,5 % | Bs 148.489 al mes | 0 de 24 |

El modelo elegido, Huff + gradient boosting, lleva el MAPE de 13,0 % (solo gravedad) a 7,5 %; lo que más pesa en el boosting: `ingreso_1500m` (0,56), `troncal_km` (0,15), `propias_2km` (0,12).
<!-- cifras-validacion:fin -->

![Venta observada contra predicha, dejando cada tienda fuera](docs/img/validacion.png)

Aquí «línea base» es la de aprendizaje automático (Ridge); la regla de expansión está en la sección
anterior. Cada punto es una tienda que el modelo no vio al entrenar; la banda gris es ±10 %. Con solo
gravedad varias tiendas se escapan más de un 20 %; los modelos que aprenden la corrección cierran la
nube. El gradient boosting se acerca al piso que pone el ruido de la simulación: un desvío de 7 % que
ningún atributo explica, con un error medio esperado de alrededor de 5,6 %. Ese error es del orden de
la caída de venta que cambiaría la recomendación (ver «Sensibilidad»).

## Sensibilidad

Se mueve **un supuesto a la vez** y se rehace el ranking por margen:

- **alquiler** de todos los locales ±30 %;
- **gasto** en la categoría de toda la ciudad ±20 %: se recalcula Huff con la demanda escalada. La
  corrección del modelo de ventas no cambia, y no es una aproximación: si todo el gasto escala igual,
  escalan igual la venta observada y la de Huff de las tiendas propias, y su cociente (lo que aprende
  el modelo) no se mueve;
- **exponente de distancia** de Huff ±25 % (de 1,5 a 2,5: cuánto pesa el tiempo de viaje): se
  recalculan el reparto de la red y la apertura en cada hexágono; la corrección del modelo de ventas
  de cada candidato y el factor observado de cada tienda propia **quedan los del caso base**, sin
  reentrenar.

Los **quiebres** dicen con qué multiplicador otro sitio alcanza al primero. El margen es lineal en el
alquiler, en el gasto y en la venta o el alquiler de un solo sitio, así que cada quiebre es una cuenta
exacta (las pruebas la comparan con el recálculo completo). Un quiebre fuera de ×0,5 a ×2 se informa
como «sin quiebre en un rango razonable».

<!-- cifras-sensibilidad:inicio -->
Moviendo un supuesto a la vez, el ganador **no cambia en ninguno de los 15 escenarios**. El margen del sitio 1 va de Bs 295.268 a Bs 585.578 al mes; lo que más lo mueve es el gasto en la categoría (×0,80: Bs 295.268; ×1,20: Bs 585.578). Su ventaja sobre el sitio 2 no baja de Bs 43.418 al mes.

| Supuesto | Valor | Ganador | Margen del ganador | ¿Cambia? | Margen del sitio 1 | Ventaja sobre el sitio 2 |
|---|---:|---|---:|:-:|---:|---:|
| Alquiler de todos los locales | ×0,70 | Sitio 1 | Bs 460.028 | no | Bs 460.028 | Bs 63.737 |
| Alquiler de todos los locales | ×0,85 | Sitio 1 | Bs 450.226 | no | Bs 450.226 | Bs 61.706 |
| Alquiler de todos los locales | ×1,00 | Sitio 1 | Bs 440.423 | no | Bs 440.423 | Bs 59.675 |
| Alquiler de todos los locales | ×1,15 | Sitio 1 | Bs 430.620 | no | Bs 430.620 | Bs 57.644 |
| Alquiler de todos los locales | ×1,30 | Sitio 1 | Bs 420.818 | no | Bs 420.818 | Bs 55.613 |
| Gasto en la categoría (toda la ciudad) | ×0,80 | Sitio 1 | Bs 295.268 | no | Bs 295.268 | Bs 45.032 |
| Gasto en la categoría (toda la ciudad) | ×0,90 | Sitio 1 | Bs 367.846 | no | Bs 367.846 | Bs 52.354 |
| Gasto en la categoría (toda la ciudad) | ×1,00 | Sitio 1 | Bs 440.423 | no | Bs 440.423 | Bs 59.675 |
| Gasto en la categoría (toda la ciudad) | ×1,10 | Sitio 1 | Bs 513.000 | no | Bs 513.000 | Bs 66.997 |
| Gasto en la categoría (toda la ciudad) | ×1,20 | Sitio 1 | Bs 585.578 | no | Bs 585.578 | Bs 74.318 |
| Exponente de distancia de Huff | 1,5 | Sitio 1 | Bs 423.926 | no | Bs 423.926 | Bs 43.418 |
| Exponente de distancia de Huff | 1,75 | Sitio 1 | Bs 433.474 | no | Bs 433.474 | Bs 52.474 |
| Exponente de distancia de Huff | 2 | Sitio 1 | Bs 440.423 | no | Bs 440.423 | Bs 59.675 |
| Exponente de distancia de Huff | 2,25 | Sitio 1 | Bs 445.028 | no | Bs 445.028 | Bs 65.302 |
| Exponente de distancia de Huff | 2,5 | Sitio 1 | Bs 447.426 | no | Bs 447.426 | Bs 69.586 |

**Quiebres:** con qué multiplicador otro sitio alcanza al sitio 1 (cuenta exacta: el margen es lineal en cada uno de estos datos). Un quiebre fuera de ×0,5 a ×2,0 se lee como «sin quiebre en un rango razonable».

| Dato que se mueve | Contra | Quiebre | En el quiebre | ¿Entre ×0,5 y ×2,0? |
|---|---|---:|---|:-:|
| Alquiler de todos los locales | sitio 2 | ×5,41 (+440,7 %) | alquiler del sitio 1: Bs 353 por m² | no |
| Alquiler de todos los locales | sitio 3 | ×5,76 (+476,3 %) | alquiler del sitio 1: Bs 377 por m² | no |
| Alquiler de todos los locales | cualquier hexágono libre (el primero es el sitio 2) | ×5,41 (+440,7 %) | alquiler del sitio 1: Bs 353 por m² | no |
| Gasto en la categoría (toda la ciudad) | sitio 2 | ×0,18 (−81,5 %) | gasto −82 % | no |
| Gasto en la categoría (toda la ciudad) | sitio 3 | ×0,17 (−82,6 %) | gasto −83 % | no |
| Gasto en la categoría (toda la ciudad) | cualquier hexágono libre (el primero es el sitio 2) | ×0,18 (−81,5 %) | gasto −82 % | no |
| Alquiler del sitio 1 | sitio 2 | ×1,91 (+91,3 %) | alquiler del sitio 1: Bs 125 por m² | **sí** |
| Alquiler del sitio 1 | sitio 3 | ×2,33 (+132,6 %) | alquiler del sitio 1: Bs 152 por m² | no |
| Venta nueva del sitio 1 | sitio 2 | ×0,93 (−7,5 %) | venta nueva del sitio 1: Bs 3.354.894 al mes | **sí** |
| Venta nueva del sitio 1 | sitio 3 | ×0,89 (−10,9 %) | venta nueva del sitio 1: Bs 3.232.153 al mes | **sí** |

**El quiebre más cercano.** Si la venta nueva real del sitio 1 resulta un 7,5 % menor que la estimada (menos de Bs 3.354.894 al mes en vez de Bs 3.626.144), conviene el sitio 2 (norte, a 7,4 km del centro). Es del orden del error medio del modelo con una tienda que no vio (MAPE 7,5 %): el dato que hay que ir a buscar es el potencial de venta del sitio (un conteo de tráfico frente al local, una encuesta de gasto en el barrio), más que el alquiler, que tendría que pasar de Bs 65 a Bs 125 por m² para cambiar la decisión.
<!-- cifras-sensibilidad:fin -->

![Tornado: margen del sitio 1 y su ventaja sobre el sitio 2 con cada supuesto movido](docs/img/sensibilidad.png)

## Límites

- **Los datos de demanda, ventas y alquiler son inventados, y los costos son supuestos.** Las cifras
  en Bs muestran el orden de magnitud del método, no el mercado de Santa Cruz.
- **Margen de contribución mensual, no rentabilidad.** No hay inversión inicial (obra, equipamiento,
  garantía del alquiler), ni maduración (un local nuevo vende menos los primeros meses), ni costos
  centrales. Sin eso no hay período de recupero ni valor actual.
- **24 tiendas son pocas para aprender.** La validación dejando una tienda fuera es la honesta con
  tan pocos datos, pero su MAPE tiene mucha varianza: con otra semilla puede cambiar varios puntos, y
  elegir el modelo por esa misma validación la hace algo optimista. El boosting además le da peso a
  `propias_2km`, que en la simulación no tiene ningún efecto: con 24 tiendas aparecen correlaciones
  espurias.
- **La sensibilidad mueve un supuesto a la vez**, no combinaciones. Con el exponente de Huff no se
  reentrena el modelo de ventas ni se recalibra la escala de Huff, así que también cambia el nivel de
  la venta, no solo su reparto.
- **Los quiebres de un solo sitio se miden contra los sitios 2 y 3**, que están en otras zonas (a
  1,2 km o más). Un hexágono vecino del sitio 1 es la misma zona y se decide en la visita de campo.
- **Distancia en línea recta**, no tiempo de viaje por calles, y la misma para quien va a pie o en
  auto. El alcance de 3 km y la fuga de 0,12 están fijos, no calibrados.
- **Cada sitio se evalúa solo.** El ranking son alternativas, no un plan: abrir dos se quitarían
  venta entre ellos. Para varias aperturas se elige el mejor, se lo agrega a la red y se recalcula.
- **Hexágonos con su gente en el centro.** Toda la demanda de un hexágono sale de su centro; el
  desfase de 0,25 km en la distancia evita que una tienda en el mismo hexágono quede a distancia cero.
- **Sin dinámica:** la competencia no reacciona a la apertura.

## Qué haría falta con datos de un negocio real

| Pieza | Fuente real |
|---|---|
| Población y hogares por zona | Censo de Población y Vivienda 2024 del INE, a nivel de manzana o zona censal, llevado a hexágonos. |
| Ingreso o nivel socioeconómico | Encuestas de hogares del INE, valor del suelo o del m², consumo con tarjeta por zona si hay acceso. |
| Gasto en la categoría | Encuesta de presupuestos familiares o la venta del propio cliente por zona de residencia. |
| Ventas por tienda | Venta mensual por punto de venta, al menos dos años, con m², horario y fecha de apertura. |
| De dónde vienen los clientes | Tarjeta de fidelidad, delivery o facturas con NIT: calibra el exponente de distancia y el alcance de Huff con datos. |
| Competencia | Relevamiento en campo o directorios comerciales, con tamaño y formato de cada local. |
| Alquiler | Cotizaciones de corredores para cada sitio finalista y los contratos vigentes de la cadena (Bs por m² al mes, garantía, actualización). |
| Margen bruto y costos del local | El estado de resultados por tienda: margen bruto real de la categoría, planilla y servicios por m². |
| Inversión y maduración | Costo de obra y equipamiento de las últimas aperturas y su curva de venta los primeros 12 a 24 meses: con eso, recupero y valor actual. |
| Distancia | Tiempo de viaje por la red vial (por ejemplo, OSRM sobre OpenStreetMap). |

Con eso el método es el mismo: Huff calibrado como base, el modelo de ventas validado dejando una
tienda fuera dice cuánto error esperar, el margen ordena los sitios y la sensibilidad dice qué dato
verificar en campo antes de firmar. Los modelos se validarían también en el tiempo (entrenar con un año,
medir el siguiente) y con las aperturas más recientes.

## Cómo reproducir

Python 3.12.

```bash
git clone https://github.com/nicolas-miranda-b/proyecto-1
cd proyecto-1
python3.12 -m venv .venv
.venv/bin/pip install -e ".[dev]"
make reproducir   # build + report + export-web, unos 20 segundos
make check        # ruff, formato, mypy estricto y pytest
```

| Comando | Qué escribe |
|---|---|
| `python -m geomodelo build` | En `outputs/`: `hexagonos.geojson`, `mejores_sitios.csv` (ranking por margen), `comparacion.csv`, `linea_base.csv`, `sensibilidad.csv`, `quiebres.csv`, `decision.json`, `validacion.csv`, `tiendas.csv` y `resumen.json` |
| `python -m geomodelo report` | `docs/img/*.png`, `outputs/reporte.md` y los bloques de cifras de este README |
| `python -m geomodelo export-web` | `outputs/web/geomodelo.json` y `vias.json` para la página, y compara sus claves con las publicadas |

Opciones útiles: `--semilla N` simula otra ciudad; `--rapido` corre una ciudad chica de 4 km de radio
(lo usan las pruebas); `export-web --referencia carpeta/` compara contra los archivos publicados de la
página; `export-web --solo-huff` exporta sin el modelo de ventas ni las claves nuevas, idéntico byte a
byte a la demo publicada (lo prueba `tests/test_determinismo.py`).

Todo es determinista: misma semilla, mismas cifras, y dos corridas seguidas dan archivos idénticos. El
ruido del alquiler sale de un generador aparte, derivado de la semilla, para no mover ninguna
extracción de la demo publicada.

## Para el desarrollador de la página

`export-web` **agrega** claves a `geomodelo.json`; las de antes no cambian de nombre, tipo ni
significado (`mejores` sigue siendo el ranking por venta neta). Con `--solo-huff` no se agrega nada.
Montos en Bs al mes, enteros; alquiler en Bs por m² al mes, con un decimal; distancias en km.

```text
hexagonos[]            + alquiler: número (Bs/m²/mes)   + margen: entero (Bs/mes, puede ser negativo)

comparacion: {
  unidades:   texto
  supuestos:  { local_m2: número, margen_bruto: número (fracción), costo_fijo: entero }
  ranking:    [h3, ...]                  # los 10 mejores por margen, separados ≥ 1,2 km
  sitios:     [Sitio, Sitio, Sitio]      # los 3 primeros de ranking
  por_que:    texto                      # «por qué gana el primero», generado
  dato_campo: texto                      # «qué dato de campo cambiaría la decisión», generado
}

Sitio: {
  h: h3, lon, lat: número, zona: texto,
  puesto: entero | null,        # en ranking por margen
  puesto_neta: entero | null,   # en el ranking por venta neta (mejores)
  puesto_libres: entero,        # entre todos los hexágonos libres, por margen
  venta, canibal, neta: entero, # Bs/mes
  alquiler: número,             # Bs/m²/mes
  alquiler_mes, costo_fijo, margen: entero,
  comp: entero,                 # competidores a 1 km
  propia_km: número,            # distancia a la tienda propia más cercana
  troncal_km: número,           # km de vía troncal a 1 km o menos
  pob_2km: entero               # habitantes a 2 km
}

sensibilidad: {
  rango_quiebre: [0.5, 2.0],
  factores: [{                  # en orden: "alquiler", "demanda", "exponente"
    id: texto, nombre: texto,
    valores: [{ mult: número, valor: número,      # valor = mult, o el exponente (1,5 a 2,5)
                ganador: h3, margen: entero, cambia: booleano,
                sitios: [entero, entero, entero] }]   # margen de los 3 sitios de comparacion
  }],
  quiebres: [{
    factor: "alquiler" | "demanda" | "alquiler_sitio" | "venta_sitio",
    nombre: texto,
    contra: "sitio 2" | "sitio 3" | "cualquier hexágono libre",
    rival: h3 | null,
    mult: número | null,        # multiplicador en que el rival alcanza al sitio 1
    umbral: número | null,      # el dato en el quiebre, en la unidad de abajo
    unidad: texto,
    en_rango: booleano          # dentro de rango_quiebre
  }]
}

linea_base: null | {
  regla: texto, criterio: texto, radio_km: número, distancia_km: número,
  regla_sitio: Sitio, modelo_sitio: Sitio,
  perdida: entero,              # Bs/mes que se dejan de ganar con la regla
  puesto: entero, libres: entero   # puesto del sitio de la regla entre los libres
}

validacion: {
  metodo: texto, tiendas: entero,
  modelos: [{ id: "huff" | "ridge" | "gbm", nombre: texto,
              mape: número (fracción), sesgo: número (fracción) }],
  elegido: texto                # id del modelo que corrige la venta de cada local nuevo
}
```

Al terminar, `export-web` compara la estructura con la muestra publicada: falla si falta una clave de
antes y acepta solo estas seis claves nuevas.

## Estructura

```
src/geomodelo/
  config.py       parámetros y supuestos con nombre (semilla, Huff, costos, sensibilidad)
  vias.py         carga de la red vial, índice vial, km por clase y máscara urbana
  grilla.py       grilla H3 con atributos y matriz de distancias
  simulacion.py   población, ingreso, tiendas y ventas observadas (simulados, documentados)
  huff.py         Huff vectorizado: reparto y efecto de abrir un local en cada candidato
  ventas.py       atributos del área de influencia, Ridge y gradient boosting, validación
  expansion.py    venta nueva, canibalización, venta neta y ranking con separación
  costos.py       alquiler simulado y margen de contribución
  pipeline.py     el cálculo completo, en orden, con el ranking por margen
  sensibilidad.py escenarios de un supuesto a la vez y quiebres analíticos
  linea_base.py   la regla simple de expansión contra el modelo
  comparacion.py  los tres mejores sitios lado a lado y las frases generadas
  decision.py     junta sensibilidad, comparación y línea base
  salidas.py      archivos de outputs/
  reporte.py      figuras, reporte y bloques del README
  web.py          JSON para la página y comparación de claves
  cli.py          python -m geomodelo
tests/            pytest (escenarios chicos y una corrida completa: la suite tarda unos 20 s)
data/             red vial de OSM y su licencia
docs/             método y figuras
outputs/          resultados de make reproducir
```

## Licencia

Código bajo licencia MIT (ver [`LICENSE`](LICENSE)), © 2026 Nicolás Miranda Bastos. Los datos de
`data/scz_vias.json` y lo derivado de ellos (`outputs/web/vias.json` y los atributos viales de
`outputs/hexagonos.geojson`) son de OpenStreetMap, © colaboradores de OpenStreetMap, bajo la ODbL 1.0
(ver [`data/LEEME.md`](data/LEEME.md)). Las figuras de `docs/img/` y la demo son obras producidas con
esos datos y llevan la atribución.
