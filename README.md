# Geomodelo de expansión: dónde abrir la próxima tienda en Santa Cruz

[![CI](https://github.com/nicolas-miranda-b/geomodelo-retail/actions/workflows/ci.yml/badge.svg)](https://github.com/nicolas-miranda-b/geomodelo-retail/actions/workflows/ci.yml) · **Demo interactiva:** <https://nicolas-miranda-b.github.io/proyectos/geomodelo/>

Un caso de decisión, no solo un mapa: Santa Cruz de la Sierra (Bolivia) en hexágonos sobre la red vial
real, un modelo de gravedad y un modelo de ventas validado que estiman cuánto vendería un local nuevo y
cuánto les quitaría a las tiendas propias, el alquiler y los costos que lo vuelven margen, una regla
simple para comparar y una sensibilidad que dice qué dato cambiaría la recomendación.


> **Datos reales y simulados.** La red vial es real (© colaboradores de OpenStreetMap, ODbL) y la
> **población y el nivel socioeconómico son reales**: el Censo 2024 del INE por hexágono, del
> [censo-h3-bolivia](https://github.com/nicolas-miranda-b/censo-h3-bolivia). Las tiendas, la competencia, las ventas
> y el alquiler son **simulados** con una semilla fija; el gasto por persona, el local tipo, el margen
> bruto y el costo fijo son **supuestos**. No son datos de ningún cliente ni de ninguna empresa.

**Moneda y horizonte.** Todo en bolivianos (Bs) **al mes**, con el local ya maduro; el alquiler, en Bs
por m² al mes; las distancias, en km en línea recta.

**In English.** A retail site-selection case for Santa Cruz de la Sierra, Bolivia. The city is an H3
hexagon grid built on the real OpenStreetMap road network, with real population and a relative income
index from Bolivia's 2024 census (censo-h3-bolivia); stores, sales and rent are simulated with a fixed seed,
and spending per person and store costs are stated assumptions. A vectorized Huff gravity model
allocates demand to stores; a Ridge baseline and a gradient-boosting model, validated leaving one store
out, correct Huff with catchment features. Every hexagon is scored as a new store: new sales minus
cannibalization of the existing network, times gross margin, minus rent and fixed costs, gives a monthly
contribution margin that ranks the sites. The recommendation is checked against a simple rule of thumb
and stress-tested on rent, spending and the Huff distance exponent, with analytic tipping points.
`make reproducir` regenerates every number, sentence and figure below.

<!-- cifras-ingles:inicio -->
**Recommendation** (seed 20261128; 2024 census population and income index, simulated stores, sales and rent; amounts in bolivianos per month): open at site 1, 8.6 km north-east of the city centre, with a contribution margin of **Bs 1,034,158 per month** (net sales Bs 5,966,224 × 22 % gross margin, minus Bs 58,411 rent and Bs 220,000 staff and utilities). It stays the winner in all 15 one-at-a-time scenarios (rent ±30 %, spending ±20 %, Huff distance exponent ±25 %). The nearest tipping point: if site 1's actual new sales come in 5.4 % below the estimate, site 2 wins; the sales model's leave-one-store-out error is 7.3 % (MAPE), so the field check that matters is the site's sales potential, not the rent. A simple rule of thumb (2.0 km catchment with the most people, no own store closer than 2.1 km) picks a site ranked 161 of 474 and leaves Bs 816,014 per month on the table.
<!-- cifras-ingles:fin -->

## La pregunta

Una cadena con 24 locales quiere abrir uno más. La pregunta del directorio no es «¿dónde vende más un
local?» sino **«¿dónde deja más margen a la red, y qué tendría que pasar para que la respuesta cambie?»**.
Un local nuevo pegado a uno propio vende bien, pero buena parte de esa venta se la quita al vecino; un
local en una avenida cara puede vender más y dejar menos. Antes de firmar un alquiler hay que saber con
qué error se está estimando la venta y cuál es el dato que conviene ir a verificar.

## Recomendación

<!-- cifras:inicio -->
Semilla 20261128. Montos en **Bs al mes** (horizonte mensual, con el local ya maduro); alquiler en Bs por m² al mes. **Población e índice de ingreso del Censo 2024 (INE); tiendas, ventas y alquiler simulados; gasto por persona, local tipo, margen bruto y costo fijo, supuestos.**

**Abrir en el sitio 1: noreste, a 8,6 km del centro** (hexágono H3 `888b221b31fffff`). Deja un margen de contribución de **Bs 1.034.158 al mes**: venta neta de Bs 5.966.224 × 22 % de margen bruto, menos Bs 58.411 de alquiler (Bs 58 por m² × 1.000 m²) y Bs 220.000 de personal y servicios. Siguiendo la regla simple (ver «Línea base») se dejarían de ganar Bs 816.014 al mes.

**Por qué gana.** El sitio 1 deja Bs 84.527 más de margen al mes que el sitio 2, sobre todo porque vende Bs 1.376.656 más (Bs 302.864 de margen); en contra, le quita Bs 934.361 más a las tiendas propias (Bs 205.559 de margen) y paga Bs 12.778 más de alquiler. Al sitio 3 (noreste, a 7,9 km del centro) le saca Bs 119.086.

**Qué dato de campo cambiaría la decisión.** Si la venta nueva real del sitio 1 resulta un 5,4 % menor que la estimada (menos de Bs 6.782.882 al mes en vez de Bs 7.167.094), conviene el sitio 2 (sur, a 9,8 km del centro). Es del orden del error medio del modelo con una tienda que no vio (MAPE 7,3 %): el dato que hay que ir a buscar es el potencial de venta del sitio (un conteo de tráfico frente al local, una encuesta de gasto en el barrio), más que el alquiler, que tendría que pasar de Bs 58 a Bs 143 por m² para cambiar la decisión.

**Los 3 mejores sitios por margen, lado a lado:**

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

**Los 10 mejores sitios por margen** (separados al menos 1,2 km, sin celdas que ya tienen tienda; la columna «puesto por venta neta» es el ranking sin costos):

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

Las fórmulas, con el lugar del código donde está cada una, en [`docs/metodo.md`](docs/metodo.md).

![Venta neta de un local nuevo y los 10 mejores sitios por margen](docs/img/venta_neta.png)

El mapa de venta neta no se parece al de demanda: el centro tiene más gasto, pero ya está cubierto por
tiendas propias (canibalización alta) y por la competencia. Con la población del censo, los mejores
sitios quedan en la periferia del noreste y del sur, en barrios densos de ingreso bajo a medio que la red
simulada no cubre. Con la ciudad simulada de la primera versión, que ponía la gente más cerca del centro,
quedaban en el norte: la población real cambia la recomendación.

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
| Zona | Sureste, a 8,4 km del centro | Noreste, a 8,6 km del centro |
| Habitantes a 2,0 km | 102.482 | 77.853 |
| Venta nueva | Bs 4.294.062 | Bs 7.167.094 |
| Canibalización (a las tiendas propias) | −Bs 2.019.263 | −Bs 1.200.870 |
| Venta neta | Bs 2.274.799 | Bs 5.966.224 |
| Alquiler por m² | Bs 62 | Bs 58 |
| Alquiler del local | Bs 62.312 | Bs 58.411 |
| **Margen de contribución** | **Bs 218.144** | **Bs 1.034.158** |
| Competidores a 1 km | 1 | 0 |
| Tienda propia más cercana | 2,3 km | 3,6 km |
| Vía troncal a 1 km o menos | 0,0 km | 0,0 km |

Siguiendo la regla se dejan de ganar **Bs 816.014 al mes** de margen de contribución (79 % del margen del sitio 1). El sitio de la regla queda en el **puesto 161 de 474** hexágonos libres ordenados por margen. El sitio del modelo deja Bs 816.014 más de margen al mes que el sitio de la regla, sobre todo porque vende Bs 2.873.032 más (Bs 632.067 de margen; no tiene competidores a 1 km y el sitio de la regla, 1 competidor); además, le quita Bs 818.393 menos a las tiendas propias (Bs 180.046 de margen; su tienda propia más cercana está a 3,6 km y la del sitio de la regla, a 2,3 km) y paga Bs 3.901 menos de alquiler.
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
de venta que cambiaría la recomendación (ver «Sensibilidad»).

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
Moviendo un supuesto a la vez, el ganador **no cambia en ninguno de los 15 escenarios**. El margen del sitio 1 va de Bs 771.644 a Bs 1.296.672 al mes; lo que más lo mueve es el gasto en la categoría (×0,80: Bs 771.644; ×1,20: Bs 1.296.672). Su ventaja sobre el sitio 2 no baja de Bs 54.064 al mes.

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

**El quiebre más cercano.** Si la venta nueva real del sitio 1 resulta un 5,4 % menor que la estimada (menos de Bs 6.782.882 al mes en vez de Bs 7.167.094), conviene el sitio 2 (sur, a 9,8 km del centro). Es del orden del error medio del modelo con una tienda que no vio (MAPE 7,3 %): el dato que hay que ir a buscar es el potencial de venta del sitio (un conteo de tráfico frente al local, una encuesta de gasto en el barrio), más que el alquiler, que tendría que pasar de Bs 58 a Bs 143 por m² para cambiar la decisión.
<!-- cifras-sensibilidad:fin -->

![Tornado: margen del sitio 1 y su ventaja sobre el sitio 2 con cada supuesto movido](docs/img/sensibilidad.png)

## Límites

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
  auto. El alcance de 3 km y la fuga de 0,12 están fijos, no calibrados.
- **Cada sitio se evalúa solo.** El ranking son alternativas, no un plan: abrir dos se quitarían
  venta entre ellos. Para varias aperturas se elige el mejor, se lo agrega a la red y se recalcula.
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
| Distancia | Tiempo de viaje por la red vial (por ejemplo, OSRM sobre OpenStreetMap). |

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
make reproducir   # build + report + export-web, unos 20 segundos
make check        # ruff, formato, mypy estricto y pytest
```

| Comando | Qué escribe |
|---|---|
| `python -m geomodelo build` | En `outputs/`: `hexagonos.geojson`, `mejores_sitios.csv` (ranking por margen), `comparacion.csv`, `linea_base.csv`, `sensibilidad.csv`, `quiebres.csv`, `decision.json` (con la cobertura del censo y su cota), `validacion.csv`, `tiendas.csv` y `resumen.json` |
| `python -m geomodelo report` | `docs/img/*.png`, `outputs/reporte.md` y los bloques de cifras de este README |
| `python -m geomodelo export-web` | `outputs/web/geomodelo.json` y `vias.json` para la página, y compara sus claves con las publicadas |

Opciones útiles: `--semilla N` simula otra ciudad; `--rapido` corre una ciudad chica de 4 km de radio
(lo usan las pruebas); `export-web --referencia carpeta/` compara contra los archivos publicados de la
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
semilla, para no mover ninguna extracción de la demo publicada.

## Para el desarrollador de la página

`export-web` **agrega** claves a `geomodelo.json`; las de antes no cambian de nombre, tipo ni
significado (`mejores` sigue siendo el ranking por venta neta). Con `--solo-huff` no se agrega nada.
Montos en Bs al mes, enteros; alquiler en Bs por m² al mes, con un decimal; distancias en km.

```text
hexagonos[]            + alquiler: número (Bs/m²/mes)   + margen: entero (Bs/mes, puede ser negativo)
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
  puesto: entero, libres: entero   # puesto del sitio de la regla entre los libres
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

Al terminar, `export-web` compara la estructura con la muestra publicada: falla si falta una clave de
antes y acepta solo estas ocho claves nuevas (las cinco de nivel superior y `alquiler`, `margen` y
`cob` en cada hexágono).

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
  linea_base.py   la regla simple de expansión contra el modelo
  comparacion.py  los tres mejores sitios lado a lado y las frases generadas
  cobertura.py    estado de cada hexágono en el censo y cota de lo que el INE no publica
  decision.py     junta sensibilidad, comparación, línea base y cobertura del censo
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
