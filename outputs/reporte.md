# Reporte del geomodelo de expansión

> Red vial real (© colaboradores de OpenStreetMap, ODbL). Población e índice de ingreso del Censo 2024 (INE; elaboración propia por hexágono, censo-h3-bolivia). Tiendas y ventas simuladas con semilla fija: no son datos de ningún cliente. Alquiler simulado; local tipo, margen bruto y costo fijo son supuestos a confirmar con corredores y con el negocio.

Generado por `python -m geomodelo report`. Se regenera igual con `make reproducir`.

## Recomendación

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

## Datos: qué es real, qué es supuesto y qué es escenario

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

## Cobertura del censo: lo que el INE no publica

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

## Línea base: una regla simple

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

## Validación del modelo de ventas

Validación dejando una tienda fuera (24 tiendas propias, 24 entrenamientos por modelo). Venta mensual en Bs.

| Modelo | MAPE | Sesgo (error medio) | Error absoluto medio | Tiendas con error > 20 % |
|---|---:|---:|---:|---:|
| Solo gravedad (Huff calibrado) | 11,1 % | +0,9 % | Bs 356.290 al mes | 2 de 24 |
| Huff + Ridge (línea base) | 12,6 % | +2,5 % | Bs 388.117 al mes | 3 de 24 |
| **Huff + gradient boosting** (elegido) | 7,3 % | −0,6 % | Bs 227.206 al mes | 2 de 24 |

El modelo elegido, Huff + gradient boosting, lleva el MAPE de 11,1 % (solo gravedad) a 7,3 %; lo que más pesa en el boosting: `troncal_km` (0,39), `ingreso_1500m` (0,20), `dist_centro_km` (0,08).

## Sensibilidad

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

## Red vial (dato real)

3.935 vías de OpenStreetMap (100 km troncal, 106 km primaria, 378 km secundaria, 393 km terciaria).

## Atributos del modelo de ventas

Cada tienda (y cada sitio candidato) se describe con: `log_venta_huff`, `poblacion_1500m`, `ingreso_1500m`, `demanda_3km`, `competidores_1km`, `competidores_3km`, `propias_2km`, `troncal_km`, `primaria_km`, `dist_centro_km`.

Corrección que aplica el modelo elegido a un local nuevo: entre 0,96 y 1,49 veces la venta de Huff (mediana 1,10).

Predicción de cada tienda en `outputs/validacion.csv`; sus atributos y los efectos simulados, en `outputs/tiendas.csv`.
Error absoluto medio del modelo elegido: Bs 227.206 al mes por tienda.

## Figuras

![Demanda mensual por hexágono](../docs/img/demanda.png)

![Venta neta de un local nuevo y los 10 mejores sitios por margen](../docs/img/venta_neta.png)

![Validación dejando una tienda fuera](../docs/img/validacion.png)

![De la venta al margen de contribución en los tres mejores sitios](../docs/img/comparacion.png)

![Sensibilidad del margen del sitio 1 y de su ventaja sobre el 2](../docs/img/sensibilidad.png)

