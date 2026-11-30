# Datos

## `scz_vias.json`: red vial de Santa Cruz de la Sierra (dato real)

**Fuente:** [OpenStreetMap](https://www.openstreetmap.org/), © colaboradores de OpenStreetMap.
**Licencia:** [Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
Detalle de la atribución en <https://www.openstreetmap.org/copyright>.

Es un extracto reducido: avenidas y calles principales, con clase, nombre y geometría.

| Clase (`highway` de OSM, sin `_link`) | Vías | Km |
|---|---:|---:|
| `trunk` (troncal) | 466 | 100,3 |
| `primary` (primaria) | 618 | 105,6 |
| `secondary` (secundaria) | 1.511 | 378,4 |
| `tertiary` (terciaria) | 1.340 | 392,8 |
| **Total** | **3.935** | **977,1** |

28.476 vértices; 3.345 vías tienen nombre. Coordenadas en grados WGS84 redondeadas a 5 decimales
(alrededor de 1 m).

**Formato:** una lista de objetos `{"clase": "trunk", "nombre": "Cuarto Anillo", "puntos": [[lon, lat], ...]}`.
Las vías `*_link` (ramales) van con la clase de la vía a la que pertenecen.

**Cómo se obtuvo.** Se bajó de la API de Overpass con `out geom` y se redujo a esos tres campos. La
consulta exacta y la fecha de descarga no quedaron registradas (se bajó en 2026 para la demo de la
página). Por los datos, la caja que cubren es:

| Borde | Valor |
|---|---|
| Oeste | −63,30502 |
| Sur | −17,88432 |
| Este | −63,07915 |
| Norte | −17,67791 |

Una consulta equivalente (Overpass QL), en dos partes como la original:

```
[out:json][timeout:180];
way["highway"~"^(trunk|primary|secondary)(_link)?$"](-17.885,-63.306,-17.677,-63.079);
out geom;
```

```
[out:json][timeout:180];
way["highway"~"^tertiary(_link)?$"](-17.885,-63.306,-17.677,-63.079);
out geom;
```

Con `out geom` Overpass devuelve las vías enteras aunque salgan de la caja, así que una descarga
nueva puede traer algunas vías de más o de menos y valores algo distintos: OSM se actualiza todo el
tiempo.

**Huella del archivo usado (SHA-256):**
`5b663edfca26b581f3b9663cbba4c0b01660a9ef34d1455e9317efad73c7b9fb`

### Qué implica la ODbL para este repo

- Las figuras (`docs/img/`) y la demo son *obras producidas* con datos de OSM: llevan la
  atribución «© colaboradores de OpenStreetMap».
- `scz_vias.json`, `outputs/web/vias.json` y los atributos viales de `outputs/hexagonos.geojson`
  (`indice_vial`, `vias_km_*`) son bases de datos derivadas de OSM: se distribuyen bajo la ODbL.
- El código del repo es MIT (ver `LICENSE`); la licencia MIT no cubre estos datos.

## `censo_h3r8.csv`: población por hexágono (dato real)

**Fuente:** Instituto Nacional de Estadística de Bolivia (INE), Censo de Población y Vivienda 2024, fichas
resumen del [geoportal](https://geoportal.ine.gob.bo). **Elaboración propia, no oficial**: la tabla sale de
`outputs/hexagonos.csv` del [censo-h3-bolivia](https://github.com/nicolas-miranda-b/censo-h3-bolivia), que pide al
geoportal una ficha por hexágono H3 de resolución 8 en los seis municipios del área metropolitana y
respeta el secreto estadístico (los hexágonos que el INE no publica se suman hacia arriba o quedan sin
dato; nunca se reconstruyen).

| Columna | Qué es |
|---|---|
| `h3` | Hexágono H3 de resolución 8 |
| `fuente` | `hexagono` (su propia ficha), `grupo_r7` (estimado de un grupo de hexágonos no publicados) o `sin_dato` |
| `poblacion` | Personas según el censo (vacío si `sin_dato`) |
| `nse_indice` | Índice de nivel socioeconómico (promedio de 5 indicadores estandarizados) |
| `nse_quintil` | Quintil de población del índice (1 a 5) |

Para actualizarla: correr `make extraer` y `make reproducir` en el censo-h3-bolivia y copiar esas cinco columnas.

**Lo que la tabla no ubica.** La tabla suma 2.060.163 personas; el geoportal da 2.062.326 para los seis
municipios (`data/totales_municipio.json` del censo-h3-bolivia; aquí, `POBLACION_OFICIAL` en
`src/geomodelo/censo.py`). Las 2.163 de diferencia viven en los 237 hexágonos `sin_dato`. Es el único
dato de esos hexágonos que usa el modelo, y solo para acotar cuánto pueden pesar: por hexágono no se sabe
y no se reconstruye. Un hexágono de la grilla que no está en la tabla no tiene manzanos del censo
(`sin_manzanos` en las salidas): ahí el cero es el dato. Si se actualiza la tabla, actualizar también
`POBLACION_OFICIAL`.

## Lo que no está en esta carpeta

Ingreso en Bs, gasto, tiendas, competencia, ventas y alquiler **no son datos**: los simulan o los
suponen `src/geomodelo/simulacion.py`, `src/geomodelo/censo.py` (gasto por persona) y
`src/geomodelo/costos.py` con semilla fija cada vez que se corre el modelo. La población simulada de la
primera versión sigue en `simulacion.py` (`--poblacion simulada`). El local tipo, el margen bruto y el costo fijo son supuestos con nombre en
`src/geomodelo/config.py`. No hay datos de ningún cliente ni de ninguna empresa real.
