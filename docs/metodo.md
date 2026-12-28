# Método

Cómo calcula el geomodelo cada número, con las fórmulas y dónde está cada una en el código. Los
valores son los de `Parametros`, `SupuestosCosto` y `SupuestosSensibilidad`
(`src/geomodelo/config.py`) y las constantes de `src/geomodelo/simulacion.py`.

**Real:** la red vial (OpenStreetMap) y la población e índice de ingreso del Censo 2024 (paso 2; la
ciudad simulada de la primera versión sigue disponible). **Simulado, con semilla:** las tiendas, las
ventas y el alquiler. **Supuesto:** el local tipo, el margen bruto y el costo fijo. Los
pasos 2 a 5 y 8 son el lugar donde, en un proyecto con un cliente, entran sus datos (ver el README).

**Unidades:** montos en Bs al mes (horizonte mensual, local ya maduro); alquiler en Bs por m² al mes;
distancias en km.

Notación: $c$ es un hexágono (celda), $j$ una tienda cualquiera, $i$ una tienda propia, $k$ un
candidato a local nuevo y $d$ la distancia de gran círculo, en km, entre centros de hexágono.

## 1. La ciudad en hexágonos (`vias.py`, `grilla.py`)

- Grilla H3 de **resolución 8**: hexágonos de 0,717 km², unas siete cuadras de lado a lado.
- **Índice vial** de cada celda: vértices de vía que caen en ella, ponderados por clase
  ($w$ = 3 troncal, 2,5 primaria, 1,5 secundaria, 1 terciaria):

```math
V_c = \sum_{\text{vértices en } c} w_{\text{clase}}
```

- **Máscara urbana:** las celdas con $V_c > 0$ más sus vecinas inmediatas (anillo 1 de H3), y de esas
  solo las que quedan a no más de **11,5 km** del centro (plaza 24 de Septiembre, −17,7833, −63,1821).
  Salen 544 hexágonos.
- **Atributos por hexágono:** centro, distancia al centro $d_c$, índice vial y **km de vía por
  clase** (cada tramo se asigna a la celda de su punto medio). Los km por clase son mejor atributo
  que el índice vial, que depende de cuán detallado está el trazado en OSM; el índice se conserva
  porque es el que usa la simulación de la demo.

## 2. Población, ingreso y demanda (Censo 2024; `censo.py`)

Por defecto la población y el índice de ingreso son reales: `data/censo_h3r8.csv`, la tabla por
hexágono H3 de resolución 8 del [censo-h3-bolivia](https://github.com/nicolas-miranda-b/censo-h3-bolivia) (fichas
resumen del geoportal del Censo 2024 del INE, agregadas sin romper el secreto estadístico).

* $P_c$ = personas del hexágono según el censo; 0 si no tiene manzanos o si el INE no lo publica
  (ver «Cobertura» más abajo: no son el mismo cero).
* $I_c = 1 + 4\,F(\text{NSE}_c)$, donde $F$ es la posición del hexágono en la distribución del índice
  de nivel socioeconómico del censo, ponderada por población dentro de la grilla (punto medio). Va de 1
  a 5 como el índice simulado, pero ordenado por el censo: cinco indicadores (educación superior, caja
  o seguro privado, internet, gas por cañería, alcantarillado). Donde no hay NSE, $I_c = 3$.
* Gasto y demanda con las mismas fórmulas de abajo: $g_c = 38 + 34\,I_c$ (supuesto) y $D_c = P_c\,g_c$.

Para que las tiendas caigan en las mismas celdas que en la ciudad simulada, `poblacion_censo` consume
del generador las mismas dos extracciones por celda que la simulación y las descarta.

### Cobertura: lo que el INE no publica (`cobertura.py`)

Cada hexágono de la grilla queda en uno de cuatro estados, que van en las salidas (`cobertura_censo` en
`hexagonos.geojson`, `cob` en el JSON de la página):

| Estado | Qué significa | $P_c$ en el modelo |
|---|---|---|
| `hexagono` | El INE publica la ficha del hexágono | la del censo |
| `grupo_r7` | No publica su ficha, pero sí la del grupo de hexágonos no publicados de su hexágono padre | su parte del grupo, repartida por área de manzanos (estimación) |
| `sin_dato` | No lo publica ni agrupado. **Tiene gente y no se sabe cuánta** | 0 |
| `sin_manzanos` | No está en la tabla: ningún manzano tiene su centro ahí | 0, y es el dato |

El cero de un hexágono `sin_dato` subestima su demanda. Lo que hay ahí **no se reconstruye**: restar lo
publicado de un total para despejar una celda es justo lo que el secreto estadístico impide. El único
número que se usa es agregado y público: $S$, la gente de los seis municipios que la tabla no ubica en
ningún hexágono (el total del geoportal, 2.062.326, menos la suma de la tabla). Toda vive en hexágonos
`sin_dato`, así que ninguno puede tener más que $S$.

**Cota.** Se le pone $S$ entero a *cada* hexágono `sin_dato` de la grilla, con $I_c = 3$. Es más gente de
la que existe, a propósito: si ni así cambia la decisión, no puede cambiarla el dato reservado. Se mide de
dos maneras:

1. **con el modelo de ventas fijo**, como la sensibilidad del paso 11: se rehacen el reparto de Huff y la
   apertura en cada candidato con esa demanda; la corrección del modelo de ventas y el factor observado de las tiendas
   propias quedan los del caso base. Aísla el efecto de la demanda: un sitio sin ningún hexágono
   `sin_dato` dentro del alcance de Huff no se mueve;
2. **rehaciendo todo**: misma grilla, misma semilla y mismas tiendas, pero las ventas simuladas y el modelo
   de ventas se vuelven a calcular con esa población. Suma lo que se mueve el modelo al reentrenarlo con
   pocas tiendas.

Se informan los sitios comparados, el margen del sitio 1 y el puesto del mejor hexágono `sin_dato` en cada
medida, cuántos hexágonos libres son `sin_dato` o tienen uno a 1 km o menos, y la distancia del sitio del
ranking más cercano a uno. Si la cota cambiara los sitios comparados, el bloque del README lo dice en
negrita: la recomendación no se toca sola.

### La ciudad simulada de la primera versión (`--poblacion simulada`; `simulacion.py`)

Población: densidad que cae con la distancia al centro y sube con la presencia de vías, con ruido
lognormal; $A$ = 0,717 km² (el área de una celda; dentro de la ciudad varía menos de 0,5 %):

```math
P_c = \operatorname{round}\!\left(9500\, e^{-d_c/6}\left(0{,}55 + \frac{\min(V_c, 60)}{60}\right)\varepsilon_c\, A\right),
\qquad \varepsilon_c \sim \operatorname{LogNormal}(0;\, 0{,}30)
```

Índice de ingreso de 1 a 5, más alto hacia el noroeste ($\theta_c$ = rumbo desde el centro, en
grados, 0 al norte y positivo al este) y cerca del centro:

```math
I_c = \operatorname{clip}\!\left(\left[1{,}6 + 2{,}2\, e^{-((\theta_c + 20)/55)^2} e^{-d_c/9} + e^{-d_c/3{,}5}\right]\eta_c,\; 1,\; 5\right),
\qquad \eta_c \sim \operatorname{LogNormal}(0;\, 0{,}12)
```

Gasto en la categoría por persona y demanda mensual de la celda (Bs):

```math
g_c = 38 + 34\, I_c \qquad\qquad D_c = P_c\, g_c
```

## 3. Tiendas (simuladas; `simulacion.py`)

Puntaje de una celda para recibir una tienda: sobre vías y con sesgo al centro ($b$ = 5 km las
propias, 6,5 km la competencia). Una celda sin vías tiene puntaje 0.

```math
s_c = V_c^{0{,}7}\, e^{-d_c / b}
```

Se sortea un orden de celdas sin reemplazo con probabilidad proporcional a $s_c$ y se acepta cada
una si queda a **1,1 km** o más de las ya elegidas (0,6 km para la competencia), hasta tener **24
propias** y **52 de la competencia**. La competencia no evita las celdas propias (en la ciudad hay
competidores en la misma cuadra): seis competidores comparten hexágono con una tienda propia.
Atracción: 1 para las propias; $\mathcal{U}(0{,}75;\ 1{,}05)$ para cada competidor.

## 4. Modelo de Huff (`huff.py`)

Utilidad de la tienda $j$ para quien vive en $c$: atracción sobre distancia a la $\beta$, con
$\beta$ = **2** (el exponente de distancia; la sensibilidad lo mueve de 1,5 a 2,5), un desfase de
0,25 km (una tienda en el mismo hexágono no está a distancia cero de toda su gente) y un alcance de
**3 km**:

```math
u_{cj} = \begin{cases} \dfrac{A_j}{(d_{cj} + 0{,}25)^{\beta}} & d_{cj} \le 3 \\[4pt] 0 & d_{cj} > 3 \end{cases}
\qquad\qquad T_c = \sum_j u_{cj} + \phi, \quad \phi = 0{,}12
```

Cuota de la tienda, cuota que se fuga (otros canales, otras zonas) y venta de cada tienda:

```math
p_{cj} = \frac{u_{cj}}{T_c} \qquad \frac{\phi}{T_c} \qquad\qquad \sum_j p_{cj} + \frac{\phi}{T_c} = 1
\qquad\qquad S_j = \sum_c D_c\, p_{cj}
```

Todo se calcula con matrices de numpy: $U$ (celdas × tiendas), $T = U\mathbf{1} + \phi$ y
$S = D^\top (U / T)$. `tests/test_huff.py` comprueba que las cuotas más la fuga suman 1 y que el
cálculo vectorizado da lo mismo que el bucle celda por celda de la demo original.

## 5. Ventas "observadas" de las tiendas propias (simuladas; `simulacion.py`)

En un proyecto real son las ventas de cada punto de venta. Aquí se simulan como la venta de Huff
por efectos que la gravedad no ve, más ruido:

```math
Y_i = S_i \exp\!\Big(0{,}15\cdot\mathbf{1}[\text{troncal}_i \ge 0{,}4\ \text{km}]
\;+\; 0{,}20\tanh\!\big(\tfrac{\bar I_i - 2{,}5}{0{,}35}\big)
\;-\; \min\!\big(0{,}08\max(k_i - 1, 0),\ 0{,}24\big) \;+\; \epsilon_i\Big),
\qquad \epsilon_i \sim \mathcal{N}(0;\ 0{,}07)
```

- visibilidad: un escalón si el local está sobre una troncal (km de troncal en su hexágono);
- ingreso del barrio ($\bar I_i$, índice medio a 1,5 km ponderado por población): curva en S;
- saturación: guerra de precios cuando hay más de un competidor a 1 km o menos ($k_i$);
- ruido: lo que ningún atributo explica (≈ 7 %). Es el piso de error de cualquier modelo.

Los efectos y el ruido de cada tienda quedan en `outputs/tiendas.csv`.

## 6. Modelo de ventas con aprendizaje automático (`ventas.py`)

Cada modelo predice el **factor de corrección sobre Huff**, en logaritmo:

```math
r_i = \ln\frac{Y_i}{S_i} \qquad\qquad \hat Y_i = S_i\, e^{\operatorname{clip}(\hat r_i,\ \min r,\ \max r)}
```

La predicción se recorta al rango de $r$ visto en entrenamiento: con pocas tiendas, un modelo no
debería extrapolar.

Atributos del área de influencia de cada local (existente o candidato): `log_venta_huff`,
`poblacion_1500m`, `ingreso_1500m`, `demanda_3km`, `competidores_1km`, `competidores_3km`,
`propias_2km`, `troncal_km`, `primaria_km` y `dist_centro_km`.

| Modelo | Qué es |
|---|---|
| Solo gravedad (Huff calibrado) | $\hat r$ = media de $r$ en entrenamiento: Huff con la escala corregida. Es la referencia que hay que superar. |
| Huff + Ridge (línea base) | Atributos estandarizados y regresión lineal con penalización L2; el α se elige entre 26 valores de 10⁻² a 10³ con validación cruzada dejando uno fuera **dentro** de cada entrenamiento. |
| Huff + gradient boosting | `GradientBoostingRegressor` de scikit-learn: 300 árboles, tasa 0,03, profundidad 2, al menos 3 tiendas por hoja, submuestreo 0,8. Hiperparámetros fijados antes de ver la validación. |

### Validación dejando una tienda fuera

Con $n$ = 24 tiendas, para cada tienda $i$ se entrena cada modelo con las otras 23 y se predice $i$.
Así cada predicción es de una tienda que el modelo no vio, como pasa con un local nuevo:

```math
\text{MAPE} = \frac1n\sum_i \frac{|\hat Y_i - Y_i|}{Y_i}
\qquad
\text{sesgo} = \frac1n\sum_i \frac{\hat Y_i - Y_i}{Y_i}
\qquad
\text{MAE} = \frac1n\sum_i |\hat Y_i - Y_i|
```

El sesgo es el error medio con signo: positivo si el modelo sobreestima. Se elige el modelo de menor
MAPE (si empatan, el más simple) y se vuelve a entrenar con las 24 tiendas para evaluar candidatos.
`tests/test_ventas.py` comprueba que la predicción de una tienda no cambia si cambia su propia venta.

## 7. Cada hexágono como local nuevo (`huff.py`, `expansion.py`)

Utilidad de un local nuevo en $k$ (atracción 1) y su venta según Huff, compitiendo con toda la red:

```math
v_{ck} = \frac{\mathbf{1}[d_{ck} \le 3]}{(d_{ck} + 0{,}25)^{\beta}}
\qquad\qquad
V_k = \sum_c D_c \frac{v_{ck}}{T_c + v_{ck}}
```

Venta nueva con la corrección del modelo elegido (atributos del candidato, con $\ln V_k$ como
`log_venta_huff`):

```math
V'_k = V_k\, e^{\hat r_k}
```

**Canibalización.** La cuota de la tienda propia $i$ en la celda $c$ pasa de $u_{ci}/T_c$ a
$u_{ci}/(T_c + v_{ck})$. Lo que pierde, escalado por su factor observado $f_i = Y_i / S_i$ (su venta
real frente a la de Huff):

```math
L_{ki} = f_i \sum_c D_c\, u_{ci}\left(\frac{1}{T_c} - \frac{1}{T_c + v_{ck}}\right) \;\ge\; 0
\qquad\qquad
C_k = \sum_i L_{ki}
\qquad\qquad
N_k = V'_k - C_k
```

$L_{ki}$ nunca es negativa: $v_{ck} \ge 0$ implica $1/T_c \ge 1/(T_c + v_{ck})$, y $D_c$, $u_{ci}$ y
$f_i$ son no negativos. Con matrices: $W = D \odot (1/T - 1/(T + V))$ (celdas × candidatos) y
$L = (W^\top U_{\text{propias}}) \odot f$.

Además, por candidato: competidores a 1 km o menos y las tres tiendas propias que más pierden (si
pierden más de Bs 500 al mes).

## 8. Costo de ocupación y margen de contribución (`costos.py`)

**Alquiler** de un local en el hexágono $k$, en Bs por m² al mes (simulado). Sube con el ingreso del
barrio $\bar I_k$ (el índice medio a 1,5 km, ponderado por población: el mismo de las ventas
simuladas), con la cercanía al centro y si el hexágono está sobre una troncal (la misma regla de
0,4 km que la visibilidad):

```math
R_k = R_0\, e^{\gamma_I(\bar I_k - 1)}\left(1 + \gamma_C\, e^{-d_k/s_C}\right)
\left(1 + \gamma_T\, \mathbf{1}[\text{troncal}_k \ge 0{,}4\ \text{km}]\right)\nu_k,
\qquad \nu_k \sim \operatorname{LogNormal}(0;\ 0{,}12)
```

con $R_0$ = Bs 38, $\gamma_I$ = 0,30, $\gamma_C$ = 0,8, $s_C$ = 3 km y $\gamma_T$ = 0,20. Sale de unos
Bs 33 a 137 por m² al mes, con mediana Bs 56. El ruido $\nu$ sale de un generador aparte (paso 13).

**Margen de contribución** mensual de abrir en $k$, con un local tipo de $a$ = 1.000 m², un margen
bruto $m$ = 22 % y $F$ = Bs 220.000 al mes de personal y servicios (supuestos a confirmar):

```math
M_k = m\, N_k - a\, R_k - F = m\, V'_k - m\, C_k - a\, R_k - F
```

La segunda forma muestra que el margen bruto que dejan de ganar las tiendas propias ($m\,C_k$) queda
restado. $M_k$ es lineal en el alquiler y en la venta: lo usan los quiebres del paso 11.

## 9. Ranking (`expansion.py`, `pipeline.py`)

Se ordenan los candidatos por $M_k$ redondeado a Bs (empate: identificador H3) y se recorren de mayor
a menor, saltando las celdas que ya tienen una tienda (propia o de la competencia) y las que quedan a
menos de **1,2 km** de un sitio ya elegido, hasta tener **10**. Es la misma función con la que se
arma el ranking por venta neta $N_k$, que se conserva como columna y es el de la demo publicada.

Cada sitio se evalúa como **única** apertura. Abrir dos sitios de la lista a la vez no suma sus
márgenes: se quitarían venta entre ellos (ver los límites en el README).

## 10. Línea base: dos reglas simples (`linea_base.py`)

La regla elige el hexágono libre ($\mathcal{L}$: sin tienda propia ni de la competencia) con más
población a 2 km, sin ninguna tienda propia a menos de $X$ km:

```math
X = \operatorname{redondeo}_{0,1}\Big(\operatorname{mediana}_i\ \min_{i' \ne i} d_{ii'}\Big)
\qquad\qquad
k^{\text{regla}} = \arg\max_{k \in \mathcal{L},\ \min_i d_{ki} \ge X}\ \sum_{c:\ d_{kc} \le 2} P_c
```

$X$ es el espaciado que la cadena ya usa: la mediana, entre las tiendas propias, de la distancia a la
propia más cercana (2,1 km con la semilla del README). Empate: identificador H3. Se informa lo que se
pierde por mes siguiendo la regla, $M_{k^*} - M_{k^{\text{regla}}}$, con $k^*$ el primero del ranking,
y el puesto de $k^{\text{regla}}$ entre todos los hexágonos libres ordenados por $M$.

La segunda regla mira también a la competencia: el hexágono libre con más gasto por tienda,

```math
k^{\text{gasto}} = \arg\max_{k \in \mathcal{L}}\ \frac{\sum_{c:\ d_{kc} \le 3} D_c}{1 + \#\{j:\ d_{kj} \le 3\}}
```

con $j$ todas las tiendas, propias y de la competencia, y el 1 por la nueva. El radio es el alcance del
Huff del modelo. El gasto se redondea a Bs antes de dividir; empate, identificador H3.

## 11. Sensibilidad y quiebres (`sensibilidad.py`)

Se mueve un supuesto a la vez, con 5 valores (extremos y caso base incluidos), y se rehace el ranking:

| Supuesto | Valores | Qué se recalcula |
|---|---|---|
| Alquiler de todos los locales | $t R_k$, $t$ de 0,7 a 1,3 | Solo el costo: $M_k(t) = m N_k - t\, a R_k - F$ |
| Gasto en la categoría | $t D_c$, $t$ de 0,8 a 1,2 | Huff entero con la demanda escalada |
| Exponente de distancia | $t\beta$, de 1,5 a 2,5 | El reparto de la red y la apertura en cada candidato |

**Gasto.** $T_c$ no depende de la demanda, así que $V_k$ y $L_{ki}$ son lineales en $D$; la
corrección del modelo de ventas no cambia (si todo el gasto escala igual, escalan igual $Y_i$ y $S_i$,
y $r_i = \ln(Y_i/S_i)$ no se mueve; los atributos se mueven igual en entrenamiento y en candidatos).
Entonces $N_k(t) = t N_k$ y $M_k(t) = t\, m N_k - a R_k - F$. Las pruebas comparan las dos cosas con
el recálculo de Huff.

**Exponente.** Se recalculan $u$, $T$, $v$, $V_k$ y $L_{ki}$ con el nuevo $\beta$; la corrección
$e^{\hat r_k}$ de cada candidato y el factor $f_i$ de cada tienda propia **quedan los del caso base**:
no se reentrena ni se recalibra la escala de Huff, así que cambian el reparto y también el nivel.

**Quiebres.** En el alquiler y en el gasto el margen de cada sitio es una recta en el multiplicador,
$M_k(t) = p_k + q_k t$. Un rival $j$ alcanza al sitio 1 en

```math
t^* = \frac{p_j - p_1}{q_1 - q_j}, \qquad t^* > 0
```

y gana del otro lado de $t^*$ (si $t^* > 1$, por encima; si $t^* < 1$, por debajo). Se calcula contra
los sitios 2 y 3 y contra cualquier hexágono libre (el $t^*$ más cercano a 1). Dos datos de un solo
sitio también son rectas:

```math
R_1^* = R_1 + \frac{M_1 - M_j}{a}
\qquad\qquad
V_1'^{\,*} = V'_1 - \frac{M_1 - M_j}{m}
```

el alquiler del sitio 1 por encima del cual conviene $j$, y su venta nueva por debajo de la cual
conviene $j$ (con todo lo demás fijo). Un quiebre con $t^*$ fuera de **0,5 a 2** se informa como «sin
quiebre en un rango razonable». El **dato de campo** que cambiaría la decisión es el quiebre en rango,
contra el sitio 2 o 3, con el menor cambio relativo $|t^* - 1|$.

## 12. Comparación de los tres mejores sitios (`comparacion.py`)

Para cada uno de los tres primeros por margen: $V'_k$, $C_k$, $N_k$, $R_k$, $a R_k$ y $M_k$;
competidores a 1 km; distancia a la tienda propia más cercana, $\min_i d_{ki}$; y km de troncal en los
hexágonos a 1 km o menos (accesibilidad).

«Por qué gana el primero» descompone la diferencia con el sitio 2 en sus tres partes y las ordena de
mayor a menor:

```math
M_1 - M_2 = m\,(V'_1 - V'_2) - m\,(C_1 - C_2) - a\,(R_1 - R_2)
```

«Qué dato de campo cambiaría la decisión» es el quiebre más cercano del paso 11. Las dos frases se
arman con las cifras de la corrida: no hay texto escrito a mano. Cuando el quiebre es una caída de la
venta del sitio 1, la frase la compara con un error del modelo: en la clave `comparacion.dato_campo` de
la página, con el MAPE dejando una tienda fuera (lo único que se conoce en un proyecto real); en el
README, con el MAPE contra la verdad de la simulación en los hexágonos sin tienda (paso 17), que es el
error que corresponde a un local nuevo.

## 13. Reproducibilidad

Un solo generador `numpy.random.default_rng(20261128)` y siempre el mismo orden de extracciones:
población e ingreso (dos por celda, en orden de identificador H3), orden de sorteo de las tiendas
propias, de la competencia, atracción de la competencia y ruido de las ventas. El gradient boosting
usa la misma semilla. El ruido del alquiler sale de **otro** generador,
`default_rng([20261128, 1])`, una extracción por celda: así agregarlo no movió ninguna extracción de la
demo. Los pasos 1 a 4 y 7 y 9 sin la corrección ni los costos son los de la demo publicada:
`python -m geomodelo export-web --solo-huff` escribe un `geomodelo.json` idéntico, byte a byte, al que
usa la página (lo prueba `tests/test_determinismo.py` con su SHA-256).

**Entre máquinas.** La semilla no alcanza. La venta de Huff es un producto de matrices, y OpenBLAS (la
biblioteca que usa numpy) elige en tiempo de ejecución el código según las instrucciones vectoriales del
procesador: cada variante suma en otro orden y el resultado cambia en los últimos bits, unas 10⁻¹³ veces
el valor. En casi todo el cálculo eso desaparece al redondear a Bs. En el gradient boosting no: cuando dos
cortes de un árbol casi empatan, el último bit decide cuál gana, y la venta estimada de un sitio llegaba a
cambiar 0,8 % entre dos máquinas con las mismas versiones y el mismo código (medido: el margen del sitio 1
daba Bs 1.031.169, 1.033.734, 1.034.414 o 1.035.419 según el procesador).

Por eso los atributos y el objetivo entran a los tres modelos **a precisión fija**, al entrenar y al
predecir (`ventas.py`, `DECIMALES_ATRIBUTO` y `DECIMALES_OBJETIVO`):

| Entrada | Precisión |
|---|---|
| `demanda_3km` (Bs) y los conteos (`poblacion_1500m`, `competidores_1km`, `competidores_3km`, `propias_2km`) | enteros |
| `log_venta_huff`, `ingreso_1500m`, `troncal_km`, `primaria_km`, `dist_centro_km` | 6 decimales |
| Objetivo: logaritmo de la venta observada sobre la venta de Huff | 6 decimales |

Es mucho más fino que el dato (una millonésima de la corrección o de un km; un boliviano en decenas de
millones) y cientos de miles de veces más grueso que el ruido, así que todas las máquinas ven los mismos
números y ajustan el mismo modelo. Queda un caso teórico: un valor que cae justo en el borde de un
redondeo puede redondearse distinto en dos máquinas. Con este margen es raro (del orden de una corrida
en varios miles, por la cuenta de cuántos valores entran y cuánto ruido traen), no imposible. El CI lo
vigila: repite `make reproducir` forzando otras dos variantes de
OpenBLAS (`OPENBLAS_CORETYPE`) y exige que `outputs/` y el README salgan iguales, y
`tests/test_ventas.py` comprueba que un ruido de 10⁻¹³ en las entradas no cambia ninguna predicción.

Las piezas que se sumaron después usan generadores aparte, derivados de la semilla, para no mover
ninguna extracción anterior: `default_rng([semilla, 2])` para el ruido de la verdad de la simulación
(paso 17), `[semilla, 3]` para los escenarios de la incertidumbre (paso 14) y `[semilla, 4]` para las
permutaciones de la explicación (paso 16). La verdad se calcula con los atributos a precisión fija; las
probabilidades, coberturas y montos se redondean antes de escribirse, y el plan de aperturas elige con
márgenes redondeados a Bs y desempate por identificador H3.

## 14. Incertidumbre (`incertidumbre.py`)

**Intervalos jackknife+** (Barber, Candès, Ramdas y Tibshirani, 2021). La validación del paso 6 ya
entrenó $n$ = 24 modelos $\hat\mu_{-i}$, cada uno sin la tienda $i$; su residuo en la tienda que no vio
es $R_i = |r_i - \hat\mu_{-i}(x_i)|$. Para un candidato $k$, el intervalo de nivel $1-\alpha$ de la
corrección (en logaritmo) es

```math
\Big[\, \hat q^{-}_{\alpha}\{\hat\mu_{-i}(x_k) - R_i\},\ \ \hat q^{+}_{1-\alpha}\{\hat\mu_{-i}(x_k) + R_i\} \,\Big]
```

con $\hat q^-_\alpha$ el $\lfloor \alpha(n+1) \rfloor$-ésimo menor valor y $\hat q^+_{1-\alpha}$ el
$\lceil (1-\alpha)(n+1) \rceil$-ésimo menor. La venta nueva va de $V_k e^{\text{bajo}}$ a
$V_k e^{\text{alto}}$; el margen, con la misma cuenta lineal del paso 8 (canibalización y alquiler fijos).
Nivel: 90 %.

- **Qué supone.** Que las tiendas y el candidato son intercambiables: que un local nuevo se parece a las
  tiendas con que aprendió el modelo. No supone normalidad ni que el modelo esté bien especificado. La
  garantía teórica es $1 - 2\alpha$; en la práctica suele dar cerca de $1 - \alpha$.
- **Cómo se valida.** Contra la verdad de la simulación (paso 17): fracción de los hexágonos libres
  cuya corrección verdadera cae en su intervalo, a niveles de 50 % a 95 %, en esta ciudad y en las
  réplicas (paso 18). Línea base: el intervalo normal $\hat r_k \pm z_{1-\alpha/2}\, s$, con $s$ el
  desvío de los residuos dejando una tienda fuera.
- **Qué no hace.** No corrige el cambio de distribución entre tiendas y candidatos: si los candidatos
  están donde no hay tiendas, los intervalos cubren menos de lo nominal (es lo que pasa aquí, y se
  informa). No cubre la incertidumbre de la canibalización ni del alquiler.

**Probabilidad de ganar.** Se sortean $B$ = 20.000 escenarios. En cada uno, un modelo dejando una
tienda fuera $s$ al azar da la corrección de todos los sitios del ranking (el error del modelo, común a
todos), y a cada sitio se le suma un residuo con signo $e_j = r_j - \hat\mu_{-j}(x_j)$ sorteado aparte (lo
propio de cada local):

```math
\tilde r_k^{(b)} = \hat\mu_{-s_b}(x_k) + e_{j_{b,k}} \qquad
M_k^{(b)} = m\big(V_k e^{\tilde r_k^{(b)}} - C_k\big) - a R_k - F
```

Se informa la fracción de escenarios en que cada sitio del ranking es el de mayor margen y en la que
queda entre los tres primeros, los cuantiles de su margen y el **arrepentimiento esperado** del sitio
1, $\mathbb{E}[\max_k M_k^{(b)} - M_1^{(b)}]$. La probabilidad se compara en las réplicas con la
frecuencia con que el sitio 1 es de verdad el mejor del ranking.

## 15. Varias aperturas (`aperturas.py`)

Con $w_c = \sum_i f_i u_{ci}$ la utilidad de las tiendas propias ponderada por su factor observado, y
$g_j = e^{\hat r_j}$ la corrección del modelo para un local nuevo en $j$, el margen que suma a la red un
plan $S$ es

```math
\Pi(S) = m\left[\sum_c D_c \frac{w_c + \sum_{j \in S} g_j v_{cj}}{T_c + \sum_{j \in S} v_{cj}} - \sum_c D_c \frac{w_c}{T_c}\right] - \sum_{j \in S}\big(a R_j + F\big)
```

Con un solo sitio, $\Pi(\{k\}) = M_k$ exactamente (las pruebas lo comprueban); con varios, la
canibalización entre los nuevos queda adentro.

- **Greedy.** $S_0 = \varnothing$; en cada paso se agrega el hexágono libre que maximiza
  $\Pi(S \cup \{k\}) - \Pi(S)$ (redondeado a Bs; empate, identificador H3), hasta 10 aperturas. La curva
  de esos marginales dice cuántas aperturas siguen dejando margen.
- **Óptimo exacto en una instancia chica.** Con los 30 mejores hexágonos por margen individual se
  enumeran todos los planes de 1 a 4 locales ($\binom{30}{4}$ = 27.405) y se compara el mejor con el
  greedy sobre esos mismos candidatos.
- **Ingenuo.** Los $k$ primeros del ranking por margen: la suma de sus márgenes (lo que se cree leyendo
  la tabla) contra $\Pi$ de ese plan.
- **Qué no hace.** No reoptimiza las aperturas anteriores; la competencia no reacciona; la red de hoy no
  cambia. Con la corrección verdadera (paso 17) en lugar de $g_j$ se informa lo que dejaría cada plan de
  verdad.

## 16. Explicación (`explicacion.py`)

- **Importancia por permutación dejando una tienda fuera.** Para cada atributo se baraja su columna
  entre las tiendas (30 permutaciones) y cada tienda se predice con el modelo que no la vio; la
  importancia es el aumento medio del MAPE. Mide lo que el modelo usa para predecir tiendas nuevas. La
  importancia por reducción de impureza del boosting, en cambio, se mide sobre las tiendas de
  entrenamiento. Como la simulación solo usa tres atributos (vía troncal, ingreso del barrio y
  competidores a 1 km), un atributo sin efecto que pesa es una correlación espuria.
- **Dependencia parcial.** $\bar f(v) = \frac1n \sum_i \hat r(x_i \text{ con el atributo} = v)$ del
  modelo final, contra el efecto que puso la simulación, centrados los dos en su media sobre las
  tiendas. Se marca el rango de las tiendas: fuera de él el modelo extrapola. Con atributos
  correlacionados, la dependencia parcial evalúa combinaciones que no existen; es una descripción del
  modelo, no del mundo.
- **Cascada del sitio 1.** En los hexágonos a 3 km o menos, después de abrir: gasto $\sum_c D_c$;
  menos lo que se compra en la competencia, $\sum_c D_c \sum_{j \in \text{comp}} u_{cj}/(T_c + v_{ck})$;
  menos la fuga, $\sum_c D_c\, \phi/(T_c + v_{ck})$; menos lo que sigue en las tiendas propias; igual a
  $V_k$. Más la corrección del modelo, $V'_k - V_k$; menos la canibalización $C_k$; igual a $N_k$. Cada
  paso es exacto.

## 17. Contra la verdad de la simulación (`verdad.py`)

Las ventas observadas salen de la regla del paso 5. Un local nuevo en $k$ vendería, con la misma regla,

```math
V_k^{\text{verdad}} = V_k \exp\!\big(\text{visibilidad}_k + \text{ingreso}_k + \text{saturación}_k + \epsilon_k\big),
\qquad \epsilon_k \sim \mathcal{N}(0;\ 0{,}07)
```

con el ruido de un generador aparte. La canibalización verdadera es la del paso 7: en la ciudad simulada
lo que pierde cada tienda propia es la pérdida de Huff por su factor observado. El margen verdadero es
$M_k^{\text{verdad}} = m(V_k^{\text{verdad}} - C_k) - aR_k - F$.

Se informan: el error de la venta nueva estimada por cada modelo (entrenado con las 24 tiendas) en los
hexágonos libres con alguien al alcance, contra el error dejando una tienda fuera; el margen y el puesto
verdaderos del sitio que elige cada método (el modelo elegido, cada modelo, la regla simple); y el
**arrepentimiento**, $\max_{k \in \mathcal{L}} M_k^{\text{verdad}} - M_{\text{elegido}}^{\text{verdad}}$.

**La ventaja del modelo.** $V_k$ y las pérdidas de esa fórmula son las del Huff del modelo: la verdad usa su
misma forma, su alcance, su exponente y su fuga. Con `gravedad_verdad = (alcance, exponente)` la verdad
sale de otro Huff $V'_k$, igual en todo lo demás: las ventas observadas de las tiendas propias son
$V'_i \exp(\text{efectos}_i + \epsilon_i)$, y la venta y la canibalización verdaderas de un local nuevo salen de
$V'_k$ y de sus pérdidas. El modelo sigue calculando $V_k$ con 3 km y exponente 2, y aprende de esas ventas.
La corrección verdadera pasa a ser $\log(V^{\text{verdad}}_k / V_k)$; donde el modelo no ve a nadie y la verdad
sí, es infinita y ningún intervalo la cubre.

**Qué no hace.** Mide si el método recupera una regla conocida, que el modelo podría aprender. No dice
cómo le iría con ventas reales, donde la regla no se conoce y puede no estar entre los atributos.

## 18. Réplicas (`replicas.py`)

Todo el cálculo se repite con las semillas siguientes (`semilla + 1`, `+ 2`, ...) sobre la misma grilla
y la misma población del censo: otras tiendas, otras ventas simuladas, otro alquiler, otra validación
que puede elegir otro modelo. Si con una semilla una tienda propia no tiene venta de Huff, se salta a la
siguiente (se informa cuántas se probaron). Por defecto, 30 ciudades (`--replicas N` para cambiarlo).

En cada ciudad: el arrepentimiento de cada método (el modelo elegido por la validación, cada modelo
fijo, el **conservador**, que elige el sitio de mayor margen en el extremo bajo de su intervalo, y la
regla simple), si elige el mejor o uno de los tres mejores de verdad, la cobertura del intervalo
jackknife+ al 90 % y la probabilidad estimada de que el sitio 1 sea el mejor del ranking contra si lo es.

Además, por ciudad, lo que hace falta para leer una ciudad sola (paso 19): si el intervalo del sitio 1
cubrió su venta verdadera, el puesto del mejor hexágono de verdad en el ranking del modelo (o si queda
fuera), lo que se deja de ganar abriendo el mejor de verdad del ranking, y el arrepentimiento esperado
contra el realizado entre los del ranking. Y el **duelo** entre dos métodos: en cuántas ciudades uno
deja de ganar menos, lo mismo o más que el otro (en Bs enteros; si eligen el mismo hexágono, empatan).

**Con otra gravedad.** Las mismas ciudades (mismas semillas, tiendas, efectos y ruidos) se repiten con la
verdad de otro Huff (paso 17): alcance de 5 km, exponente 1,5 y exponente 2,5, uno a la vez
(`SupuestosAnalisis.otras_gravedades`). Los exponentes son los extremos que ya usa la sensibilidad; el
alcance de 5 km es un caso elegido para la prueba, no una medición. No se probó otra forma (por ejemplo,
una caída exponencial con la distancia) ni varias diferencias a la vez.

**Qué se probó y no sirvió.** Un dominio de aplicabilidad genérico (descartar candidatos lejos de toda
tienda en el espacio de los 10 atributos estandarizados) no cambió la elección en la ciudad del README:
el sitio 1 se parece a las tiendas en casi todo menos en el ingreso del barrio. Por eso no quedó en el
código. La regla conservadora sí está, y la tabla de réplicas dice si sirve.

## 19. El veredicto del sitio 1 (`veredicto.py`)

Nada de este paso cambia un cálculo ni entra a un modelo: son comparaciones entre cifras de los pasos 14
y 17, juntas para que el README, las figuras y el JSON digan lo mismo sobre el sitio que elige el modelo.

- **¿El intervalo cubrió la verdad?** $V_1^{\text{verdad}}$ contra el intervalo jackknife+ de la venta del
  sitio 1, y $M_1^{\text{verdad}}$ contra el de su margen, redondeados a Bs.
- **¿Dónde está el mejor de verdad?** El puesto de $\arg\max_{k \in \mathcal{L}} M_k^{\text{verdad}}$ en el
  ranking del modelo (paso 9), o que no está. El ranking exige 1,2 km entre sitios, así que el mejor de
  verdad puede ser vecino de un sitio del ranking y quedar fuera.
- **Lo esperado contra lo realizado.** El arrepentimiento esperado del paso 14 se calcula solo entre los
  sitios del ranking $\mathcal{R}$; lo comparable es
  $\max_{k \in \mathcal{R}} M_k^{\text{verdad}} - M_1^{\text{verdad}}$, no el arrepentimiento frente al
  mejor hexágono libre.
- **La lista corta.** $\max_{k \in \mathcal{L}} M_k^{\text{verdad}} - \max_{k \in \mathcal{R}} M_k^{\text{verdad}}$:
  lo que se dejaría de ganar si la verificación de campo acertara cuál de los sitios del ranking es el
  mejor de verdad. Es un techo de lo que aporta el campo sobre esa lista, no una estimación de lo que
  aporta una visita real.

La recomendación del README («usar el ranking como lista corta y verificar en campo») no depende de cómo
salió la ciudad de la semilla publicada: en un proyecto real eso no se sabe. Lo que cambia con la ciudad
es el veredicto que la acompaña («acierta», «queda cerca», «se equivoca»), y las réplicas dicen qué tan
seguido pasa cada cosa.

**Qué no hace.** No corrige el modelo ni elige otro sitio: informa. Tampoco prueba que la lista corta
contenga al mejor; el README dice en cuántas ciudades lo contiene.
