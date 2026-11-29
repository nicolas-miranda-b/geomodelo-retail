# Reporte del geomodelo de expansión

> Red vial real (© colaboradores de OpenStreetMap, ODbL). Población, ingreso, tiendas y ventas simulados con semilla fija: no son datos de ningún cliente. Alquiler simulado; local tipo, margen bruto y costo fijo son supuestos a confirmar con corredores y con el negocio.

Generado por `python -m geomodelo report`. Se regenera igual con `make reproducir`.

## Recomendación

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

## Datos: qué es real, qué es supuesto y qué es escenario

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

## Línea base: una regla simple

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

## Validación del modelo de ventas

Validación dejando una tienda fuera (24 tiendas propias, 24 entrenamientos por modelo). Venta mensual en Bs.

| Modelo | MAPE | Sesgo (error medio) | Error absoluto medio | Tiendas con error > 20 % |
|---|---:|---:|---:|---:|
| Solo gravedad (Huff calibrado) | 13,0 % | +1,1 % | Bs 251.752 al mes | 5 de 24 |
| Huff + Ridge (línea base) | 10,5 % | +0,6 % | Bs 203.038 al mes | 1 de 24 |
| **Huff + gradient boosting** (elegido) | 7,5 % | −0,5 % | Bs 148.489 al mes | 0 de 24 |

El modelo elegido, Huff + gradient boosting, lleva el MAPE de 13,0 % (solo gravedad) a 7,5 %; lo que más pesa en el boosting: `ingreso_1500m` (0,56), `troncal_km` (0,15), `propias_2km` (0,12).

## Sensibilidad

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

## Red vial (dato real)

3.935 vías de OpenStreetMap (100 km troncal, 106 km primaria, 378 km secundaria, 393 km terciaria).

## Atributos del modelo de ventas

Cada tienda (y cada sitio candidato) se describe con: `log_venta_huff`, `poblacion_1500m`, `ingreso_1500m`, `demanda_3km`, `competidores_1km`, `competidores_3km`, `propias_2km`, `troncal_km`, `primaria_km`, `dist_centro_km`.

Corrección que aplica el modelo elegido a un local nuevo: entre 0,72 y 1,17 veces la venta de Huff (mediana 0,86).

Predicción de cada tienda en `outputs/validacion.csv`; sus atributos y los efectos simulados, en `outputs/tiendas.csv`.
Error absoluto medio del modelo elegido: Bs 148.489 al mes por tienda.

## Figuras

![Demanda mensual por hexágono](../docs/img/demanda.png)

![Venta neta de un local nuevo y los 10 mejores sitios por margen](../docs/img/venta_neta.png)

![Validación dejando una tienda fuera](../docs/img/validacion.png)

![De la venta al margen de contribución en los tres mejores sitios](../docs/img/comparacion.png)

![Sensibilidad del margen del sitio 1 y de su ventaja sobre el 2](../docs/img/sensibilidad.png)

