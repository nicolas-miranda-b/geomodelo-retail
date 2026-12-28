# Geomodelo de expansión: dónde abrir la próxima tienda en Santa Cruz

[![CI](https://github.com/nicolas-miranda-b/geomodelo-retail/actions/workflows/ci.yml/badge.svg)](https://github.com/nicolas-miranda-b/geomodelo-retail/actions/workflows/ci.yml) · **Demo interactiva:** <https://nicolas-miranda-b.github.io/proyectos/geomodelo/>

Una cadena quiere abrir un local más en Santa Cruz de la Sierra: ¿en qué hexágono deja más margen a la
red, y cuánto se le puede creer a esa cifra antes de firmar el alquiler? La población es la del Censo
2024; las tiendas y las ventas son simuladas, así que la decisión del modelo se mide contra la verdad de
la simulación, y aquí se cuenta también cuando sale mal.

<!-- cifras-titular:inicio -->
**El modelo elige el sitio 1 (noreste, a 8,6 km del centro) y, en esta ciudad, se equivoca**: contra la verdad de la simulación ese sitio vende un 23 % menos que lo estimado y queda 27.º de 474 hexágonos libres; el mejor de verdad es el sitio 5 de su ranking. **Recomendación: usar el ranking del modelo como lista corta y verificar en campo la venta de cada finalista antes de firmar.** En 30 ciudades simuladas, decidir con el modelo deja de ganar una mediana de Bs 108.293 al mes frente al mejor sitio de verdad; con la regla simple, Bs 808.721; con la regla de gasto por tienda, Bs 403.927. **En esta ciudad pasa lo contrario: la regla de gasto por tienda elige mejor que el modelo**, y deja de ganar Bs 204.304 contra Bs 535.769. **El modelo juega con ventaja:** usa la misma gravedad con que se simularon las ventas (alcance de 3 km, exponente 2), y en un caso real nadie la conoce. Si el alcance real fuera de 5 km y el modelo no lo supiera, dejaría de ganar una mediana de Bs 269.595 y no acertaría el mejor sitio en ninguna de las 30 ciudades.

|  | Esta corrida |
|---|---|
| Sitio que elige el modelo | Sitio 1 (noreste, a 8,6 km del centro): margen estimado de **Bs 1.034.158 al mes** |
| Probabilidad de que sea el mejor | 41 % de ser el mejor de los 10 del ranking; 78 % de quedar entre los 3 primeros |
| Contra la verdad de la simulación | **Puesto 27 de 474** hexágonos libres: margen verdadero de Bs 671.392 al mes; la venta verdadera cae fuera del intervalo de 90 % |
| Dónde está el mejor de verdad | Sitio 5 del ranking del modelo (sur, a 8,2 km del centro): Bs 1.207.161 al mes |
| En 30 ciudades simuladas, lo que se deja de ganar (mediana) | Modelo: **Bs 108.293 al mes**; regla simple: Bs 808.721; regla de gasto por tienda: Bs 403.927 |
| Cuántas veces acierta el modelo | Elige el mejor de verdad en 8 de 30 ciudades; uno de los 3 mejores, en 17 |
| El ranking como lista corta | El mejor de verdad está entre los 10 del ranking en 14 de 30 ciudades; abriendo el mejor de esos 10 se dejaría de ganar una mediana de Bs 20.532 al mes |
| Si el alcance real fuera de 5 km, y no de 3 km | El modelo deja de ganar **Bs 269.595 al mes**, no elige el mejor de verdad en ninguna de las 30 y sus intervalos de 90 % cubren 74 % |
<!-- cifras-titular:fin -->

![Margen de los sitios del ranking con su incertidumbre y la verdad de la simulación](docs/img/incertidumbre.png)

Cada barra es el rango de margen que el modelo le da a un sitio de su ranking; el punto, su estimación;
el rombo naranja, lo que dejaría de verdad según la simulación (en un proyecto real no se ve hasta abrir).

**Cómo está hecho.** Hexágonos H3 sobre la red vial real y la población del censo; un modelo de gravedad
(Huff) y un gradient boosting, validado dejando una tienda fuera, estiman la venta de un local nuevo y lo
que les quita a las tiendas propias; el alquiler y los costos la vuelven margen. Encima, lo que hace
falta para decidir: intervalos conformales y la probabilidad de que cada sitio sea el mejor, un plan de
varias aperturas contra el óptimo exacto, por qué el modelo estima lo que estima y cuánto se pierde
decidiendo con él en otras ciudades simuladas (ver
[qué técnica responde qué pregunta](#qué-técnica-responde-qué-pregunta)).

> **Datos reales y simulados.** La red vial es real (© colaboradores de OpenStreetMap, ODbL) y la
> **población y el nivel socioeconómico son reales**: el Censo 2024 del INE por hexágono, del
> [censo-h3-bolivia](https://github.com/nicolas-miranda-b/censo-h3-bolivia). Las tiendas, la competencia, las ventas
> y el alquiler son **simulados** con una semilla fija; el gasto por persona, el local tipo, el margen
> bruto y el costo fijo son **supuestos**. No son datos de ningún cliente ni de ninguna empresa.

**Moneda y horizonte.** Todo en bolivianos (Bs) **al mes**, con el local ya maduro; el alquiler, en Bs
por m² al mes; las distancias, en km en línea recta.

**In English.** A retail site-selection case for Santa Cruz de la Sierra, Bolivia: an H3 hexagon grid on
the real OpenStreetMap road network, with real population and a relative income index from Bolivia's 2024
census; stores, sales and rent are simulated with a fixed seed, and spending per person and store costs
are stated assumptions. A Huff gravity model plus a gradient-boosting correction, validated leaving one
store out, scores every hexagon as a new store by monthly contribution margin: new sales minus
cannibalization of the existing network, times gross margin, minus rent and fixed costs. Because sales
are simulated, the pick is audited against the simulation's ground truth, in this city and in other
simulated cities. `make reproducir` regenerates every number, sentence and figure.

<!-- cifras-ingles:inicio -->
**Recommendation** (seed 20261128; 2024 census population and income index, simulated stores, sales and rent; amounts in bolivianos per month): use the model's ranking as a shortlist and verify each finalist's sales in the field before signing. The model picks site 1, 8.6 km north-east of the city centre, with an estimated contribution margin of **Bs 1,034,158 per month** (net sales Bs 5,966,224 × 22 % gross margin, minus Bs 58,411 rent and Bs 220,000 staff and utilities). **In this city that pick is wrong**: against the simulation's ground truth site 1 sells 23 % less than estimated, below the model's own 90 % prediction interval, earns Bs 671,392 per month and ranks 27th of 474 free hexagons; the true best site is site 5 in the model's ranking. Within the model, site 1 stays the winner in all 15 one-at-a-time scenarios (rent ±30 %, spending ±20 %, Huff distance exponent ±25 %); these move assumptions, not the error of the sales estimate. The nearest tipping point: if site 1's actual new sales come in 5.4 % below the estimate, site 2 wins. That is well within the model's error where the chain has no stores: 14.7 % (MAPE against ground truth, +7.9 % bias), versus 7.3 % leaving one store out. The field check that matters is the site's sales potential, not the rent. A simple rule of thumb (2.0 km catchment with the most people, no own store closer than 2.1 km) picks a site the model ranks 161 of 474 and, by the model's estimate, leaves Bs 816,014 per month on the table; against ground truth in this city, the rule's site leaves Bs 1,115,785 versus the true best and the model's pick Bs 535,769. Site 1 is the best of the 10 ranked sites in 41 % of 20,000 jackknife+ scenarios. Across 30 other simulated cities, scored against the simulation's ground truth, the model's pick leaves a median of Bs 108,293 per month on the table versus the best site (it picks the true best in 8 of 30 cities and one of the top 3 in 17); the rule of thumb, Bs 808,721; the spending-per-store rule, Bs 403,927. In this city it is the other way round: the spending-per-store rule picks better than the model (Bs 204,304 versus Bs 535,769). The model has an edge no real project has: it knows the gravity law that generated the sales (3 km reach, exponent 2). If the true law had a 5 km reach and exponent 2.0, its median loss would be Bs 269,595 per month, it would pick the true best in none of the 30 cities and its 90 % intervals would cover 74 %.
<!-- cifras-ingles:fin -->

## La pregunta

Una cadena con 24 locales quiere abrir uno más. La pregunta del directorio no es «¿dónde vende más un
local?» sino **«¿dónde deja más margen a la red, y qué tendría que pasar para que la respuesta cambie?»**.
Un local nuevo pegado a uno propio vende bien, pero buena parte de esa venta se la quita al vecino; un
local en una avenida cara puede vender más y dejar menos. Antes de firmar un alquiler hay que saber con
qué error se está estimando la venta y cuál es el dato que conviene ir a verificar.

## La recomendación en detalle

<!-- cifras:inicio -->
Semilla 20261128. Montos en **Bs al mes** (horizonte mensual, con el local ya maduro); alquiler en Bs por m² al mes. **Población e índice de ingreso del Censo 2024 (INE); tiendas, ventas y alquiler simulados; gasto por persona, local tipo, margen bruto y costo fijo, supuestos.**

**El sitio que elige el modelo: sitio 1, noreste, a 8,6 km del centro** (hexágono H3 `888b221b31fffff`). Margen de contribución estimado de **Bs 1.034.158 al mes**: venta neta de Bs 5.966.224 × 22 % de margen bruto, menos Bs 58.411 de alquiler (Bs 58 por m² × 1.000 m²) y Bs 220.000 de personal y servicios. Según el modelo (cifra estimada), con la regla simple se dejarían de ganar Bs 816.014 al mes (ver «Línea base»).

**Por qué gana en el modelo.** El sitio 1 deja Bs 84.527 más de margen al mes que el sitio 2, sobre todo porque vende Bs 1.376.656 más (Bs 302.864 de margen); en contra, le quita Bs 934.361 más a las tiendas propias (Bs 205.559 de margen) y paga Bs 12.778 más de alquiler. Al sitio 3 (noreste, a 7,9 km del centro) le saca Bs 119.086. Todas son cifras estimadas por el modelo.

**Qué dato de campo cambiaría la decisión.** Si la venta nueva real del sitio 1 resulta un 5,4 % menor que la estimada (menos de Bs 6.782.882 al mes en vez de Bs 7.167.094), conviene el sitio 2 (sur, a 9,8 km del centro). Es menos que el error del modelo donde no hay tiendas (MAPE 14,7 % contra la verdad de la simulación, con sesgo de +7,9 %; el 7,3 % de la validación dejando una tienda fuera solo mide entre tiendas): el dato que hay que ir a buscar es el potencial de venta del sitio (un conteo de tráfico frente al local, una encuesta de gasto en el barrio), más que el alquiler, que tendría que pasar de Bs 58 a Bs 143 por m² para cambiar la decisión.

**Cuánto creerle.** La venta nueva del sitio 1 está, con un 90 % de confianza nominal, entre Bs 5,88 y 9,17 millones al mes (jackknife+), y su margen entre Bs 750.442 y Bs 1.475.663. En 20.000 escenarios es el mejor de los 10 sitios del ranking en el 41 % y queda entre los 3 primeros en el 78 %: es la mejor apuesta del modelo, no una certeza.

**Contra la verdad de la simulación, el sitio 1 sale mal.** Vendería Bs 5.518.159 al mes, un 23 % menos que lo estimado: **el intervalo de 90 % del propio modelo no cubre la verdad**: la venta verdadera queda por debajo de su extremo bajo (Bs 5,88 millones) y el margen verdadero, por debajo de Bs 750.442. Dejaría Bs 671.392 al mes: puesto 27 de 474 hexágonos libres. La caída es más que el 5,4 % que cambiaría la decisión: el dato de campo de arriba es justo el que habría evitado el error. El mejor de verdad (Bs 1.207.161) es el sitio 5 de su ranking: con el sitio 1 se dejan de ganar Bs 535.769 al mes, 5,0 veces el arrepentimiento esperado que calcula el modelo (Bs 107.369).

**En otras ciudades.** Una ciudad es un solo sorteo. Repetida en 30 ciudades simuladas y medida contra la verdad de la simulación, la decisión del modelo deja de ganar una mediana de Bs 108.293 al mes frente al mejor sitio; la regla simple, Bs 808.721; la de gasto por tienda, Bs 403.927. El modelo elige el mejor de verdad en 8 de 30 y uno de los 3 mejores en 17. Solo 1 de las 30 deja de ganar más que esta ciudad (Bs 535.769): es un mal sorteo, no el caso típico (ver «Contra la verdad de la simulación»). **El modelo juega con ventaja:** usa la misma gravedad con que se simularon las ventas (alcance de 3 km, exponente 2), y en un caso real nadie la conoce. Si el alcance real fuera de 5 km y el modelo no lo supiera, dejaría de ganar una mediana de Bs 269.595 y no acertaría el mejor sitio en ninguna de las 30 ciudades.

**Los 3 mejores sitios por margen estimado, lado a lado:**

|  | Sitio 1 | Sitio 2 | Sitio 3 |
|---|---:|---:|---:|
| Zona | Noreste, a 8,6 km del centro | Sur, a 9,8 km del centro | Noreste, a 7,9 km del centro |
| Venta nueva | Bs 7.167.094 | Bs 5.790.438 | Bs 5.835.905 |
| Canibalización (a las tiendas propias) | −Bs 1.200.870 | −Bs 266.510 | −Bs 352.303 |
| Venta neta | Bs 5.966.224 | Bs 5.523.928 | Bs 5.483.602 |
| Alquiler por m² | Bs 58 | Bs 46 | Bs 71 |
| Alquiler del local | Bs 58.411 | Bs 45.633 | Bs 71.320 |
| **Margen de contribución** | **Bs 1.034.158** | **Bs 949.631** | **Bs 915.072** |
| Competidores a 1 km | 0 | 0 | 0 |
| Tienda propia más cercana | 3,6 km | 4,3 km | 4,9 km |
| Vía troncal a 1 km o menos | 0,0 km | 0,0 km | 0,0 km |
| Puesto por venta neta | 1 | 2 | 3 |

**Los 10 mejores sitios por margen estimado** (separados al menos 1,2 km, sin celdas que ya tienen tienda; la columna «puesto por venta neta» es el ranking sin costos):

| # | Zona | Venta nueva | Canibalización | Venta neta | Alquiler por m² | Margen de contribución | Puesto por venta neta | Competidores a 1 km |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | Noreste, a 8,6 km del centro | Bs 7.167.094 | Bs 1.200.870 | Bs 5.966.224 | Bs 58 | **Bs 1.034.158** | 1 | 0 |
| 2 | Sur, a 9,8 km del centro | Bs 5.790.438 | Bs 266.510 | Bs 5.523.928 | Bs 46 | **Bs 949.631** | 2 | 0 |
| 3 | Noreste, a 7,9 km del centro | Bs 5.835.905 | Bs 352.303 | Bs 5.483.602 | Bs 71 | **Bs 915.072** | 3 | 0 |
| 4 | Noreste, a 6,3 km del centro | Bs 5.348.876 | Bs 48.672 | Bs 5.300.204 | Bs 64 | **Bs 881.860** | 4 | 0 |
| 5 | Sur, a 8,2 km del centro | Bs 6.478.536 | Bs 1.258.729 | Bs 5.219.807 | Bs 89 | **Bs 839.680** | 6 | 1 |
| 6 | Noreste, a 9,5 km del centro | Bs 6.987.546 | Bs 1.960.707 | Bs 5.026.839 | Bs 53 | **Bs 833.061** | 7 | 0 |
| 7 | Norte, a 6,9 km del centro | Bs 5.773.863 | Bs 523.437 | Bs 5.250.426 | Bs 113 | **Bs 822.040** | 5 | 0 |
| 8 | Noreste, a 9,5 km del centro | Bs 5.129.851 | Bs 232.896 | Bs 4.896.956 | Bs 45 | **Bs 812.190** | 9 | 0 |
| 9 | Noreste, a 7,0 km del centro | Bs 5.984.013 | Bs 1.099.656 | Bs 4.884.356 | Bs 60 | **Bs 794.907** | 10 | 0 |
| 10 | Noreste, a 10,2 km del centro | Bs 5.538.300 | Bs 727.574 | Bs 4.810.726 | Bs 53 | **Bs 785.796** | — | 0 |
<!-- cifras:fin -->

![De la venta al margen de contribución en los tres mejores sitios](docs/img/comparacion.png)

Cada puente parte del margen bruto de la venta nueva y le resta el margen que pierden las tiendas
propias, el alquiler y el personal y los servicios.

## Qué técnica responde qué pregunta

<!-- cifras-tecnicas:inicio -->
| Técnica | Pregunta | Resultado | Contra la línea base |
|---|---|---|---|
| Intervalos de predicción **jackknife+** (conformal, con los modelos dejando una tienda fuera) | ¿Entre qué valores está la venta de cada sitio? | Sitio 1: Bs 5,88 a 9,17 millones al 90 %; su venta verdadera (Bs 5,52 millones) cae **fuera**. Cubren 76 % de los hexágonos libres aquí; 86 % en promedio de 30 ciudades | Intervalo normal: cubre 65 % aquí. Jackknife+ cubre más, pero menos que lo nominal |
| **Simulación** de escenarios de venta | ¿Con qué probabilidad el sitio 1 es el mejor? | 41 % de ser el mejor de 10; 78 % de quedar entre los 3 primeros. De verdad, en esta ciudad no lo es: deja de ganar Bs 535.769 frente al mejor del ranking, 5,0 veces el arrepentimiento esperado que calcula el modelo (Bs 107.369) | Calibrada en 30 ciudades: estima 50 % y acierta 50 % |
| **Optimización** de varias aperturas (greedy con Huff recalculado y enumeración exacta) | ¿Dónde abrir 10 locales a la vez? | El plan conjunto deja Bs 5.172.432 al mes; a 0,7 % del óptimo exacto con 4 aperturas | Abrir los 10 primeros del ranking: Bs 2.698.345 (la tabla promete Bs 8.668.395) |
| **Explicabilidad**: importancia por permutación, dependencia parcial y cascada | ¿Qué usa el modelo y dónde falla? | `troncal_km` sube el MAPE 3,2 puntos; `dist_centro_km`, sin efecto en la simulación, 1,1 | La importancia por impureza no distingue lo espurio de lo real |
| **Verdad de la simulación** y réplicas en otras ciudades | ¿Cuánto margen se pierde decidiendo con el modelo? | En esta ciudad el sitio 1 queda **27.º de 474**. En 30 ciudades, mediana de Bs 108.293 al mes frente al mejor sitio. MAPE donde no hay tiendas: 14,7 % (7,3 % dejando una tienda fuera) | Regla simple: Bs 808.721; regla de gasto por tienda: Bs 403.927; solo gravedad: Bs 297.457; boosting fijo: Bs 127.100 (ciudad por ciudad, el modelo elegido le gana en 5, empata en 18 y pierde en 7) |
<!-- cifras-tecnicas:fin -->

Por qué estas y no otras: con 24 tiendas no hay datos para un modelo más grande, así que lo que más
cambia la decisión no es exprimir el error sino **decir cuánto vale la cifra** (jackknife+ reusa los 24
modelos de la validación, sin reentrenar ni suponer normalidad), **decidir en conjunto** (la tabla de
sitios sola lleva a abrir locales que se comen entre sí) y **medir la decisión, no solo el modelo**
(como las ventas son simuladas, se conoce la regla verdadera y se puede contar el margen que se pierde;
en un proyecto real eso solo se sabe después de abrir).

## Recorrido de 3 minutos

1. **La respuesta (30 s).** Lee el titular de arriba: qué sitio elige el modelo, cómo le va contra la
   verdad de la simulación y qué hacer con eso.
2. **Cuánto creerle (30 s).** Mira la figura de apertura (`docs/img/incertidumbre.png`): el rango que el
   modelo le da a cada sitio y dónde cae la verdad.
3. **Por qué ese sitio (30 s).** Mira la figura de los tres puentes (`docs/img/comparacion.png`): de
   dónde sale, en el modelo, la diferencia entre el sitio 1 y los otros dos.
4. **Dónde queda (30 s).** Mira el mapa de venta neta (`docs/img/venta_neta.png`): los mejores sitios
   por margen y por qué el centro, con más gasto, no conviene.
5. **Qué la cambiaría (30 s).** Mira el tornado (`docs/img/sensibilidad.png`) y la tabla de quiebres
   en [Sensibilidad](#sensibilidad): supuestos movidos dentro del modelo, y el dato de campo que decide.
6. **Cuánto vale tener el modelo (15 s).** Lee el final de
   [Línea base](#línea-base-dos-reglas-simples): cuánto se pierde con dos reglas simples, estimado y de
   verdad, y por qué una de ellas elige mejor que el modelo en esta ciudad.
7. **Cuántos abrir (15 s).** Mira el plan de aperturas (`docs/img/aperturas.png`).
8. **Dónde falla (30 s).** Lee [Contra la verdad de la simulación](#contra-la-verdad-de-la-simulación)
   y mira las réplicas (`docs/img/replicas.png`): el modelo sobreestima los barrios donde la cadena no
   tiene tiendas, que es justo donde recomienda. En la mediana de las ciudades decide mejor que las dos
   reglas simples; en esta, la regla de gasto por tienda elige mejor. La última tabla dice cuánto empeora
   si la gravedad real no es la que el modelo supone.

## Datos y licencias

<!-- cifras-datos:inicio -->
| Pieza | Cifra | Origen |
|---|---|---|
| Red vial: avenidas y calles principales | 3.935 vías, 977 km | **Real.** OpenStreetMap, ODbL |
| Hexágonos H3 de resolución 8 (0,72 km² cada uno) | 544 | **Real**, calculado de la red vial |
| Habitantes en la grilla | 1.419.203 en 459 hexágonos (de 2.060.163 en el área metropolitana) | **Real.** Censo 2024 del INE por hexágono ([censo-h3-bolivia](https://github.com/nicolas-miranda-b/censo-h3-bolivia)) |
| Índice de ingreso del barrio (1 a 5) | percentil de población del nivel socioeconómico del censo | **Real**, relativo (no es un ingreso en Bs) |
| Gasto mensual en la categoría | Bs 198,7 millones (Bs 72 a 208 por persona según el índice) | **Supuesto** sobre población real |
| Tiendas propias y de la competencia | 24 y 52 | **Simulado** |
| Venta observada de las tiendas propias | Bs 73,4 millones al mes | **Simulado** |
| Alquiler de un local | Bs 34 a 208 por m² al mes (mediana Bs 75) | **Simulado** sobre supuestos |
| Local tipo | 1.000 m² | **Supuesto** |
| Margen bruto de la categoría | 22 % de la venta | **Supuesto** |
| Personal y servicios del local | Bs 220.000 al mes | **Supuesto** |
| Alquiler de todos los locales | ×0,7 a ×1,3 | **Escenario** (sensibilidad) |
| Gasto en la categoría de toda la ciudad | ×0,8 a ×1,2 | **Escenario** (sensibilidad) |
| Exponente de distancia de Huff | 1,5 a 2,5 (base 2) | **Escenario** (sensibilidad) |

Con esos supuestos, 269 de los 474 hexágonos libres dejarían un margen de contribución positivo.
<!-- cifras-datos:fin -->

- **Real:** la red vial de OpenStreetMap (© colaboradores de OpenStreetMap, ODbL 1.0) y lo que se
  calcula de ella, y la población por hexágono del Censo 2024 del INE con su índice de nivel
  socioeconómico ([censo-h3-bolivia](https://github.com/nicolas-miranda-b/censo-h3-bolivia)). Detalle, fuentes y
  huellas de los archivos en [`data/LEEME.md`](data/LEEME.md). La ciudad simulada de la primera versión
  sigue disponible con `--poblacion simulada`.
- **Simulado:** todo lo que en un proyecto real son datos del cliente o del mercado. Las reglas están
  en `simulacion.py` y `costos.py`, y las fórmulas en [`docs/metodo.md`](docs/metodo.md). Como los
  efectos los pone la simulación, que el modelo los aprenda muestra que el método funciona; no descubre
  nada sobre Santa Cruz.
- **Supuesto:** el local tipo, el margen bruto, el costo fijo y los coeficientes del alquiler, con
  nombre en `src/geomodelo/config.py` (`SupuestosCosto`). Son órdenes de magnitud para un local
  comercial grande en Santa Cruz, **no relevados: hay que confirmarlos con corredores inmobiliarios y
  con el negocio** antes de usar una cifra en Bs.
- **Escenario:** los valores que mueve la sensibilidad (`SupuestosSensibilidad`).

### Cobertura del censo: lo que el INE no publica

No todos los hexágonos de la grilla traen un dato del censo, y no es lo mismo que falte porque no
vive nadie que porque el INE no lo publica a esa escala. Cada hexágono lleva su estado
(`cobertura_censo` en `outputs/hexagonos.geojson`, `cob` en el JSON de la página), y la decisión se
prueba contra una cota de lo que falta, **sin reconstruir el dato reservado** (`cobertura.py`; el
método, en [`docs/metodo.md`](docs/metodo.md#cobertura-lo-que-el-ine-no-publica-coberturapy)).

<!-- cifras-cobertura:inicio -->
| Estado del hexágono en el censo | `cobertura_censo` | Hexágonos | Habitantes en el modelo |
|---|---|---:|---:|
| Ficha propia del INE | `hexagono` | 454 | 1.419.139 |
| Estimado de un grupo de hexágonos no publicados | `grupo_r7` | 5 | 64 |
| El INE no lo publica a esta escala | `sin_dato` | 14 | 0 (tienen gente; no se sabe cuánta) |
| Sin manzanos del censo | `sin_manzanos` | 71 | 0 (el censo no les asigna a nadie) |

Los 14 hexágonos sin dato entran al modelo con 0 habitantes, y eso subestima su demanda. Lo que hay ahí no se reconstruye: lo único que se sabe, y es público, es que en los seis municipios el censo no ubica por hexágono a **2.163 personas**, repartidas en 237 hexágonos sin dato (unas 9 por hexágono). Ninguno puede tener más que esas 2.163.

**Cota.** Con las 2.163 personas en *cada uno* de los 14 (30.282 en total: 2,1 % de la grilla, y 14 veces toda la gente sin ubicar del área):

- **con el modelo de ventas fijo** (se rehace Huff con esa demanda, como en la sensibilidad), los 3 mejores sitios son los mismos y en el mismo orden, y el margen del sitio 1 no cambia (Bs 1.034.158). El hexágono sin dato más cercano a un sitio del ranking está a 4,0 km, fuera del alcance de 3 km de Huff: su gente no le compra a ninguno.
- **rehaciendo todo** (las ventas simuladas de las tiendas y el modelo de ventas, con esa población), los 3 mejores sitios son los mismos y en el mismo orden, y el margen del sitio 1 pasa de Bs 1.034.158 a Bs 1.024.450 (−0,9 %). Como con el modelo fijo no cambia, lo que se mueve aquí no es la demanda del sitio 1 sino el modelo de ventas, que se reentrena con las ventas simuladas de las 24 tiendas.

De los 474 hexágonos libres, 14 son hexágonos sin dato y otros 51 tienen uno a 1 km o menos; ninguno está entre los 10 del ranking. El mejor hexágono sin dato está en el puesto 111 por margen; con la cota subiría al 92.
<!-- cifras-cobertura:fin -->

Código bajo licencia MIT. Los datos viales y lo derivado de ellos se distribuyen bajo la ODbL (ver
[Licencia](#licencia)).

## Método

1. **La ciudad en hexágonos.** Grilla H3 de resolución 8 (0,72 km², unas siete cuadras) sobre la red
   vial real. Cada hexágono lleva su distancia al centro y los km de vía por clase.
2. **Cuánta gente y cuánto gasta** (real y supuesto). Población de cada hexágono según el Censo 2024
   del INE; un índice de ingreso de 1 a 5 que es la posición del hexágono en el nivel socioeconómico del
   censo (percentil de población); gasto en la categoría según ese índice (supuesto). Demanda =
   población × gasto.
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

9. **Incertidumbre** (`incertidumbre.py`). Intervalos jackknife+ de la venta de cada candidato con
   los 24 modelos de la validación, y escenarios para la probabilidad de que cada sitio sea el mejor.
10. **Varias aperturas** (`aperturas.py`). Plan greedy con Huff recalculado sobre la red ampliada, contra
    el óptimo exacto en una instancia chica y contra abrir los primeros del ranking.
11. **Explicación** (`explicacion.py`). Importancia por permutación dejando una tienda fuera,
    dependencia parcial contra el efecto simulado y la cascada del sitio 1.
12. **Contra la verdad** (`verdad.py`, `replicas.py`). La venta que tendría de verdad un local nuevo,
    con la regla de la simulación, y la decisión repetida en otras ciudades simuladas.

Las fórmulas, con el lugar del código donde está cada una, en [`docs/metodo.md`](docs/metodo.md).

![Venta neta de un local nuevo y los 10 mejores sitios por margen](docs/img/venta_neta.png)

El mapa de venta neta no se parece al de demanda: el centro tiene más gasto, pero ya está cubierto por
tiendas propias (canibalización alta) y por la competencia. Con la población del censo, los mejores
sitios quedan en la periferia del noreste y del sur, en barrios densos de ingreso bajo a medio que la red
simulada no cubre. Con la ciudad simulada de la primera versión, que ponía la gente más cerca del centro,
quedaban en el norte: la población real cambia la recomendación.

![Demanda mensual por hexágono, tiendas propias y competencia](docs/img/demanda.png)

## Línea base: dos reglas simples

¿Hace falta el modelo? Una cadena sin modelo podría usar una regla así: **abrir en el hexágono libre
con más población a 2 km, sin ninguna tienda propia a menos de X km**. X sale de la red y no de mirar
qué le conviene al modelo: es la mediana de la distancia de cada tienda propia a su vecina propia más
cercana, el espaciado que la cadena ya usa. La regla no ve la competencia, el ingreso, la
canibalización más allá de X ni el alquiler.

Ganarle a esa regla dice poco, porque no mira a la competencia. La segunda sí: **abrir en el hexágono
libre con más gasto a 3 km por cada tienda que ya hay a 3 km, contando la nueva**. Se calcula en una
planilla con la población, un gasto por persona y un mapa de tiendas. En esta ciudad elige mejor que el
modelo; en la mediana de las ciudades simuladas, el modelo le gana.

<!-- cifras-linea-base:inicio -->
La regla simple: **el hexágono libre con más población a 2,0 km y sin tienda propia a menos de 2,1 km**. X = 2,1 km, la mediana de la distancia de cada tienda propia a su tienda propia más cercana, redondeada a 0,1 km: el espaciado que la cadena ya usa.

La regla de gasto por tienda: **el hexágono libre con más gasto a 3,0 km / (1 + tiendas a 3,0 km)**, contando las tiendas propias, las de la competencia y la nueva.

Las cifras de la tabla son las que estima el modelo; la última fila, la verdad de la simulación.

|  | Regla simple | Regla de gasto por tienda | Modelo (sitio 1) |
|---|---:|---:|---:|
| Zona | Sureste, a 8,4 km del centro | Noreste, a 7,8 km del centro | Noreste, a 8,6 km del centro |
| Habitantes a 2,0 km | 102.482 | 67.757 | 77.853 |
| Venta nueva | Bs 4.294.062 | Bs 6.480.801 | Bs 7.167.094 |
| Canibalización (a las tiendas propias) | −Bs 2.019.263 | −Bs 871.021 | −Bs 1.200.870 |
| Venta neta | Bs 2.274.799 | Bs 5.609.780 | Bs 5.966.224 |
| Alquiler por m² | Bs 62 | Bs 67 | Bs 58 |
| Alquiler del local | Bs 62.312 | Bs 66.733 | Bs 58.411 |
| **Margen de contribución** | **Bs 218.144** | **Bs 947.418** | **Bs 1.034.158** |
| Competidores a 1 km | 1 | 0 | 0 |
| Tienda propia más cercana | 2,3 km | 4,1 km | 3,6 km |
| Vía troncal a 1 km o menos | 0,0 km | 0,0 km | 0,0 km |
| Margen verdadero (verdad de la simulación) | Bs 91.376 | Bs 1.002.858 | Bs 671.392 |

**Según el modelo** (cifras estimadas), siguiendo la regla simple se dejan de ganar **Bs 816.014 al mes** de margen de contribución (79 % del margen estimado del sitio 1). El sitio de la regla queda en el **puesto 161 de 474** hexágonos libres ordenados por margen estimado. El sitio del modelo deja Bs 816.014 más de margen al mes que el sitio de la regla, sobre todo porque vende Bs 2.873.032 más (Bs 632.067 de margen; no tiene competidores a 1 km y el sitio de la regla, 1 competidor); además, le quita Bs 818.393 menos a las tiendas propias (Bs 180.046 de margen; su tienda propia más cercana está a 3,6 km y la del sitio de la regla, a 2,3 km) y paga Bs 3.901 menos de alquiler. Siguiendo la de gasto por tienda se dejan de ganar Bs 86.740; su sitio queda en el puesto 5.

**Contra la verdad de la simulación** (cifras verdaderas), el sitio de la regla deja Bs 91.376 al mes (puesto 187 de 474) y el del modelo, Bs 671.392 (puesto 27): la ventaja verdadera del sitio del modelo sobre el de la regla es de **Bs 580.016 al mes**; la estimada, Bs 816.014. Frente al mejor sitio de verdad, la regla deja de ganar Bs 1.115.785 y el modelo, Bs 535.769 (ver «Contra la verdad de la simulación»).

**La segunda regla es más difícil de ganar** (el hexágono libre con más gasto a 3,0 km / (1 + tiendas a 3,0 km)). **En esta ciudad pasa lo contrario: la regla de gasto por tienda elige mejor que el modelo**, y deja de ganar Bs 204.304 contra Bs 535.769. En la mediana de 30 ciudades simuladas, el modelo deja de ganar Bs 108.293 y esta regla, Bs 403.927: ciudad por ciudad, el modelo elige mejor en 20, igual en 3 y peor en 7.
<!-- cifras-linea-base:fin -->

## Validación del modelo de ventas

<!-- cifras-validacion:inicio -->
Validación dejando una tienda fuera (24 tiendas propias, 24 entrenamientos por modelo). Venta mensual en Bs.

| Modelo | MAPE | Sesgo (error medio) | Error absoluto medio | Tiendas con error > 20 % |
|---|---:|---:|---:|---:|
| Solo gravedad (Huff calibrado) | 11,1 % | +0,9 % | Bs 356.290 al mes | 2 de 24 |
| Huff + Ridge (línea base) | 12,6 % | +2,5 % | Bs 388.117 al mes | 3 de 24 |
| **Huff + gradient boosting** (elegido) | 7,3 % | −0,6 % | Bs 227.206 al mes | 2 de 24 |

El modelo elegido, Huff + gradient boosting, lleva el MAPE de 11,1 % (solo gravedad) a 7,3 %; lo que más pesa en el boosting: `troncal_km` (0,39), `ingreso_1500m` (0,20), `dist_centro_km` (0,08).
<!-- cifras-validacion:fin -->

![Venta observada contra predicha, dejando cada tienda fuera](docs/img/validacion.png)

Aquí «línea base» es la de aprendizaje automático (Ridge); la regla de expansión está en la sección
anterior. Cada punto es una tienda que el modelo no vio al entrenar; la banda gris es ±10 %. La
corrección lineal (Ridge) no le gana a la gravedad sola: con 24 tiendas y 10 atributos, una recta agrega
más ruido que señal, y el efecto del ingreso del barrio es una curva en S. El gradient boosting sí
aprende la corrección y se acerca al piso que pone el ruido de la simulación: un desvío de 7 % que ningún
atributo explica, con un error medio esperado de alrededor de 5,6 %. Ese error es del orden de la caída
de venta que cambiaría la recomendación (ver «Sensibilidad»), y es el error **entre tiendas**: en los
hexágonos sin tienda, que es donde se abre, el error es mayor y tiene sesgo (ver
[Contra la verdad de la simulación](#contra-la-verdad-de-la-simulación)).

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
Moviendo un supuesto a la vez, el ganador **no cambia en ninguno de los 15 escenarios**. Eso es **dentro del modelo**: los escenarios mueven supuestos (alquiler, gasto, exponente de Huff), no el error de la venta estimada de cada sitio. Contra la verdad de la simulación, el sitio 1 queda 27.º de 474 hexágonos libres (ver «Contra la verdad de la simulación»). El margen del sitio 1 va de Bs 771.644 a Bs 1.296.672 al mes; lo que más lo mueve es el gasto en la categoría (×0,80: Bs 771.644; ×1,20: Bs 1.296.672). Su ventaja sobre el sitio 2 no baja de Bs 54.064 al mes.

| Supuesto | Valor | Ganador | Margen del ganador | ¿Cambia? | Margen del sitio 1 | Ventaja sobre el sitio 2 |
|---|---:|---|---:|:-:|---:|---:|
| Alquiler de todos los locales | ×0,70 | Sitio 1 | Bs 1.051.681 | no | Bs 1.051.681 | Bs 88.360 |
| Alquiler de todos los locales | ×0,85 | Sitio 1 | Bs 1.042.920 | no | Bs 1.042.920 | Bs 86.443 |
| Alquiler de todos los locales | ×1,00 | Sitio 1 | Bs 1.034.158 | no | Bs 1.034.158 | Bs 84.527 |
| Alquiler de todos los locales | ×1,15 | Sitio 1 | Bs 1.025.396 | no | Bs 1.025.396 | Bs 82.610 |
| Alquiler de todos los locales | ×1,30 | Sitio 1 | Bs 1.016.634 | no | Bs 1.016.634 | Bs 80.693 |
| Gasto en la categoría (toda la ciudad) | ×0,80 | Sitio 1 | Bs 771.644 | no | Bs 771.644 | Bs 65.066 |
| Gasto en la categoría (toda la ciudad) | ×0,90 | Sitio 1 | Bs 902.901 | no | Bs 902.901 | Bs 74.796 |
| Gasto en la categoría (toda la ciudad) | ×1,00 | Sitio 1 | Bs 1.034.158 | no | Bs 1.034.158 | Bs 84.527 |
| Gasto en la categoría (toda la ciudad) | ×1,10 | Sitio 1 | Bs 1.165.415 | no | Bs 1.165.415 | Bs 94.257 |
| Gasto en la categoría (toda la ciudad) | ×1,20 | Sitio 1 | Bs 1.296.672 | no | Bs 1.296.672 | Bs 103.988 |
| Exponente de distancia de Huff | 1,5 | Sitio 1 | Bs 1.055.893 | no | Bs 1.055.893 | Bs 54.064 |
| Exponente de distancia de Huff | 1,75 | Sitio 1 | Bs 1.046.140 | no | Bs 1.046.140 | Bs 68.382 |
| Exponente de distancia de Huff | 2 | Sitio 1 | Bs 1.034.158 | no | Bs 1.034.158 | Bs 84.527 |
| Exponente de distancia de Huff | 2,25 | Sitio 1 | Bs 1.019.320 | no | Bs 1.019.320 | Bs 101.318 |
| Exponente de distancia de Huff | 2,5 | Sitio 1 | Bs 1.001.078 | no | Bs 1.001.078 | Bs 117.566 |

**Quiebres:** con qué multiplicador otro sitio alcanza al sitio 1 (cuenta exacta: el margen es lineal en cada uno de estos datos). Un quiebre fuera de ×0,5 a ×2,0 se lee como «sin quiebre en un rango razonable».

| Dato que se mueve | Contra | Quiebre | En el quiebre | ¿Entre ×0,5 y ×2,0? |
|---|---|---:|---|:-:|
| Alquiler de todos los locales | sitio 2 | ×7,61 (+661,5 %) | alquiler del sitio 1: Bs 445 por m² | no |
| Alquiler de todos los locales | sitio 3 | no se cruzan | — | no |
| Alquiler de todos los locales | cualquier hexágono libre (el primero es el sitio 2) | ×7,61 (+661,5 %) | alquiler del sitio 1: Bs 445 por m² | no |
| Gasto en la categoría (toda la ciudad) | sitio 2 | ×0,13 (−86,9 %) | gasto −87 % | no |
| Gasto en la categoría (toda la ciudad) | sitio 3 | no se cruzan | — | no |
| Gasto en la categoría (toda la ciudad) | cualquier hexágono libre (el primero es el sitio 2) | ×0,13 (−86,9 %) | gasto −87 % | no |
| Alquiler del sitio 1 | sitio 2 | ×2,45 (+144,7 %) | alquiler del sitio 1: Bs 143 por m² | no |
| Alquiler del sitio 1 | sitio 3 | ×3,04 (+203,9 %) | alquiler del sitio 1: Bs 177 por m² | no |
| Venta nueva del sitio 1 | sitio 2 | ×0,95 (−5,4 %) | venta nueva del sitio 1: Bs 6.782.882 al mes | **sí** |
| Venta nueva del sitio 1 | sitio 3 | ×0,92 (−7,6 %) | venta nueva del sitio 1: Bs 6.625.796 al mes | **sí** |

**El quiebre más cercano.** Si la venta nueva real del sitio 1 resulta un 5,4 % menor que la estimada (menos de Bs 6.782.882 al mes en vez de Bs 7.167.094), conviene el sitio 2 (sur, a 9,8 km del centro). Es menos que el error del modelo donde no hay tiendas (MAPE 14,7 % contra la verdad de la simulación, con sesgo de +7,9 %; el 7,3 % de la validación dejando una tienda fuera solo mide entre tiendas): el dato que hay que ir a buscar es el potencial de venta del sitio (un conteo de tráfico frente al local, una encuesta de gasto en el barrio), más que el alquiler, que tendría que pasar de Bs 58 a Bs 143 por m² para cambiar la decisión.
<!-- cifras-sensibilidad:fin -->

![Tornado: margen del sitio 1 y su ventaja sobre el sitio 2 con cada supuesto movido](docs/img/sensibilidad.png)

## Incertidumbre de la recomendación

La sensibilidad mueve un supuesto por vez. Aquí se pregunta otra cosa: con el error que el modelo de
ventas tiene de verdad, ¿qué tan seguro es que el sitio 1 sea el mejor? Método en
[`docs/metodo.md`](docs/metodo.md#14-incertidumbre-incertidumbrepy).

<!-- cifras-incertidumbre:inicio -->
Intervalos de predicción **jackknife+** al 90 % con los 24 modelos de la validación dejando una tienda fuera, y 20.000 escenarios para la probabilidad de que cada sitio del ranking sea el mejor. Canibalización y alquiler fijos. Bs al mes.

| # | Zona | Venta nueva | Intervalo de 90 % | Margen | Intervalo de 90 % | El mejor | Entre los 3 mejores |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | Noreste, a 8,6 km del centro | Bs 7.167.094 | Bs 5,88 a 9,17 millones | Bs 1.034.158 | Bs 750.442 a Bs 1.475.663 | 41 % | 78 % |
| 2 | Sur, a 9,8 km del centro | Bs 5.790.438 | Bs 4,76 a 7,41 millones | Bs 949.631 | Bs 722.028 a Bs 1.306.818 | 15 % | 56 % |
| 3 | Noreste, a 7,9 km del centro | Bs 5.835.905 | Bs 4,77 a 7,56 millones | Bs 915.072 | Bs 679.960 a Bs 1.294.078 | 11 % | 45 % |
| 4 | Noreste, a 6,3 km del centro | Bs 5.348.876 | Bs 4,46 a 6,62 millones | Bs 881.860 | Bs 686.009 a Bs 1.162.317 | 7 % | 32 % |
| 5 | Sur, a 8,2 km del centro | Bs 6.478.536 | Bs 5,39 a 8,01 millones | Bs 839.680 | Bs 600.957 a Bs 1.177.125 | 5 % | 19 % |
| 6 | Noreste, a 9,5 km del centro | Bs 6.987.546 | Bs 5,73 a 8,84 millones | Bs 833.061 | Bs 557.024 a Bs 1.241.121 | 6 % | 21 % |
| 7 | Norte, a 6,9 km del centro | Bs 5.773.863 | Bs 4,69 a 7,48 millones | Bs 822.040 | Bs 582.867 a Bs 1.196.393 | 4 % | 15 % |
| 8 | Noreste, a 9,5 km del centro | Bs 5.129.851 | Bs 4,21 a 6,68 millones | Bs 812.190 | Bs 609.812 a Bs 1.153.683 | 3 % | 11 % |
| 9 | Noreste, a 7,0 km del centro | Bs 5.984.013 | Bs 4,94 a 7,72 millones | Bs 794.907 | Bs 564.529 a Bs 1.175.758 | 4 % | 13 % |
| 10 | Noreste, a 10,2 km del centro | Bs 5.538.300 | Bs 4,58 a 7,15 millones | Bs 785.796 | Bs 574.469 a Bs 1.140.963 | 3 % | 9 % |

Elegir el sitio 1 deja de ganar, en promedio sobre los escenarios, **Bs 107.369 al mes** frente al mejor sitio de cada escenario (arrepentimiento esperado): es lo que valdría saber la venta de antemano, el techo de lo que conviene gastar en estudios de campo de estos sitios.

**Lo esperado contra lo realizado.** Contra la verdad de la simulación, el sitio 1 deja de ganar Bs 535.769 al mes frente al mejor de los 10 del ranking: 5,0 veces el arrepentimiento esperado que calcula el modelo (Bs 107.369). En las 30 ciudades simuladas lo realizado promedia Bs 97.577 contra Bs 108.055 esperados, y lo supera en 9: en promedio lo esperado es del orden de lo realizado, pero no avisa cuándo toca un mal sorteo. Los dos se miden solo entre los 10 del ranking: frente al mejor hexágono libre, lo que se deja de ganar promedia Bs 171.253.

**El intervalo del sitio 1.** La venta verdadera del sitio 1 (Bs 5.518.159) cae **fuera** de su intervalo de 90 % (Bs 5,88 a 9,17 millones), y su margen verdadero (Bs 671.392), fuera del suyo. En las 30 ciudades simuladas, el intervalo del sitio 1 cubre su venta verdadera en 25 (83 %; el nivel nominal es 90 %).

**Calibración fuera de muestra.** Fracción de los 474 hexágonos libres cuya venta verdadera (la de la simulación) cae dentro de su intervalo, contra un intervalo normal con el desvío de los residuos dejando una tienda fuera (línea base):

| Nivel nominal | Jackknife+ | Ancho mediano | Normal (línea base) | Ancho mediano |
|---:|---:|---:|---:|---:|
| 50 % | 26 % | 12 % de la venta | 30 % | 14 % de la venta |
| 60 % | 32 % | 15 % de la venta | 37 % | 17 % de la venta |
| 70 % | 43 % | 20 % de la venta | 46 % | 21 % de la venta |
| 80 % | 53 % | 25 % de la venta | 55 % | 26 % de la venta |
| 90 % | 76 % | 41 % de la venta | 65 % | 34 % de la venta |
| 95 % | 84 % | 57 % de la venta | 72 % | 40 % de la venta |

Al 90 % nominal, jackknife+ cubre 76 % en esta ciudad y 86 % en promedio de 30 ciudades simuladas (entre 62 % y 100 %); el intervalo normal, 65 % en esta ciudad. **Los intervalos cubren menos de lo que dicen.** La garantía de jackknife+ supone que un local nuevo se parece a las tiendas con que aprende el modelo, y muchos candidatos están en barrios donde la cadena no tiene tiendas (ver «Por qué el modelo estima lo que estima»): ahí el error es sistemático, no ruido.
<!-- cifras-incertidumbre:fin -->

La figura de esta sección es la de apertura del README (`docs/img/incertidumbre.png`).

## Varias aperturas a la vez

<!-- cifras-aperturas:inicio -->
El ranking son alternativas. Si se abren varios locales, se quitan venta entre ellos: abrir los 10 primeros del ranking deja **Bs 2.698.345 al mes**, no los Bs 8.668.395 que suman sus márgenes en la tabla. El **plan conjunto** (greedy: cada apertura se elige con las anteriores ya abiertas, recalculando Huff con la red ampliada) deja **Bs 5.172.432**. De sus 10 aperturas, 10 suman margen.

| Aperturas | Suma de la tabla (lo que se cree) | Los primeros del ranking, juntos | Plan conjunto (greedy) | Plan conjunto, verdad de la simulación |
|---:|---:|---:|---:|---:|
| 1 | Bs 1.034.158 | Bs 1.034.158 | **Bs 1.034.158** | Bs 671.392 |
| 2 | Bs 1.983.789 | Bs 1.983.789 | **Bs 1.983.789** | Bs 1.413.317 |
| 3 | Bs 2.898.861 | Bs 2.125.353 | **Bs 2.805.829** | Bs 2.374.889 |
| 4 | Bs 3.780.721 | Bs 2.310.498 | **Bs 3.310.431** | Bs 2.692.756 |
| 5 | Bs 4.620.401 | Bs 2.590.925 | **Bs 3.724.969** | Bs 3.142.764 |
| 6 | Bs 5.453.462 | Bs 2.572.518 | **Bs 4.089.843** | Bs 3.584.081 |
| 7 | Bs 6.275.502 | Bs 3.257.260 | **Bs 4.398.332** | Bs 3.748.012 |
| 8 | Bs 7.087.692 | Bs 3.076.480 | **Bs 4.680.864** | Bs 3.960.700 |
| 9 | Bs 7.882.599 | Bs 2.915.788 | **Bs 4.956.222** | Bs 4.292.040 |
| 10 | Bs 8.668.395 | Bs 2.698.345 | **Bs 5.172.432** | Bs 4.491.369 |

**El plan, en orden** (margen que suma cada apertura con las anteriores ya abiertas):

| # | Zona | Puesto en el ranking individual | Margen si se abriera solo | Margen que suma en el plan |
|---:|---|---:|---:|---:|
| 1 | Noreste, a 8,6 km del centro | 1 | Bs 1.034.158 | Bs 1.034.158 |
| 2 | Sur, a 9,8 km del centro | 2 | Bs 949.631 | Bs 949.631 |
| 3 | Norte, a 6,9 km del centro | 7 | Bs 822.040 | Bs 822.040 |
| 4 | Sureste, a 9,7 km del centro | — | Bs 504.602 | Bs 504.602 |
| 5 | Sur, a 8,5 km del centro | — | Bs 552.323 | Bs 414.538 |
| 6 | Noreste, a 6,5 km del centro | — | Bs 800.892 | Bs 364.874 |
| 7 | Suroeste, a 9,9 km del centro | — | Bs 308.489 | Bs 308.489 |
| 8 | Norte, a 9,7 km del centro | — | Bs 616.387 | Bs 282.532 |
| 9 | Sur, a 7,4 km del centro | — | Bs 641.371 | Bs 275.358 |
| 10 | Este, a 6,7 km del centro | — | Bs 450.238 | Bs 216.210 |

**Greedy contra el óptimo exacto.** En una instancia chica (los 30 mejores hexágonos por margen individual) se enumeran todos los planes y se compara el mejor con el greedy sobre los mismos candidatos:

| Aperturas | Planes enumerados | Greedy | Óptimo | Brecha |
|---:|---:|---:|---:|---:|
| 1 | 30 | Bs 1.034.158 | Bs 1.034.158 | 0 |
| 2 | 435 | Bs 1.983.789 | Bs 1.983.789 | 0 |
| 3 | 4.060 | Bs 2.805.829 | Bs 2.805.829 | 0 |
| 4 | 27.405 | Bs 3.170.703 | Bs 3.194.274 | 0,7 % |

El greedy no es óptimo siempre: con 4 aperturas queda a Bs 23.571 al mes del mejor plan de la instancia (0,7 %). Sobre todos los hexágonos, el greedy de 4 aperturas deja Bs 3.310.431: más que el óptimo de la instancia, porque el mejor complemento de un plan no tiene por qué estar entre los mejores sitios solos.
<!-- cifras-aperturas:fin -->

![Varias aperturas: plan conjunto contra los primeros del ranking](docs/img/aperturas.png)

![Plan de aperturas sobre el mapa de canibalización](docs/img/mapa_aperturas.png)

## Por qué el modelo estima lo que estima

<!-- cifras-explicacion:inicio -->
**Importancia por permutación dejando una tienda fuera** (cuánto sube el MAPE de 7,3 % al barajar cada atributo entre las tiendas, con los modelos que no vieron cada tienda), contra la importancia por reducción de impureza del boosting (medida sobre las mismas tiendas de entrenamiento):

| Atributo | Sube el MAPE | Impureza | ¿Tiene efecto en la simulación? |
|---|---:|---:|:-:|
| `troncal_km` | +3,2 pp (± 1,4) | 0,39 | sí |
| `ingreso_1500m` | +1,8 pp (± 0,8) | 0,20 | sí |
| `dist_centro_km` | +1,1 pp (± 0,5) | 0,08 | no |
| `competidores_1km` | +0,9 pp (± 0,4) | 0,07 | sí |
| `competidores_3km` | +0,7 pp (± 0,3) | 0,04 | no |
| `primaria_km` | +0,7 pp (± 0,4) | 0,06 | no |
| `poblacion_1500m` | +0,2 pp (± 0,4) | 0,06 | no |
| `log_venta_huff` | −0,0 pp (± 0,1) | 0,06 | no |
| `propias_2km` | −0,2 pp (± 0,1) | 0,02 | no |
| `demanda_3km` | −0,2 pp (± 0,2) | 0,03 | no |

De los tres atributos que más pesan con tiendas que el modelo no vio, `troncal_km` y `ingreso_1500m` son efectos de la simulación; pero `dist_centro_km`, que no tiene ninguno, sube el MAPE 1,1 puntos: con 24 tiendas, una correlación espuria que el modelo usa.

**Dependencia parcial.** De las 24 tiendas, 2 están en barrios con índice de ingreso menor que 2,5, contra 186 de los 474 hexágonos libres. Con el índice en 1,0, el modelo sobreestima la venta en 38 % frente a la regla de la simulación: donde no hay tiendas, extrapola plano lo que vio en las de ingreso más bajo. 3 de los 3 sitios comparados están en esa zona (ver «Contra la verdad de la simulación»).

**Cascada del sitio 1.** A 3 km del sitio 1 se gastan Bs 13,93 millones al mes en la categoría. Con el local abierto, Bs 2,59 millones se compran en la competencia, Bs 2,81 millones se fugan a otros canales y Bs 1,47 millones siguen en las tiendas propias: el local nuevo se queda con Bs 7,06 millones (Huff). El modelo de ventas le suma Bs 0,11 millones (venta nueva: Bs 7,17 millones) y la canibalización le resta Bs 1,20 millones: venta neta, **Bs 5,97 millones**.
<!-- cifras-explicacion:fin -->

![Importancia por permutación](docs/img/explicacion.png)

![Dependencia parcial contra el efecto de la simulación](docs/img/dependencia.png)

![Del gasto al alcance del sitio 1 a su venta neta](docs/img/cascada.png)

## Contra la verdad de la simulación

> Como las ventas son simuladas, se conoce la regla que las genera: se puede calcular cuánto vendería
> **de verdad** un local nuevo en cada hexágono y medir lo que en un proyecto real solo se sabe después
> de abrir. Mide si el método recupera una regla conocida; **no dice nada sobre el mercado de Santa
> Cruz**.

<!-- cifras-verdad:inicio -->
**Error fuera de muestra.** Venta nueva estimada por cada modelo (entrenado con todas las tiendas) contra la verdadera, en los 461 hexágonos libres con alguien al alcance:

| Modelo | MAPE en hexágonos libres | Sesgo | MAPE dejando una tienda fuera |
|---|---:|---:|---:|
| Solo gravedad (Huff calibrado) | 19,8 % | +12,7 % | 11,1 % |
| Huff + Ridge (línea base) | 20,0 % | +13,5 % | 12,6 % |
| Huff + gradient boosting | 14,7 % | +7,9 % | 7,3 % |

El error del modelo elegido en locales que no existen es 2,0 veces el que promete la validación dejando una tienda fuera, y con sesgo hacia arriba: las tiendas no son una muestra de la ciudad (están más cerca del centro y en barrios de más ingreso) y la validación solo mide dentro de ese rango.

**El sitio 1, de verdad.** Estimado: Bs 1.034.158 al mes de margen. Verdadero: Bs 671.392 (venta nueva de Bs 5.518.159 en vez de Bs 7.167.094): queda **27.º** entre los 474 hexágonos libres. El mejor de verdad (Sur, a 8,2 km del centro, el sitio 5 del ranking) deja Bs 1.207.161. La venta verdadera del sitio 1 cae **fuera** del intervalo de 90 % del modelo (Bs 5,88 a 9,17 millones).

Todas las cifras de esta tabla son verdaderas (de la simulación), no estimadas por el modelo; los Bs 816.014 que pierde la regla en «Línea base» son la diferencia estimada:

| Quién elige | Sitio | Margen verdadero | Puesto verdadero | Deja de ganar |
|---|---|---:|---:|---:|
| Modelo elegido por la validación | Noreste, a 8,6 km del centro | Bs 671.392 | 27 | Bs 535.769 |
| Solo gravedad (Huff calibrado) | Noreste, a 8,6 km del centro | Bs 671.392 | 27 | Bs 535.769 |
| Huff + Ridge | Noreste, a 8,6 km del centro | Bs 671.392 | 27 | Bs 535.769 |
| Huff + gradient boosting | Noreste, a 8,6 km del centro | Bs 671.392 | 27 | Bs 535.769 |
| Regla simple | Sureste, a 8,4 km del centro | Bs 91.376 | 187 | Bs 1.115.785 |
| Regla de gasto por tienda | Noreste, a 7,8 km del centro | Bs 1.002.858 | 4 | Bs 204.304 |

**Réplicas.** Una ciudad es un solo sorteo. En 30 ciudades simuladas más (otras semillas: otras tiendas, otras ventas, otro alquiler, otra validación; la misma población del censo), lo que deja de ganar cada método frente al mejor hexágono libre de verdad, en Bs al mes:

| Método | Mediana | Media | Percentil 90 | % del mejor margen | Elige el mejor | Entre los 3 mejores |
|---|---:|---:|---:|---:|---:|---:|
| **Modelo elegido por la validación** | Bs 108.293 | Bs 171.253 | Bs 446.238 | 12 % | 8 de 30 | 17 de 30 |
| Solo gravedad (Huff calibrado) | Bs 297.457 | Bs 320.534 | Bs 567.974 | 22 % | 2 de 30 | 9 de 30 |
| Huff + Ridge | Bs 244.683 | Bs 228.781 | Bs 470.551 | 16 % | 6 de 30 | 12 de 30 |
| Huff + gradient boosting | Bs 127.100 | Bs 146.194 | Bs 300.435 | 10 % | 9 de 30 | 17 de 30 |
| Conservador (extremo bajo del intervalo) | Bs 159.805 | Bs 210.630 | Bs 479.446 | 15 % | 6 de 30 | 13 de 30 |
| Regla simple | Bs 808.721 | Bs 920.341 | Bs 1.276.893 | 60 % | 0 de 30 | 0 de 30 |
| Regla de gasto por tienda | Bs 403.927 | Bs 417.648 | Bs 837.388 | 29 % | 4 de 30 | 8 de 30 |

La validación elige el boosting en 14 ciudades, Ridge en 16 y solo gravedad en 0. La probabilidad estimada de que el sitio 1 sea el mejor del ranking promedia 50 %; de verdad lo es en 50 % de las ciudades. Elegir por el extremo bajo del intervalo (conservador) no mejora: deja de ganar más que el modelo (Bs 159.805 de mediana contra Bs 108.293).

**Elegir el modelo con la validación no le gana a usar siempre el boosting: empata o pierde.** Ciudad por ciudad, el modelo elegido por la validación deja de ganar menos que el boosting fijo en 5 ciudades, lo mismo en 18 y más en 7. Lo que deja de ganar el elegido contra el boosting fijo: mediana, Bs 108.293 contra Bs 127.100; media, Bs 171.253 contra Bs 146.194; percentil 90, Bs 446.238 contra Bs 300.435. El elegido es mejor en 1 de esas 3 medidas y peor en 2. Se informa; el método publicado no se cambió.

**La lista corta.** En 14 de 30 ciudades el mejor hexágono de verdad está entre los 10 del ranking del modelo (en esta, es el sitio 5); en las otras 16 queda fuera. Si la verificación de campo acertara cuál de los 10 es el mejor de verdad, se dejaría de ganar una mediana de Bs 20.532 al mes (media, Bs 73.676) en vez de Bs 108.293 (Bs 171.253) abriendo el sitio 1 sin verificar. Es el techo de lo que puede aportar el campo sobre esa lista, con una verificación perfecta: no una promesa.

**Esta ciudad, entre las 30.** Solo 1 de las 30 deja de ganar más que esta ciudad (Bs 535.769): es un mal sorteo, no el caso típico.

**Si la gravedad real fuera otra.** En todo lo anterior el modelo usa la gravedad que generó las ventas: la misma forma, el mismo alcance (3 km) y el mismo exponente (2). Aquí las ventas salen de otra y el modelo sigue con la suya, en las mismas ciudades (Bs al mes que se dejan de ganar, mediana):

| Gravedad que genera las ventas | Modelo | El modelo elige el mejor | Uno de los 3 mejores | Regla simple | Regla de gasto por tienda | Cobertura del intervalo de 90 % |
|---|---:|---:|---:|---:|---:|---:|
| Alcance de 3 km, exponente 2,0 (la que usa el modelo) | **Bs 108.293** | 8 de 30 | 17 de 30 | Bs 808.721 | Bs 403.927 | 86 % |
| Alcance de 5 km, exponente 2,0 | **Bs 269.595** | 0 de 30 | 8 de 30 | Bs 569.773 | Bs 453.926 | 74 % |
| Alcance de 3 km, exponente 1,5 | **Bs 114.267** | 6 de 30 | 16 de 30 | Bs 876.801 | Bs 433.056 | 81 % |
| Alcance de 3 km, exponente 2,5 | **Bs 161.927** | 8 de 30 | 16 de 30 | Bs 715.630 | Bs 361.587 | 87 % |

En la mediana, el modelo deja de ganar menos que las dos reglas simples con todas estas gravedades. Lo que más le cuesta es que el alcance real fuera de 5 km: deja de ganar Bs 269.595, no elige el mejor sitio en ninguna de las 30 y sus intervalos cubren 74 % en vez de 90 %. En esta ciudad, con esa verdad, el sitio que elige el modelo queda 75.º y el de la regla de gasto por tienda, 17.º.
<!-- cifras-verdad:fin -->

![Calibración fuera de muestra](docs/img/calibracion.png)

![La decisión repetida en otras ciudades simuladas](docs/img/replicas.png)

## Límites

- **El modelo conoce la gravedad que genera la verdad.** Las ventas simuladas salen de un Huff con la
  misma forma, el mismo alcance (3 km), el mismo exponente (2) y la misma fuga que usa el modelo: solo
  le falta aprender los efectos del barrio y el ruido. En un caso real esa regla no se conoce, así que
  el error publicado es el del caso más favorable. Repetida con ventas de otra gravedad, sin
  decírselo al modelo, la decisión empeora: con un alcance real de 5 km no elige el mejor sitio en
  ninguna ciudad y sus intervalos cubren bastante menos que lo que dicen (última tabla de
  [Contra la verdad de la simulación](#contra-la-verdad-de-la-simulación)). Esas pruebas cambian el
  alcance o el exponente, no la forma de la gravedad.
- **En la ciudad publicada, una regla simple elige mejor que el modelo.** Es la de gasto por tienda. En
  la mediana de las ciudades simuladas gana el modelo, pero una sola apertura es una sola ciudad: vale
  la pena calcular también la regla y mirar en campo los dos sitios.
- **La población es real; las ventas, el alquiler y el gasto por persona no.** Las tiendas y sus
  ventas son simuladas y los costos son supuestos: las cifras en Bs muestran el orden de magnitud del
  método, no el mercado de Santa Cruz. El índice de ingreso es relativo (un percentil), no Bs por mes.
- **Los hexágonos sin dato del censo entran con cero habitantes.** Tienen gente, poca, que el INE
  no publica a esa escala: el modelo subestima su demanda y la de quien abra al lado. En este caso
  no cambia la decisión ni con una cota exagerada (ver
  [Cobertura del censo](#cobertura-del-censo-lo-que-el-ine-no-publica)), pero un sitio pegado a uno
  de esos hexágonos hay que mirarlo en campo antes de creerle la cifra.
- **La grilla no cubre toda el área metropolitana.** Es la máscara urbana de 11,5 km alrededor de la
  plaza: la gente de Warnes, Cotoca, La Guardia o El Torno que queda fuera no entra en la demanda.
- **Margen de contribución mensual, no rentabilidad.** No hay inversión inicial (obra, equipamiento,
  garantía del alquiler), ni maduración (un local nuevo vende menos los primeros meses), ni costos
  centrales. Sin eso no hay período de recupero ni valor actual.
- **24 tiendas son pocas para aprender.** La validación dejando una tienda fuera es la honesta con
  tan pocos datos, pero su MAPE tiene mucha varianza: con otra semilla puede cambiar varios puntos, y
  elegir el modelo por esa misma validación la hace algo optimista. El boosting pone arriba los tres
  efectos que puso la simulación (troncal, ingreso del barrio y competidores a 1 km), pero también le da
  peso a atributos que en la simulación no tienen ningún efecto, como la distancia al centro: con 24
  tiendas aparecen correlaciones espurias.
- **La sensibilidad mueve un supuesto a la vez**, no combinaciones. Con el exponente de Huff no se
  reentrena el modelo de ventas ni se recalibra la escala de Huff, así que también cambia el nivel de
  la venta, no solo su reparto.
- **Los quiebres de un solo sitio se miden contra los sitios 2 y 3**, que están en otras zonas (a
  1,2 km o más). Un hexágono vecino del sitio 1 es la misma zona y se decide en la visita de campo.
- **Distancia en línea recta**, no tiempo de viaje por calles, y la misma para quien va a pie o en
  auto. El alcance de 3 km y la fuga de 0,12 están fijos, no calibrados: con ventas reales, el alcance
  es lo primero que hay que medir (de dónde vienen los clientes).
- **El ranking son alternativas; el plan de aperturas, un orden.** El plan greedy elige cada apertura
  con las anteriores abiertas, pero no reoptimiza las de antes, y en la instancia chica no siempre da el
  óptimo exacto. La competencia tampoco reacciona a las aperturas.
- **El modelo no sabe lo que no vio.** Las tiendas están más cerca del centro y en barrios de más ingreso
  que los candidatos. Donde no hay tiendas el boosting extrapola plano, y la validación dejando una tienda
  fuera no lo detecta: el error en los hexágonos libres es el doble y los intervalos cubren menos que lo
  nominal. La garantía de jackknife+ supone que un local nuevo se parece a las tiendas; aquí no.
- **La verdad es la de la simulación.** Medir contra ella dice si el método recupera una regla que se
  conoce (y que el modelo podría aprender), no cómo le iría en una ciudad real. Las réplicas cambian
  tiendas, ventas y alquiler, no la población. La regla solo cambia en las réplicas con otra gravedad.
- **Los intervalos solo cubren la venta nueva.** La canibalización y el alquiler entran fijos: en la
  simulación la canibalización es exacta, en la realidad no.
- **Hexágonos con su gente en el centro.** Toda la demanda de un hexágono sale de su centro; el
  desfase de 0,25 km en la distancia evita que una tienda en el mismo hexágono quede a distancia cero.
- **Sin dinámica:** la competencia no reacciona a la apertura.

## Qué haría falta con datos de un negocio real

| Pieza | Fuente real |
|---|---|
| Población y hogares por zona | **Ya está:** Censo de Población y Vivienda 2024 del INE por hexágono ([censo-h3-bolivia](https://github.com/nicolas-miranda-b/censo-h3-bolivia)). |
| Ingreso o nivel socioeconómico | **En parte:** el NSE del censo ordena los barrios; para pasarlo a Bs, encuestas de hogares del INE, valor del m² o consumo con tarjeta por zona. |
| Gasto en la categoría | Encuesta de presupuestos familiares o la venta del propio cliente por zona de residencia. |
| Ventas por tienda | Venta mensual por punto de venta, al menos dos años, con m², horario y fecha de apertura. |
| De dónde vienen los clientes | Tarjeta de fidelidad, delivery o facturas con NIT: calibra el exponente de distancia y el alcance de Huff con datos. |
| Competencia | Relevamiento en campo o directorios comerciales, con tamaño y formato de cada local. |
| Alquiler | Cotizaciones de corredores para cada sitio finalista y los contratos vigentes de la cadena (Bs por m² al mes, garantía, actualización). |
| Margen bruto y costos del local | El estado de resultados por tienda: margen bruto real de la categoría, planilla y servicios por m². |
| Inversión y maduración | Costo de obra y equipamiento de las últimas aperturas y su curva de venta los primeros 12 a 24 meses: con eso, recupero y valor actual. |
| Distancia | Tiempo de viaje por la red vial (por ejemplo, OSRM sobre OpenStreetMap). El extracto de OSM de `data/` tiene solo avenidas y calles principales (977 km): sin las calles de barrio, una distancia «por la red» subestimaría los rodeos y no se usa. |
| Tiendas donde no hay tiendas | Para no extrapolar: ventas de locales en barrios de ingreso bajo (propios de otra ciudad, de un formato parecido o de un piloto) antes de abrir donde el modelo no tiene datos. |

Con eso el método es el mismo: Huff calibrado como base, el modelo de ventas validado dejando una
tienda fuera dice cuánto error esperar, el margen ordena los sitios y la sensibilidad dice qué dato
verificar en campo antes de firmar. Los modelos se validarían también en el tiempo (entrenar con un año,
medir el siguiente) y con las aperturas más recientes.

## Cómo reproducir

Python 3.12.

```bash
git clone https://github.com/nicolas-miranda-b/geomodelo-retail
cd geomodelo-retail
python3.12 -m venv .venv
.venv/bin/pip install -e ".[dev]"
make reproducir   # build + report + export-web con un solo cálculo, unos cinco minutos
make check        # ruff, formato, mypy estricto y pytest
```

| Comando | Qué escribe |
|---|---|
| `python -m geomodelo build` | En `outputs/`: `hexagonos.geojson`, `mejores_sitios.csv` (ranking por margen), `comparacion.csv`, `linea_base.csv`, `sensibilidad.csv`, `quiebres.csv`, `decision.json` (con la cobertura del censo y su cota), `validacion.csv`, `tiendas.csv`, `resumen.json`, y del análisis `incertidumbre.csv`, `aperturas.csv`, `replicas.csv`, `gravedades.csv` (las réplicas con otra gravedad) y `analisis.json` |
| `python -m geomodelo report` | `docs/img/*.png`, `outputs/reporte.md` y los bloques de cifras de este README |
| `python -m geomodelo export-web` | `outputs/web/geomodelo.json` y `vias.json` para la página, y compara sus claves con las publicadas |
| `python -m geomodelo reproducir` | Los tres anteriores con un solo cálculo (lo que corre `make reproducir`) |

Opciones útiles: `--semilla N` simula otra ciudad; `--replicas N` cambia cuántas ciudades simuladas
más se usan para medir la decisión (30 por defecto; es lo que más tarda);
`--rapido` corre una ciudad chica de 4 km de radio (lo usan las pruebas); `export-web --referencia carpeta/` compara contra los archivos publicados de la
página; `export-web --solo-huff` exporta sin el modelo de ventas ni las claves nuevas, idéntico byte a
byte a la demo publicada (lo prueba `tests/test_determinismo.py`).

Todo es determinista: misma semilla, mismas cifras, y dos corridas seguidas dan archivos idénticos, **en
cualquier máquina**: `outputs/` y los bloques de cifras salen byte a byte iguales en Windows y en Linux, y
con las distintas variantes de procesador. No era así: la venta de Huff sale con los últimos bits
distintos según el procesador (OpenBLAS elige el código en tiempo de ejecución), y el gradient boosting
convertía esa diferencia en hasta 0,8 % de la venta estimada. Ahora los atributos y el objetivo entran a
los modelos a precisión fija (Bs y conteos enteros, seis decimales lo demás; ver
[`docs/metodo.md`](docs/metodo.md#13-reproducibilidad)), y el CI repite el cálculo con otras dos variantes
de procesador y exige el mismo resultado. Las figuras (`docs/img/`) no se comparan: un PNG puede cambiar
de bytes sin cambiar de contenido. El ruido del alquiler sale de un generador aparte, derivado de la
semilla, para no mover ninguna extracción de la demo publicada; lo mismo el ruido de la verdad de la
simulación, los sorteos de la incertidumbre y las permutaciones de la explicación (un flujo cada uno).

## Para el desarrollador de la página

`export-web` **agrega** claves a `geomodelo.json`; las de antes no cambian de nombre, tipo ni
significado (`mejores` sigue siendo el ranking por venta neta). Con `--solo-huff` no se agrega nada.
Montos en Bs al mes, enteros; alquiler en Bs por m² al mes, con un decimal; distancias en km.

```text
hexagonos[]            + alquiler: número (Bs/m²/mes)   + margen: entero (Bs/mes, puede ser negativo)
                       + margen_bajo, margen_alto: entero  # intervalo jackknife+ del margen (Bs/mes)
                       + cob: "hexagono" | "grupo_r7" | "sin_dato" | "sin_manzanos"
                         # estado en el censo. Con "sin_dato", pob y dem valen 0 pero hay gente que el
                         # INE no publica: mostrar «sin dato», no «0 habitantes». Con "sin_manzanos"
                         # el censo no le asigna a nadie. "grupo_r7" es una estimación.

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
  puesto: entero, libres: entero,  # puesto del sitio de la regla entre los libres
  regla_gasto: { regla: texto, radio_km: número, sitio: Sitio,   # la segunda regla: gasto por tienda
                 perdida, puesto: entero }
}

validacion: {
  metodo: texto, tiendas: entero,
  modelos: [{ id: "huff" | "ridge" | "gbm", nombre: texto,
              mape: número (fracción), sesgo: número (fracción) }],
  elegido: texto                # id del modelo que corrige la venta de cada local nuevo
}

cobertura: {                    # solo con la población del censo
  hexagonos: { hexagono, grupo_r7, sin_dato, sin_manzanos: entero },   # cuántos hay en cada estado
  sin_ubicar: entero,           # personas del área que el censo no ubica en ningún hexágono
  hexagonos_sin_dato_area: entero,
  cota: null | {                # ese total, entero, en cada hexágono sin dato de la grilla
    por_hexagono: entero, personas: entero,
    mismos_sitios: booleano,    # los 3 de comparacion no cambian, con el modelo fijo ni rehaciendo todo
    cambio_margen_fijo: número,     # del sitio 1, fracción; con el modelo de ventas fijo
    cambio_margen_rehecho: número   # rehaciendo ventas simuladas y modelo de ventas
  }
}
```

Claves del análisis (todas en Bs al mes salvo que se diga; probabilidades y coberturas como fracción):

```text
incertidumbre: {
  nivel: número, simulaciones: entero, cuantiles_de: [0.05, 0.25, 0.5, 0.75, 0.95],
  sitios: [{ h, lon, lat, venta, venta_baja, venta_alta, margen, margen_bajo, margen_alto,
             p_mejor, p_top3: número, cuantiles: [5 enteros] }],   # los 10 del ranking, en orden
  arrepentimiento_esperado: entero,
  cobertura: [{ nivel, jackknife, normal, ancho_jackknife, ancho_normal: número }]
}
aperturas: {
  pasos: [{ h, lon, lat, marginal, acumulado, acumulado_verdad, individual: entero }],  # plan greedy
  convienen: entero,
  ingenuo: [{ k, suma, plan, greedy: entero }],   # suma = lo que promete la tabla; plan = los k primeros juntos
  exacto: { candidatos: entero, planes: [{ k, enumerados, greedy, optimo: entero }] }
}
explicacion: {
  mape: número,
  importancia: [{ id, nombre: texto, aumento, desvio: número, impureza: número | null, efecto: booleano }],
  dependencia: [{ id, nombre, x: [número], modelo: [número], verdad: [número],   # log, centrado
                  tiendas: [mín, máx], libres: [mín, máx] }],
  cascada: { h, pasos: [{ id, nombre, valor: entero, tipo: "total" | "resta" | "suma" }] }
}
verdad: {
  aviso: texto, mape_loo: número,
  error: [{ id, nombre, mape, sesgo }],          # venta nueva estimada contra la verdadera, hexágonos libres
  sitio_1: { h, margen, margen_verdad, venta, venta_verdad, puesto_verdad,
             + venta_en_intervalo, margen_en_intervalo: booleano,  # la verdad cae en el intervalo del sitio 1
             + arrepentimiento_ranking: entero,   # frente al mejor de verdad entre los del ranking
             + veces_esperado: número | null,     # ese, en veces incertidumbre.arrepentimiento_esperado
             + replicas_peores: entero },         # réplicas en que el modelo deja de ganar más que aquí
  oraculo: { h, lon, lat, margen_verdad,
             + puesto_ranking: entero | null },   # puesto del mejor de verdad en comparacion.ranking
  metodos: [{ id, nombre, h, margen_verdad, puesto_verdad, arrepentimiento }],
  + recomendacion: texto,   # el titular del README: cómo le va al sitio 1 contra la verdad y qué hacer
  + dato_campo: texto       # comparacion.dato_campo, comparado con el error donde no hay tiendas
}
replicas: {
  ciudades, semillas_probadas: entero,
  metodos: [{ id, nombre, media, mediana, p90: entero, relativo: número, mejor, top3: entero,
              valores: [entero],             # arrepentimiento por ciudad, en el orden de las semillas
              + modelo_gana, modelo_empata, modelo_pierde: entero }],
              # ciudades en que el modelo elegido deja de ganar menos, lo mismo o más que este método
  cobertura: { nivel: número, valores: [número] },
  p_sitio_1: { estimada: [número], acierta: [booleano] },
  + lista_corta: { sitios: entero,            # tamaño del ranking
                   mejor_dentro: entero,      # ciudades con el mejor de verdad dentro del ranking
                   puesto_mejor: [entero | null],   # por ciudad: su puesto en el ranking
                   valores: [entero] },       # por ciudad: lo que se deja de ganar con el mejor del ranking
  + sitio_1: { venta_en_intervalo: [booleano],          # por ciudad, el sitio 1 de esa ciudad
               arrepentimiento_esperado: [entero],
               arrepentimiento_ranking: [entero] },     # realizado, frente al mejor de verdad del ranking
  + otras_gravedades: [{ alcance_km, exponente: número, ciudades: entero,   # la verdad sale de otra gravedad
                         cobertura: número,             # media del intervalo jackknife+
                         metodos: [{ id, nombre, mediana, mejor, top3: entero,
                                     aqui, puesto_aqui: entero | null }] }]   # en la ciudad publicada
}
```

Las líneas con `+` dentro de `verdad` y `replicas` se agregaron después (`CLAVES_VEREDICTO` en `web.py`): el
resto de esas dos claves no cambió de valor ni de tipo. `comparacion.dato_campo` sigue comparando la caída
de venta que cambia la decisión con el error dejando una tienda fuera; `verdad.dato_campo` la compara con
el error en hexágonos sin tienda, que es el que corresponde a un local nuevo, y es la que conviene mostrar
junto con `verdad.recomendacion`.

Al terminar, `export-web` compara la estructura con la muestra publicada: falla si falta una clave de
antes y acepta solo las claves nuevas de esta sección (`CLAVES_NUEVAS` en `web.py`).

## Estructura

```
src/geomodelo/
  config.py       parámetros y supuestos con nombre (semilla, Huff, costos, sensibilidad)
  vias.py         carga de la red vial, índice vial, km por clase y máscara urbana
  grilla.py       grilla H3 con atributos y matriz de distancias
  censo.py        población e índice de ingreso del Censo 2024 (censo-h3-bolivia)
  simulacion.py   tiendas y ventas observadas (simulados); la población simulada de la primera demo
  huff.py         Huff vectorizado: reparto y efecto de abrir un local en cada candidato
  ventas.py       atributos del área de influencia, Ridge y gradient boosting, validación
  expansion.py    venta nueva, canibalización, venta neta y ranking con separación
  costos.py       alquiler simulado y margen de contribución
  pipeline.py     el cálculo completo, en orden, con el ranking por margen
  sensibilidad.py escenarios de un supuesto a la vez y quiebres analíticos
  linea_base.py   las dos reglas simples de expansión contra el modelo
  comparacion.py  los tres mejores sitios lado a lado y las frases generadas
  cobertura.py    estado de cada hexágono en el censo y cota de lo que el INE no publica
  verdad.py       la venta verdadera de un local nuevo según la simulación, y el contraste de cada método
  veredicto.py    el sitio 1 contra la verdad: si su intervalo la cubre, dónde está el mejor y lo esperado contra lo realizado
  incertidumbre.py intervalos jackknife+, probabilidad de ganar y calibración fuera de muestra
  aperturas.py    plan de varias aperturas: greedy, óptimo exacto en una instancia chica y plan ingenuo
  explicacion.py  importancia por permutación, dependencia parcial y cascada del sitio 1
  replicas.py     la decisión repetida en otras ciudades simuladas, también con otra gravedad en la verdad
  decision.py     junta sensibilidad, comparación, línea base, cobertura y el análisis
  salidas.py      archivos de outputs/
  reporte.py      figuras, reporte y bloques del README (reporte_analisis.py y figuras_analisis.py, lo nuevo)
  web.py          JSON para la página y comparación de claves
  cli.py          python -m geomodelo
tests/            pytest (escenarios chicos y una corrida completa)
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
