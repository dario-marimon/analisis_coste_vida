# Análisis de las fuentes definitivas: coste de la vida y poder adquisitivo por comunidad autónoma

Práctica de APM · Grupo: Unai, Álvaro, Darío y María · 06/11/2026

Este documento sustituye a `analisis_fuentes_v2.md` (y antes a `analisis_fuentes.md` y `guia_fuentes.md`, en `datos/archivo/`). **Cambio respecto a la v2:** el grupo decide dejar fuera el IPCA de Eurostat (comparación con Europa); se archiva en `datos/archivo/raw/eurostat/`. Recoge la selección final de fuentes y, para cada una, qué contiene, cómo se lee, qué problemas tiene y a qué parte del almacén de datos va. También recoge el diseño de hechos y dimensiones, y qué pregunta responde cada fuente.

Todo lo que aparece como **(comprobado)** se ha verificado directamente sobre los ficheros de `data/raw/`. Lo marcado como **(por comprobar)** está pendiente. Las cifras de la sección 10 son cálculos de prueba sobre datos sin limpiar: sirven para comprobar que los cruces funcionan, no son resultados.

Para regenerar los datos: `python3 scripts/descargar_datos.py`, desde la carpeta `practica/`.

---

## Índice

1. Resumen
2. Las preguntas del proyecto
3. Conceptos básicos
4. Fuentes seleccionadas y descartadas
5. Diseño del almacén: hechos y dimensiones
6. Ficha de cada fuente
7. Tablas de correspondencias
8. Enriquecimiento
9. Qué responde cada fuente y cómo se cruzan
10. Cálculos de prueba
11. Calidad de los datos y tareas obligatorias del apartado 4
12. Decisiones abiertas
13. Reproducibilidad, licencias y enlaces

---

## 1. Resumen

- **Tres preguntas:**
  - qué grupos de gasto suben más en cada comunidad;
  - si el poder adquisitivo de los trabajadores ha subido o bajado;
  - cuántos euros más le cuesta a un hogar mantener su consumo.
- **Cinco fuentes**, de las 18 que se habían descargado:

| Papel | Fuente | Fichero en `data/raw/` |
|---|---|---|
| `hecho_precios` | INE, IPC base 2025 (tabla 76136) | `ine/76136_ipc_b2025_indices_ccaa_grupos_mensual.csv` |
| `hecho_coste_laboral` | INE, ETCL (tabla 6061) | `ine/6061_etcl_coste_laboral_trabajador_ccaa_trimestral.csv` |
| `hecho_gasto_hogares` | INE, EPF (tabla 73991) | `ine/73991_epf_gasto_ccaa_grupos_anual.csv` y `ine_api/73991_epf_gasto_ccaa_grupos_anual.json` |
| Enriquecimiento 1: territorio | Wikidata | `wikidata/ccaa.json` |
| Enriquecimiento 2: mapa | Eurostat GISCO | `gisco/NUTS_RG_10M_2024_4326_LEVL_2.geojson` |

- **Organismos:** INE, Eurostat (servicio GISCO) y Wikidata.
- **Formatos y vías de acceso:** CSV, API JSON del INE, consulta SPARQL y GeoJSON.
- **Almacén:** constelación de tres tablas de hechos con dimensiones compartidas (territorio, tiempo, grupo de gasto) más una dimensión propia del coste laboral (sector).
- **Cobertura:** hay datos para todos los hechos y dimensiones. La única carencia son **Ceuta y Melilla**: no están en la ETCL y en la EPF faltan sus datos de 2019 y otros años.

---

## 2. Las preguntas del proyecto

### 2.1 Redacción actual

> **1.** ¿Qué grupos de gasto han subido más de precio en cada comunidad?
>
> **2.** ¿Ha ganado o ha perdido poder adquisitivo el trabajador medio de cada comunidad? Es decir, ¿su salario ha crecido más o menos que los precios?
>
> **3.** ¿Cuántos euros más al año le cuesta a un hogar medio de cada comunidad mantener su consumo, y qué grupos de gasto explican la mayor parte de ese aumento?

**Cambios respecto a la propuesta** (para documentar en el apartado 2 de la memoria):
- **Pregunta 2.** Antes era "¿cómo se compara la evolución de los precios con la del coste laboral por comunidad?". Se ha reformulado para que hable directamente de **poder adquisitivo**, que es lo que de verdad se quiere saber.
- **Pregunta 3.** Antes era "¿cuánto gastan los hogares en cada grupo y cuánto ha subido el precio de ese mismo grupo?". Se ha reformulado para expresar el resultado **en euros y por grupos**. El motivo está en el apartado 2.4.

### 2.2 Pregunta 1: qué grupos suben más

La inflación general esconde diferencias. Que el IPC suba un 20 % no significa que todo suba un 20 %: unos grupos suben mucho más y otros casi nada. La pregunta busca, para cada comunidad, **qué grupos de gasto se han encarecido más** entre dos años.

- **Datos:** IPC por comunidad y grupo.
- **Resultado esperado:** una tabla o gráfica de subida por grupo y comunidad.

### 2.3 Pregunta 2: poder adquisitivo

**Poder adquisitivo** es la cantidad de cosas que se pueden comprar con un sueldo. Si el sueldo sube un 10 % pero los precios suben un 15 %, se cobran más euros y se compra menos. Es la diferencia entre sueldo **nominal** (los euros de la nómina) y sueldo **real** (lo que se puede comprar con ellos).

$$\text{Variación del poder adquisitivo} = \frac{1 + \Delta \text{salario}}{1 + \Delta \text{IPC}} - 1$$

- $\Delta \text{salario}$: subida del salario entre los dos años, en tanto por uno (un 10 % es $0{,}10$).
- $\Delta \text{IPC}$: subida de los precios en el mismo periodo, en tanto por uno.
- $1 + \Delta$: el factor por el que se ha multiplicado cada cosa.
- El cociente compara cuánto se ha multiplicado el sueldo con cuánto se han multiplicado los precios. El $-1$ lo devuelve a porcentaje de cambio.

Ejemplo: sueldo +10 % y precios +15 % dan $\frac{1{,}10}{1{,}15} - 1 = -4{,}35\,\%$. A veces se aproxima restando ($10\,\% - 15\,\% = -5\,\%$), pero la fórmula del cociente es la exacta.

- **Datos:** IPC general + coste salarial de la ETCL.
- **Resultado esperado:** un valor por comunidad, positivo (gana poder adquisitivo) o negativo (lo pierde). Encaja bien en un mapa.
- **Matices para la memoria:**
  - Se usa el salario **bruto**: no hay salario neto por comunidad.
  - Es una **media**: si una comunidad crea mucho empleo mal pagado, la media baja aunque a nadie le bajen el sueldo.
  - El cruce muestra **asociación, no causa**.

### 2.4 Pregunta 3: sobrecoste del hogar

No todos los productos pesan igual en el bolsillo. Si el tabaco sube un 30 % y la alimentación un 10 %, por porcentaje ha subido más el tabaco. Pero un hogar que gasta 300 € al año en tabaco y 5.000 € en alimentación paga 90 € más por el tabaco y 500 € más por la comida.

La pregunta combina **cuánto gasta el hogar en cada grupo** (EPF) con **cuánto ha subido el precio de ese grupo** (IPC):

$$\text{Sobrecoste} = \sum_{g=1}^{13} \text{gasto}_{g} \times \Delta \text{precio}_{g}$$

- $g$: cada uno de los 13 grupos de gasto.
- $\text{gasto}_g$: gasto medio por hogar en el grupo $g$ en el año de referencia, en € (EPF).
- $\Delta \text{precio}_g$: subida del índice del grupo $g$ desde ese año, en tanto por uno (IPC).
- **Intuición:** cuánto más le costaría hoy a ese hogar comprar exactamente lo mismo que compraba en el año de referencia.

La contribución de cada grupo ($\text{gasto}_g \times \Delta \text{precio}_g$) dice qué parte del sobrecoste explica.

**Por qué se reformuló.** El IPC general de cada comunidad **ya está ponderado** por lo que gastan sus hogares: el INE construye las ponderaciones con datos de gasto. Si la pregunta se quedara en "cuánto ha subido el coste de la vida en porcentaje", la respuesta sería casi el IPC general. Los cálculos de prueba lo confirman (sección 10.3). Lo que sí aporta la pregunta es:
- **pasar a euros**, que es más comprensible;
- **el reparto por grupos**.

**Matiz de vivienda (alquiler imputado).** En la EPF, la vivienda pesa en torno al 31-33 % del gasto, porque incluye el **alquiler imputado**: lo que "pagaría" de alquiler quien vive en una casa propia. El IPC no lo incluye. Al multiplicar el gasto de la EPF en vivienda por la subida del IPC de vivienda, la contribución de la vivienda sale **inflada**. La tabla 73991 no separa el alquiler imputado (solo da grupos de 2 dígitos). Hay que explicarlo en la memoria o buscar una tabla de la EPF con más desglose (por comprobar).

---

## 3. Conceptos básicos

### 3.1 Las tres estadísticas del INE

| | IPC | ETCL | EPF |
|---|---|---|---|
| Nombre | Índice de Precios de Consumo | Encuesta Trimestral de Coste Laboral | Encuesta de Presupuestos Familiares |
| Mide | Cómo cambian los **precios** | Cuánto **cuesta y cobra** un trabajador | En qué **gastan** los hogares |
| A quién pregunta | Precios recogidos en comercios | **Empresas** | **Hogares** |
| Unidad | Índice (base 2025 = 100) | € por trabajador y mes | € al año por hogar o persona, y % |
| Periodicidad | Mensual | Trimestral | Anual |
| Desglose usado | Comunidad × 13 grupos | Comunidad × 4 sectores | Comunidad × 13 grupos |

### 3.2 Índice frente a nivel

- **Un índice no son euros.** Expresa cuánto ha cambiado algo respecto a un año base. Índice 104 con base 2025 = 100 significa "un 4 % más caro que en 2025". El IPC dice cuánto han cambiado los precios, no cuánto cuesta el pan.
- **Un nivel sí son euros.** La ETCL y la EPF dan euros.

Consecuencia: los índices de dos comunidades no dicen cuál es más cara, solo cuál se ha **encarecido** más.

### 3.3 Coste laboral y coste salarial

```
COSTE LABORAL TOTAL  (lo que le cuesta a la empresa cada trabajador)
├── COSTE SALARIAL TOTAL  (sueldo bruto: lo que figura en la nómina antes de impuestos)
│     ├── coste salarial ordinario  (lo de cada mes)
│     └── pagas extra, atrasos
└── OTROS COSTES  (no llegan al trabajador)
      ├── cotizaciones obligatorias a la Seguridad Social a cargo de la empresa
      ├── percepciones no salariales (indemnizaciones, dietas...)
      └── − subvenciones y bonificaciones
```

**Para la pregunta 2 se usa el coste salarial total**: es lo que cobra la persona. En los datos se cumple exactamente que coste laboral total = coste salarial total + otros costes, en todas las filas **(comprobado)**. Sirve como regla de validación.

### 3.4 Formato largo

Los CSV del INE tienen **un solo número por fila**, en la columna `Total`. Las demás columnas dicen qué es ese número: dónde, de qué, qué tipo, cuándo. El índice y la variación anual del mismo mes no están en dos columnas, sino en **dos filas**. El número de filas es el producto de los valores de cada columna: IPC = 20 territorios × 14 grupos × 4 tipos de dato × 297 meses = 332.640.

En el ETL hay que **filtrar** (quedarse con un tipo de dato) y a veces **pivotar** (convertir valores de una columna en columnas nuevas).

### 3.5 Granularidad

**La granularidad es del hecho:** qué representa exactamente una fila de medidas. Las dimensiones no tienen granularidad; tienen **niveles** (mes → trimestre → año). Cada hecho elige a qué nivel de cada dimensión se engancha, y esa elección es su granularidad. Regla: se guarda el nivel más detallado que da la fuente. De mes se puede subir a año; de año no se puede bajar a mes.

---

## 4. Fuentes seleccionadas y descartadas

### 4.1 Inventario de las fuentes definitivas

| Fichero | Organismo | Formato y acceso | Tamaño | Filas o elementos | Periodo |
|---|---|---|---|---|---|
| `ine/76136_...csv` | INE | CSV, descarga masiva | 28 MB | 332.640 filas | 2002M01 – 2026M09 |
| `ine/6061_...csv` | INE | CSV, descarga masiva | 3,9 MB | 37.296 filas | 2008T1 – 2026T2 |
| `ine/73991_...csv` | INE | CSV, descarga masiva | 4,0 MB | 33.600 filas | 2016 – 2025 |
| `ine_api/73991_...json` | INE | JSON, API Tempus (servicio web) | 5,2 MB | 3.360 series | 2016 – 2025 |
| `wikidata/ccaa.json` | Wikidata | JSON, consulta SPARQL | 52 KB | 57 resultados | actual |
| `gisco/NUTS_RG_10M_2024_4326_LEVL_2.geojson` | Eurostat (GISCO) | GeoJSON, descarga | 1,2 MB | 299 regiones (19 de España) | NUTS versión 2024 |

### 4.2 Por qué estas

**Precios: IPC 76136 y no 50913.**

| | 76136 (base 2025) | 50913 (base 2021) |
|---|---|---|
| Último dato | **2026M09** | 2025M12 |
| Clasificación | ECOICOP **ver.2**, 13 grupos | ECOICOP ver.1, 12 grupos |
| ¿Mismos grupos que la EPF? | **Sí** | No |
| Huecos | 0 | 684 en variaciones |

Sin grupos comunes con la EPF, la pregunta 3 no se puede responder.

**Salarios: ETCL 6061 y no EAES (28191) ni EPA por deciles (66241).**

| | ETCL | EAES | EPA deciles |
|---|---|---|---|
| Último dato | **2026T2** | 2024 | 2024 |
| Huecos | **0** | 0 | 895 valores `..` (secreto estadístico) |
| Código de comunidad | **Sí** (`01 Andalucía`) | No (`Andalucía`) | Sí |
| Ceuta y Melilla | No | No | Sí |

La ETCL es la más reciente, no tiene huecos y usa el mismo formato de territorio que el IPC.

**Gasto: EPF 73991**, que es la única fuente de gasto por comunidad y grupo. Se conservan las dos versiones (CSV y API JSON). Contienen los mismos datos; la API permite cumplir el requisito de conectar con un servicio web.

**Enriquecimientos:** ver sección 8.

### 4.3 Fuentes descartadas (archivadas en `datos/archivo/raw/`)

| Fichero | Contenido | Por qué no |
|---|---|---|
| `ine/50913` | IPC base 2021 | Clasificación antigua; sustituido por el 76136 |
| `ine/76162` + API | Ponderaciones del IPC 2026 | Un solo año; la pregunta 3 usa el gasto real de la EPF |
| `ine/28191` + API | EAES, ganancia anual | La ETCL cubre la pregunta 2 con datos más recientes |
| `ine/66241` | EPA, salarios por decil | Ídem; además, 895 valores secretos |
| `ine/80270` + API | IPV, precio de compraventa de vivienda | Ninguna pregunta trata la vivienda por separado |
| `ine/59056` | IPVA, precio del alquiler | Ídem; además, sin Navarra ni País Vasco |
| `ine/49145` + API | ECV, renta por persona | Ninguna pregunta trata la renta |
| `ine/56940` | Población por edad y sexo | Solo haría falta para valores per cápita |
| `ine/60133` | Hogares por provincia | Solo haría falta para pasar a gasto total |
| `eurostat/nama_10r_2hhinc`, `nama_10r_2gdp` | Renta y PIB regionales | Sin pregunta asociada |
| `eurostat/prc_hicp_minr` | IPCA de España y UE-27 (comparación con Europa) | Descartado por el grupo el 6 nov. Ficha completa en `analisis_fuentes_v2.md`, sección 6.7 |
| `mivau/` | Valor tasado de la vivienda | Sin pregunta asociada |
| `carburantes/` | Precios por gasolinera | Sin pregunta asociada. Es el **candidato a extra** si hiciera falta otro organismo |

---

## 5. Diseño del almacén: hechos y dimensiones

### 5.1 Esquema general: constelación

```
                              dim_tiempo
                    (mes → trimestre → año, con nivel)
                 mes ▲              trimestre ▲            año ▲
                     │                        │               │
 dim_grupo_gasto ◄── hecho_precios     hecho_coste_laboral    hecho_gasto_hogares ──► dim_grupo_gasto
                     │                    │        │          │                       (la misma)
                     ▼                    ▼        ▼          ▼
                  dim_territorio ◄────────┘    dim_sector     │
                  (la misma para los tres) ◄───────────────────┘
```

Son tres esquemas en estrella que comparten las dimensiones **territorio**, **tiempo** y **grupo de gasto**. Esas son las **dimensiones conformadas** (Tema 3). Gracias a ellas se pueden cruzar los hechos (*drill-across*, Tema 2), que es lo que exigen las preguntas 2 y 3.

### 5.2 Hechos

#### `hecho_precios`

| | |
|---|---|
| Fuente | IPC 76136 (INE) |
| Qué mide | Cómo cambian los precios |
| Granularidad | Una fila = **un mes × un territorio × un grupo de gasto** |
| Ejemplo | 2026M09 · Nacional · Índice general → 104,978 **(comprobado)** |
| Dimensiones | `dim_tiempo` (nivel mes), `dim_territorio`, `dim_grupo_gasto` |
| Medidas | `indice` (base 2025 = 100); `var_anual` (% respecto al mismo mes del año anterior, **calculada en el ETL**) |
| Filas | 20 × 14 × 297 = **83.160** |
| Preguntas | 1, 2 y 3 |

#### `hecho_coste_laboral`

| | |
|---|---|
| Fuente | ETCL 6061 (INE) |
| Qué mide | Cuánto cobra y cuesta de media un trabajador |
| Granularidad | Una fila = **un trimestre × un territorio × un sector** |
| Ejemplo | 2025T1 · Total Nacional · Total sectores → coste salarial total 2.290,46 € **(comprobado)** |
| Dimensiones | `dim_tiempo` (nivel trimestre), `dim_territorio`, `dim_sector` |
| Medidas | `coste_salarial_total` (obligatoria para la pregunta 2); opcionales: `coste_laboral_total`, `coste_salarial_ordinario` |
| Filas | 18 × 4 × 74 = **5.328** |
| Preguntas | 2 |

#### `hecho_gasto_hogares`

| | |
|---|---|
| Fuente | EPF 73991 (INE) |
| Qué mide | Cuánto gastan los hogares en cada grupo |
| Granularidad | Una fila = **un año × un territorio × un grupo de gasto** |
| Ejemplo | 2025 · 01 Andalucía · 01 Alimentos → gasto medio por hogar 5.432,36 € **(comprobado)** |
| Dimensiones | `dim_tiempo` (nivel año), `dim_territorio`, `dim_grupo_gasto` |
| Medidas | `gasto_medio_hogar` (€/año), `gasto_medio_persona` (€/año), `pct_gasto` (% del gasto total) |
| Filas | 20 × 14 × 10 = **2.800** (con huecos en Ceuta y Melilla) |
| Preguntas | 3 |

#### Aditividad de las medidas

Se trata de saber si cada medida se puede sumar a lo largo de las dimensiones (Tema 2):

| Medida | Tipo | Cómo se agrega |
|---|---|---|
| `indice` | **No aditiva** (sumar índices no significa nada) | `AVG` para pasar de mes a año |
| `var_anual` | No aditiva | No se agrega; se recalcula a partir del índice agregado |
| `coste_salarial_total` | No aditiva (es una media por trabajador) | `AVG` de los cuatro trimestres; así también desaparece el efecto de las pagas extra |
| `gasto_medio_hogar` | **Semiaditiva**: se suma entre grupos (gasto total del hogar), pero no entre comunidades ni años | `SUM` sobre grupos; `AVG` en las demás dimensiones |
| `pct_gasto` | No aditiva (los 13 grupos de una comunidad y año suman 100) | No se agrega; sirve para validar |

### 5.3 Dimensiones

#### `dim_territorio`

Es la pieza central de la integración: une todas las fuentes y funciona además como **tabla de correspondencias** de códigos.

| Columna | Ejemplo | Origen |
|---|---|---|
| `id_territorio` | 8 | Clave subrogada generada en el ETL |
| `codigo_ine` | `08` | INE (se separa de `08 Castilla - La Mancha`) |
| `nombre` | Castilla-La Mancha | Normalizado en el ETL |
| `nivel` | CCAA / Nacional | Asignado en el ETL |
| `codigo_iso` | `ES-CM` | Wikidata |
| `codigo_nuts` | `ES42` | Wikidata (corregido) |
| `wikidata_id` | `Q5748` | Wikidata |
| `capital` | Toledo | Wikidata |
| `superficie_km2` | 79463 | Wikidata |
| `latitud`, `longitud` | 39,50 / −3,00 | Wikidata (separadas del texto `Point(lon lat)`) |

- **Jerarquía:** comunidad → España.
- **Filas:** 19 comunidades + Nacional = 20.
- **La población no va aquí:** cambia cada año. Una dimensión describe cosas estables; lo que varía en el tiempo va a un hecho (Tema 3, transp. 96).

#### `dim_grupo_gasto`

| Columna | Ejemplo |
|---|---|
| `id_grupo` | 2 |
| `codigo_ecoicop` | `01` (`00` para el índice general o gasto total) |
| `nombre_grupo` | Alimentos y bebidas no alcohólicas |
| `nombre_en` | Food and non-alcoholic beverages |

- **Jerarquía:** grupo → total.
- **Filas:** 14.
- Une el IPC y la EPF. Los dos usan los mismos 13 grupos (sección 7.2).

#### `dim_tiempo`

**Problema:** cada hecho usa un nivel de tiempo distinto (mes, trimestre, año).

**Propuesta:** una sola dimensión con una columna `nivel` que indica si la fila es un mes, un trimestre o un año. Cada hecho apunta a filas de su nivel. El Tema 3 (transp. 83) muestra una tabla de tiempo con atributo de nivel de agregación. La ventaja es que todos los hechos comparten el atributo `anio` y cruzarlos por año es directo.

| `id_tiempo` | `nivel` | `anio` | `trimestre` | `mes` | `nombre_mes` | `etapa` (opcional) |
|---|---|---|---|---|---|---|
| 301 | mes | 2024 | 1 | 3 | Marzo | Normalización |
| 1101 | trimestre | 2024 | 1 | NULL | NULL | NULL |
| 2024 | año | 2024 | NULL | NULL | NULL | NULL |

- **Alternativa:** tres dimensiones pequeñas (`dim_mes`, `dim_trimestre`, `dim_anio`). A decidir (sección 12).
- **Rango:** 2002M01 – 2026M09 (IPC); 2008T1 – 2026T2 (ETCL); 2016 – 2025 (EPF).
- Los formatos de periodo de las fuentes son `2026M09`, `2026T2` y `2025`; el ETL los unifica.

#### `dim_sector`

| `id_sector` | `nombre` | Valor original en la ETCL |
|---|---|---|
| 1 | Total | `B_S Industria, construcción y servicios (excepto actividades de los hogares como empleadores y de organizaciones y organismos extraterritoriales)` |
| 2 | Industria | `Industria` |
| 3 | Construcción | `Construcción` |
| 4 | Servicios | `Servicios` |

- **Jerarquía:** sector → total.
- Solo la usa `hecho_coste_laboral`.

### 5.4 Resumen de granularidades

| Hecho | Tiempo | Territorio | Grupo de gasto | Sector |
|---|---|---|---|---|
| `hecho_precios` | **mes** | comunidad | grupo | — |
| `hecho_coste_laboral` | **trimestre** | comunidad | — | sector |
| `hecho_gasto_hogares` | **año** | comunidad | grupo | — |

Para cruzar hechos se sube todo al **año**, que es el nivel común. Se hace **al consultar**, no al guardar: cada hecho conserva su detalle original.

---

## 6. Ficha de cada fuente

### 6.1 Lo común a los CSV del INE

**(comprobado en los tres ficheros)**

- Separador `;`, codificación **UTF-8 con BOM** (un carácter invisible al inicio que puede pegarse al nombre de la primera columna) y finales de línea CRLF (Windows).
- Formato largo: un valor por fila en `Total`.
- **Números en formato español:** punto de miles y coma decimal (`3.388,15`). Hay que convertirlos a `3388.15`.
- **Territorio con código y nombre juntos** (`08 Castilla - La Mancha`): hay que separarlos.
- El total nacional se llama `Nacional` en el IPC y `Total Nacional` en la ETCL y la EPF.

### 6.2 IPC: `ine/76136_ipc_b2025_indices_ccaa_grupos_mensual.csv`

**Qué es.** Índice de Precios de Consumo con base 2025, por comunidad y grupo de gasto (ECOICOP ver.2). Desde enero de 2026 el INE publica el IPC en base 2025 y ha recalculado la serie hacia atrás hasta 2002.

**Ejemplo de fila:**
```
Comunidades y Ciudades Autónomas;Grupos ECOICOP ver.2;Tipo de dato;Periodo;Total
Nacional;Índice general;Índice;2026M09;104,978
```

| Columna | Qué es | Valores (comprobado) | Destino |
|---|---|---|---|
| `Comunidades y Ciudades Autónomas` | Territorio | 20: `Nacional`, `01 Andalucía` … `19 Melilla` | `dim_territorio` |
| `Grupos ECOICOP ver.2` | Grupo de gasto | 14: `Índice general`, `01 Alimentos y bebidas no alcohólicas` … `13 Cuidado personal, protección social, y bienes y servicios diversos` | `dim_grupo_gasto` |
| `Tipo de dato` | Qué es el número | 4: `Índice`, `Variación mensual`, `Variación anual`, `Variación en lo que va de año` | Se filtra: solo `Índice` |
| `Periodo` | Mes | 297: `2002M01` … `2026M09` | `dim_tiempo` (nivel mes) |
| `Total` | El valor | Índice base 2025 = 100 (`104,978`) | Medida `indice` |

**Calidad (comprobado):**
- Sin valores vacíos.
- Todas las combinaciones están presentes: 16.632 filas por territorio y 23.760 por grupo.
- Mínimo y máximo de la variación anual del índice general nacional: −1,4 % (2009M07) y **+10,8 % (2022M07)**.

**Transformaciones en el ETL:**
1. Filtrar `Tipo de dato = Índice` (de 332.640 filas a 83.160).
2. Separar código y nombre del territorio y del grupo; traducir `Nacional` a la fila nacional de `dim_territorio`.
3. Convertir `2026M09` en año y mes.
4. Convertir el número.
5. Calcular `var_anual` a partir del índice (*feature engineering*) y **compararla con la variación anual publicada** por el INE (validación). Por eso conviene no descartar esas filas hasta haber validado.

### 6.3 ETCL: `ine/6061_etcl_coste_laboral_trabajador_ccaa_trimestral.csv`

**Qué es.** Encuesta Trimestral de Coste Laboral: coste por trabajador y mes, desglosado en componentes, por comunidad y sector.

**Ejemplo de fila:**
```
Comunidades y Ciudades Autónomas;Sectores de actividad CNAE 2009;Componentes del coste;Periodo;Total
Total Nacional;B_S Industria, construcción y servicios (excepto actividades de los hogares como empleadores y de organizaciones y organismos extraterritoriales);Coste laboral total;2026T2;3.388,15
```

| Columna | Qué es | Valores (comprobado) | Destino |
|---|---|---|---|
| `Comunidades y Ciudades Autónomas` | Territorio | 18: `Total Nacional`, `01` … `17` (**sin Ceuta ni Melilla**) | `dim_territorio` |
| `Sectores de actividad CNAE 2009` | Sector | 4: `B_S ...` (= total), `Industria`, `Construcción`, `Servicios` | `dim_sector` |
| `Componentes del coste` | Parte del coste | 7 (tabla siguiente) | Se filtran y pivotan a columnas |
| `Periodo` | Trimestre | 74: `2008T1` … `2026T2` | `dim_tiempo` (nivel trimestre) |
| `Total` | El valor | € por trabajador y mes (`3.388,15`) | Medidas |

| Componente | Qué es | ¿Se usa? |
|---|---|---|
| Coste salarial total | Sueldo bruto, con pagas extra | **Sí (pregunta 2)** |
| Coste laboral total | Todo lo que paga la empresa | Opcional |
| Coste salarial ordinario | Sueldo sin pagas extra ni atrasos | Opcional (sin estacionalidad) |
| Otros costes | Coste laboral − coste salarial | Validación |
| Coste por cotizaciones obligatorias | Seguridad Social a cargo de la empresa | No |
| Coste por percepciones no salariales | Indemnizaciones, dietas… | No |
| Subvenciones y bonificaciones de la S. Social | Lo que se descuenta | No |

**Calidad (comprobado):**
- Sin valores vacíos.
- **Coste laboral total = coste salarial total + otros costes** en todas las filas (diferencia máxima: 0,00). Es una regla de validación.
- **Estacionalidad:** en 2025, el coste salarial nacional por trimestre fue 2.290,46 / 2.416,50 / 2.268,00 / 2.531,22 €. El 2T y el 4T son más altos por las pagas extra. Hay que comparar medias anuales o el mismo trimestre de cada año.
- **Atípico de Baleares:** coste salarial del 1T de 2019, 2020, 2021 y 2022 = 1.771,75 / 1.795,08 / **1.639,10** / 1.822,52 €. En 2021 cae por el turismo todavía sin recuperar tras el COVID. Es un caso para la tarea de valores atípicos y un argumento para no usar 2021 como año de referencia.

**Transformaciones en el ETL:**
1. Filtrar los componentes que se usan.
2. Pivotar los componentes a columnas.
3. Normalizar el nombre del sector total.
4. Separar el código de territorio.
5. Convertir `2026T2` en año y trimestre.
6. Convertir los números.
7. Validar la regla de la suma.

### 6.4 EPF: `ine/73991_epf_gasto_ccaa_grupos_anual.csv` (y su versión API)

**Qué es.** Encuesta de Presupuestos Familiares: gasto medio de los hogares por grupo (COICOP 2018, los mismos 13 grupos que el IPC) y comunidad.

**Ejemplo de fila:**
```
Comunidad autónoma de residencia;Tipo de dato;Gastos medios y distribución porcentual;Grupos de gasto (2 dígitos);Periodo;Total
01 Andalucía;Dato base;Gasto medio por hogar;01 Alimentos y bebidas no alcohólicas;2025;5.432,36
```

| Columna | Qué es | Valores (comprobado) | Destino |
|---|---|---|---|
| `Comunidad autónoma de residencia` | Territorio | 20: `Total Nacional`, `01` … `19` | `dim_territorio` |
| `Tipo de dato` | Dato o variación | 3: `Dato base`, `Variación respecto al año anterior`, `Variación respecto al año base (2016)` | Se filtra: solo `Dato base` |
| `Gastos medios y distribución porcentual` | Qué medida es | 4: `Gasto medio por hogar`, `Gasto medio por persona`, `Gasto medio por unidad de consumo`, `Distribución porcentual` | Se pivotan a columnas |
| `Grupos de gasto (2 dígitos)` | Grupo | 14: `01` … `13` + `Índice general` | `dim_grupo_gasto` |
| `Periodo` | Año | 10: `2016` … `2025` | `dim_tiempo` (nivel año) |
| `Total` | El valor | € al año o % | Medidas |

**Calidad (comprobado):**
- **Cuidado: `Índice general` en la EPF no es un índice.** Es el **gasto total** del hogar (la suma de los 13 grupos). En Total Nacional 2025 son 35.100,71 €. Se llama igual que el índice general del IPC, pero significa otra cosa.
- **Vacíos en las variaciones:** 7.280. Son normales: no hay año anterior para 2016.
- **`.` en el dato base:** 84, **todos de Ceuta y Melilla**. Es la marca del INE para un dato no publicado por poco fiable.
- **`.` en las variaciones:** 243, en varias comunidades.
- **La distribución porcentual** suma entre 98,03 y 100,03 según la comunidad y el año. Los valores bajos coinciden con grupos sin publicar.
- **Nombres distintos al IPC en dos grupos:** `02` y `10` (sección 7.2).
- **Ceuta y Melilla no tienen los 13 grupos en 2019**, el año de referencia propuesto. No se puede calcular su sobrecoste.

**Versión API (`ine_api/73991_...json`).** Lista de **3.360 series**, una por combinación de territorio × tipo de dato × medida × grupo. Cada serie:

```json
{
  "COD": "EPF567160",
  "Nombre": "Total Nacional. Dato base. Gasto medio por hogar. Índice general. ",
  "T3_Unidad": "Euros",
  "MetaData": [
    {"T3_Variable": "Total Nacional", "Nombre": "Total Nacional", "Codigo": "00"},
    {"T3_Variable": "Tipo de dato", "Nombre": "Dato base", "Codigo": ""},
    {"T3_Variable": "Gastos totales, medios, ...", "Nombre": "Gasto medio por hogar", "Codigo": ""},
    {"T3_Variable": "Grupos ECOICOP", "Nombre": "Índice general", "Codigo": "00"}
  ],
  "Data": [
    {"Fecha": "2025-01-01T00:00:00.000+01:00", "T3_TipoDato": "Definitivo", "Anyo": 2025, "Valor": 35100.71}
  ]
}
```

| Campo | Qué es |
|---|---|
| `COD` | Código de la serie en el INE |
| `Nombre` | Descripción de la serie (las dimensiones separadas por puntos) |
| `T3_Unidad` | Unidad (euros, porcentaje) |
| `MetaData` | Una entrada por dimensión, con su **código ya separado** (`Codigo`). Así no hay que partir `01 Andalucía` |
| `Data` | Una entrada por año: `Anyo` y `Valor`, **ya numérico** |
| `T3_TipoDato` | Si el dato es definitivo o provisional |

Son los mismos datos que el CSV. Hay que **aplanar** el JSON: una fila por cada elemento de `Data`, con los metadatos de su serie.

### 6.5 Wikidata: `wikidata/ccaa.json`

**Qué es.** Resultado de una consulta SPARQL a Wikidata (está en `scripts/descargar_datos.py`). Pide todas las entidades con código ISO 3166-2 de España (`ES-XX`) y sus propiedades.

**Estructura:** JSON estándar de resultados SPARQL. `head.vars` tiene la lista de variables y `results.bindings`, una lista de resultados, cada uno con `{"type": ..., "value": ...}` por variable.

| Variable | Propiedad | Qué es | Ejemplo |
|---|---|---|---|
| `ccaa` | (la entidad) | URI de la entidad | `http://www.wikidata.org/entity/Q5748` |
| `ccaaLabel` | etiqueta | Nombre en español | `Castilla-La Mancha` |
| `iso` | P300 | Código ISO 3166-2 | `ES-CM` |
| `nuts` | P605 | Código NUTS | `ES42` |
| `capital` / `capitalLabel` | P36 | Capital (entidad y nombre) | `Q5836` / `Toledo` |
| `area` | P2046 | Superficie en km² | `79463` |
| `coord` | P625 | Coordenadas como texto WKT | `Point(-3.000033333 39.500011111)` (**longitud primero**) |

**Calidad (comprobado):**

| Problema | Detalle | Tratamiento |
|---|---|---|
| Mezcla comunidades y provincias | 57 resultados; la mayoría son provincias (`provincia de Almería`, `ES611`) | Filtrar por NUTS de 4 caracteres |
| Canarias duplicada | Dos filas (capitales Las Palmas y Santa Cruz) | Dejar una; documentar la capitalidad compartida |
| Canarias con NUTS erróneo | `ES7` (nivel 1) en vez de `ES70` | Corregir a `ES70` |
| Baleares | Entidad `Q107356467` ("Islas Baleares"); también aparece la provincia `Q107356469` | (por comprobar) si es la entidad de la comunidad autónoma |
| Castilla y León sin capital | Campo vacío | Valor faltante justificado: no tiene capital oficial |
| Guadalajara duplicada | Dos filas con superficies distintas (10.834 y 12.167 km²) | Es provincia, se descarta al filtrar; buen ejemplo de duplicado inconsistente |
| Coordenadas en texto | `Point(lon lat)` | Separar con una expresión regular |
| Sin código INE | No hay columna común con el INE | Tabla de correspondencias (sección 7.1) |

### 6.6 GISCO: `gisco/NUTS_RG_10M_2024_4326_LEVL_2.geojson`

**Qué es.** Límites de las regiones europeas de nivel NUTS 2 (comunidades autónomas en España), versión NUTS 2024. Se ha descargado del servicio de distribución de GISCO (Comisión Europea). El nombre del fichero se lee así:
- `RG`: regiones (polígonos);
- `10M`: escala 1:10 millones (detalle medio);
- `2024`: versión NUTS;
- `4326`: sistema de coordenadas WGS84 (longitud y latitud);
- `LEVL_2`: nivel 2.

**Estructura:** un `FeatureCollection` con 299 `Feature` (todas las regiones NUTS 2 de Europa). Cada una tiene:

| Campo | Qué es | Ejemplo |
|---|---|---|
| `properties.NUTS_ID` | Código NUTS: **clave de unión** | `ES42` |
| `properties.NUTS_NAME` | Nombre en el idioma local | `Castilla-La Mancha` |
| `properties.LEVL_CODE` | Nivel NUTS | `2` |
| `properties.CNTR_CODE` | País | `ES` |
| `properties.NAME_LATN` | Nombre en alfabeto latino | `Castilla-La Mancha` |
| `properties.MOUNT_TYPE`, `URBN_TYPE`, `COAST_TYPE` | Tipologías (montaña, urbana, costera) | `0` |
| `geometry.type` | Tipo de geometría | `MultiPolygon` (todas las de España) |
| `geometry.coordinates` | Lista de puntos (longitud, latitud) que dibujan el contorno | `[[[[-3.05, 40.21], ...]]]` |

**Calidad (comprobado):**
- 19 regiones de España (`ES11` … `ES70`), **una por comunidad y ciudad autónoma**.
- Sus códigos coinciden con los de Wikidata **salvo Canarias** (`ES70` aquí, `ES7` en Wikidata).
- `Comunitat Valenciana ` lleva un **espacio al final**.
- Los nombres no coinciden con los del INE (`Principado de Asturias` frente a `Asturias, Principado de`). Por eso se une por código NUTS, no por nombre.

**Uso:** no se carga en el almacén (son miles de coordenadas sin valor analítico). Se guarda como fichero y lo usa la visualización del apartado 6, uniéndolo con los resultados por `codigo_nuts`. En el ETL se usa para **validar** que los 19 `codigo_nuts` de `dim_territorio` existen.

**Pendiente:** GISCO aplica unas condiciones de descarga y uso específicas. Hay que leerlas y citarlas en el README (por comprobar).

---

## 7. Tablas de correspondencias

### 7.1 Territorio

Wikidata y GISCO no tienen el código del INE, así que hace falta esta tabla. Hay 19 filas, revisables a mano; se guardaría como CSV propio del proyecto.

| INE | Nombre INE | ISO (Wikidata) | NUTS | Wikidata | Nombre Wikidata | Nombre GISCO | Capital (Wikidata) |
|---|---|---|---|---|---|---|---|
| 01 | Andalucía | ES-AN | ES61 | Q5783 | Andalucía | Andalucía | Sevilla |
| 02 | Aragón | ES-AR | ES24 | Q4040 | Aragón | Aragón | Zaragoza |
| 03 | Asturias, Principado de | ES-AS | ES12 | Q3934 | Asturias | Principado de Asturias | Oviedo |
| 04 | Balears, Illes | ES-IB | ES53 | Q107356467 (por comprobar) | Islas Baleares | Illes Balears | Palma de Mallorca |
| 05 | Canarias | ES-CN | ES70 (Wikidata: `ES7`) | Q5813 | Canarias | Canarias | Las Palmas de G. C. / Santa Cruz de Tenerife |
| 06 | Cantabria | ES-CB | ES13 | Q3946 | Cantabria | Cantabria | Santander |
| 07 | Castilla y León | ES-CL | ES41 | Q5739 | Castilla y León | Castilla y León | — |
| 08 | Castilla - La Mancha | ES-CM | ES42 | Q5748 | Castilla-La Mancha | Castilla-La Mancha | Toledo |
| 09 | Cataluña | ES-CT | ES51 | Q5705 | Cataluña | Cataluña | Barcelona |
| 10 | Comunitat Valenciana | ES-VC | ES52 | Q5720 | Comunidad Valenciana | `Comunitat Valenciana ` (espacio final) | Valencia |
| 11 | Extremadura | ES-EX | ES43 | Q5777 | Extremadura | Extremadura | Mérida |
| 12 | Galicia | ES-GA | ES11 | Q3908 | Galicia | Galicia | Santiago de Compostela |
| 13 | Madrid, Comunidad de | ES-MD | ES30 | Q5756 | Comunidad de Madrid | Comunidad de Madrid | Madrid |
| 14 | Murcia, Región de | ES-MC | ES62 | Q5772 | Región de Murcia | Región de Murcia | Murcia |
| 15 | Navarra, Comunidad Foral de | ES-NC | ES22 | Q4018 | Navarra | Comunidad Foral de Navarra | Pamplona |
| 16 | País Vasco | ES-PV | ES21 | Q3995 | País Vasco | País Vasco | Vitoria |
| 17 | Rioja, La | ES-RI | ES23 | Q5727 | La Rioja | La Rioja | Logroño |
| 18 | Ceuta | ES-CE | ES63 | Q5823 | Ceuta | Ciudad de Ceuta | Ceuta |
| 19 | Melilla | ES-ML | ES64 | Q5831 | Melilla | Ciudad de Melilla | Melilla |

**Cómo se une en Pentaho.** INE → (`codigo_ine`) → tabla de correspondencias → (`codigo_iso`) → Wikidata, y (`codigo_nuts`) → GISCO.

**Alternativa.** Unir por nombre con coincidencia aproximada (paso *Fuzzy match*, Levenshtein o Jaro-Winkler; Tema 6b). Los nombres difieren en el orden y en el idioma (`Rioja, La` / `La Rioja`, `Comunitat` / `Comunidad`), así que habría que normalizarlos antes. Puede servir para mostrar la técnica comparándola con la tabla de correspondencias.

### 7.2 Grupos de gasto

| Código | IPC (76136) | EPF (73991) | Nombre en inglés (ECOICOP) |
|---|---|---|---|
| 00 | Índice general | Índice general (= gasto total) | Total |
| 01 | Alimentos y bebidas no alcohólicas | igual | Food and non-alcoholic beverages |
| 02 | Bebidas alcohólicas y tabaco | **Bebidas alcohólicas, tabaco y estupefacientes** | Alcoholic beverages, tobacco and narcotics |
| 03 | Vestido y calzado | igual | Clothing and footwear |
| 04 | Vivienda, agua, electricidad, gas y otros combustibles | igual | Housing, water, electricity, gas and other fuels |
| 05 | Muebles, artículos del hogar y artículos para el mantenimiento corriente del hogar | igual | Furnishings, household equipment and routine household maintenance |
| 06 | Sanidad | igual | Health |
| 07 | Transporte | igual | Transport |
| 08 | Información y comunicaciones | igual | Information and communication |
| 09 | Actividades recreativas, deporte y cultura | igual | Recreation, sport and culture |
| 10 | Enseñanza | **Servicios de educación** | Education services |
| 11 | Restaurantes y servicios de alojamiento | igual | Restaurants and accommodation services |
| 12 | Seguros y servicios financieros | igual | Insurance and financial services |
| 13 | Cuidado personal, protección social, y bienes y servicios diversos | igual | Personal care, social protection and miscellaneous goods and services |

Basta con unir por los dos primeros caracteres. Los dos nombres distintos (02 y 10) se unifican en el ETL: es una tarea de "corregir errores".

### 7.3 Tiempo

| Fuente | Formato | Ejemplo | Conversión |
|---|---|---|---|
| IPC | `AAAAMmm` | `2026M09` | año = 4 primeros caracteres; mes = 2 últimos |
| ETCL | `AAAATt` | `2026T2` | año + trimestre |
| EPF | `AAAA` | `2025` | año |
| EPF API | fecha ISO | `2025-01-01T00:00:00.000+01:00` o campo `Anyo` | se usa `Anyo` |

---

## 8. Enriquecimiento

El enunciado obliga a **enriquecer** (apartado 4: "Enriquecer datos", entre las tareas obligatorias; el ejemplo es "incluir información adicional como latitud y longitud"). Usar Wikidata en concreto **no es obligatorio**, pero el apartado 5 lo valora positivamente. **Enriquecer es añadir información que las fuentes no traen, tomándola de una fuente externa.** Los datos del INE solo dan, de cada comunidad, un código y un nombre.

### 8.1 Wikidata → `dim_territorio`

| | |
|---|---|
| Qué añade | Identificador universal (`Q5748`), código ISO, código NUTS, capital, superficie, coordenadas |
| Dónde va | Columnas de `dim_territorio` |
| Clave de unión | `codigo_ine` → tabla de correspondencias → `codigo_iso` |
| Apartado 4 | Enriquecer + limpiar (sección 6.5) |
| Apartado 5 | **Imprescindible.** Las tripletas enlazan cada comunidad con su entidad de Wikidata (`schema:sameAs` u `owl:sameAs`, Tema 8) |
| Apartado 6 | Código ISO y coordenadas para el mapa |

**Pasos en Pentaho:**
1. Leer el JSON (*JSON input*) o lanzar la consulta en directo (*HTTP client* / *REST client*).
2. Filtrar las comunidades (*Filter rows*).
3. Eliminar duplicados (*Unique rows*) y corregir Canarias.
4. Separar coordenadas (*Regex evaluation*).
5. Unir con la tabla de correspondencias (*Stream lookup*).
6. Cargar `dim_territorio`.

### 8.2 GISCO → mapa del apartado 6

| | |
|---|---|
| Qué añade | El polígono (la forma) de cada comunidad |
| Dónde va | Fichero GeoJSON aparte, usado por la visualización (no se carga en el almacén) |
| Clave de unión | `codigo_nuts` = `NUTS_ID` |
| Apartado 4 | Validación: los 19 NUTS de `dim_territorio` deben existir en el GeoJSON |
| Apartado 6 | Hace posible el **mapa coroplético** (cada comunidad pintada de un color según su valor) |

**Diferencia con Wikidata.** Wikidata da **información sobre** cada comunidad y **un punto** en el mapa, suficiente para burbujas o etiquetas. GISCO da **la forma**, necesaria para pintar la comunidad entera. GISCO depende de Wikidata, que es quien aporta el código NUTS. Si la herramienta de visualización ya trae dibujadas las comunidades y las reconoce por código ISO, GISCO sobraría (por comprobar según la herramienta).

**A tener en cuenta:** Canarias aparece en su posición real, lejos de la península. Lo habitual es moverla a un recuadro.

### 8.3 Etiqueta de periodo (opcional) → `dim_tiempo`

Columna `etapa` en `dim_tiempo`, para interpretar las gráficas y justificar el año de referencia. Propuesta, a justificar con fechas oficiales:

| Etapa | Meses | Motivo |
|---|---|---|
| Pre-COVID | hasta 2020M02 | Inflación baja y estable |
| COVID | 2020M03 – 2021M06 | Estado de alarma; variación anual negativa (−0,6 % en 2020M07) |
| Inflación alta | 2021M07 – 2023M06 | Máximo de la serie: +10,8 % en 2022M07 |
| Normalización | desde 2023M07 | En torno al 2-3 % |

Los cortes son una decisión del grupo. Al basarse en criterio propio, cuenta más como *feature engineering* (o *binning* del tiempo) que como enriquecimiento externo.

---

## 9. Qué responde cada fuente y cómo se cruzan

### 9.1 Matriz de fuentes y preguntas

| Fuente | Pregunta 1 | Pregunta 2 | Pregunta 3 | Apartado 5 | Apartado 6 |
|---|---|---|---|---|---|
| IPC 76136 | **Sí** (todo) | **Sí** (índice general) | **Sí** (índice por grupo) | | Gráficas |
| ETCL 6061 | | **Sí** (coste salarial) | | | |
| EPF 73991 | | | **Sí** (gasto por grupo) | | |
| Wikidata | | | | **Sí** (enlaces) | ISO y coordenadas |
| GISCO | | | | | **Mapa** |

### 9.2 Cómo se responde cada pregunta en el almacén

| Pregunta | Hechos | Dimensiones | Nivel al que se cruzan | Operaciones OLAP |
|---|---|---|---|---|
| 1 | `hecho_precios` | tiempo, territorio, grupo | año × comunidad × grupo (o mes, para ver la evolución) | *slice* (dos años), *roll-up* (mes → año con `AVG`) |
| 2 | `hecho_precios` (grupo 00) + `hecho_coste_laboral` (sector total) | tiempo, territorio | **año × comunidad** | *roll-up* de ambos a año, *drill-across* |
| 3 | `hecho_gasto_hogares` + `hecho_precios` | tiempo, territorio, grupo | **año × comunidad × grupo** | *roll-up* del IPC a año, *drill-across* |

### 9.3 Periodo útil de cada pregunta

| Pregunta | Fuentes | Periodo común | Territorios |
|---|---|---|---|
| 1 | IPC | 2002 – 2026 | 19 + Nacional |
| 2 | IPC + ETCL | 2008 – 2026 (años completos hasta 2025) | 17 + Nacional (**sin Ceuta ni Melilla**) |
| 3 | IPC + EPF | 2016 – 2025 | 17 + Nacional con datos completos en 2019 (**Ceuta y Melilla incompletas**) |

---

## 10. Cálculos de prueba

**Método:**
- Medias anuales de los índices mensuales del IPC (12 meses) y del coste salarial total de la ETCL (4 trimestres, total de sectores).
- Gasto medio por hogar de la EPF de 2019.
- Año de referencia **2019**, el último antes del COVID; año final **2025**, el último completo.
- Datos en bruto, sin limpiar. **Son comprobaciones de que los cruces funcionan, no resultados.**

### 10.1 Pregunta 1: subida de precios 2019 → 2025

**Por grupo, nacional:**

| Grupo | Subida | Grupo | Subida |
|---|---|---|---|
| 00 Índice general | +21,7 % | 07 Transporte | +16,7 % |
| 01 Alimentos | **+37,9 %** | 08 Información y comunicaciones | **−3,4 %** |
| 02 Bebidas alcohólicas y tabaco | +21,7 % | 09 Ocio, deporte y cultura | +14,2 % |
| 03 Vestido y calzado | +8,5 % | 10 Enseñanza | +9,6 % |
| 04 Vivienda | +21,2 % | 11 Restaurantes y alojamiento | +26,8 % |
| 05 Muebles y hogar | +14,8 % | 12 Seguros y financieros | +21,8 % |
| 06 Sanidad | +8,4 % | 13 Cuidado personal y otros | +17,2 % |

**Por comunidad (índice general y los dos grupos que más suben):**

| Comunidad | General | 1.º | 2.º |
|---|---|---|---|
| Melilla | +24,2 % | 01 Alimentos +43,7 % | 02 Bebidas y tabaco +28,6 % |
| Castilla - La Mancha | +23,7 % | 01 +39,4 % | 11 Restaurantes +28,5 % |
| Balears, Illes | +22,8 % | 01 +38,0 % | 11 +29,1 % |
| Galicia | +22,8 % | 01 +37,8 % | 11 +30,7 % |
| Castilla y León | +22,7 % | 01 +39,9 % | 11 +27,1 % |
| Andalucía | +22,6 % | 01 +38,1 % | 11 +28,4 % |
| Extremadura | +22,5 % | 01 +40,2 % | 04 Vivienda +25,8 % |
| País Vasco | +22,3 % | 01 +40,0 % | 11 +25,3 % |
| Comunitat Valenciana | +22,2 % | 01 +37,7 % | 11 +28,3 % |
| Aragón | +22,0 % | 01 +38,6 % | 11 +25,4 % |
| Navarra | +22,0 % | 01 +40,1 % | 04 +24,5 % |
| Cantabria | +21,6 % | 01 +37,2 % | 11 +27,4 % |
| Rioja, La | +21,6 % | 01 +35,0 % | 11 +27,1 % |
| Asturias | +21,5 % | 01 +37,7 % | 11 +27,3 % |
| Murcia | +21,5 % | 01 +37,0 % | 11 +25,9 % |
| Canarias | +21,3 % | 01 +39,4 % | 11 +28,8 % |
| Ceuta | +21,2 % | 01 +40,5 % | 02 +26,0 % |
| Cataluña | +20,6 % | 01 +34,9 % | 12 Seguros +25,5 % |
| Madrid | +19,9 % | 01 +38,6 % | 11 +26,2 % |

La **alimentación** es el grupo que más sube en **todas** las comunidades.

### 10.2 Pregunta 2: poder adquisitivo 2019 → 2025

| Comunidad | Coste salarial 2019 (€/mes) | 2025 | Subida salario | Subida IPC | **Poder adquisitivo** |
|---|---|---|---|---|---|
| Balears, Illes | 1.873 | 2.396 | +28,0 % | +22,8 % | **+4,2 %** |
| Madrid | 2.343 | 2.903 | +23,9 % | +19,9 % | **+3,3 %** |
| Rioja, La | 1.773 | 2.207 | +24,5 % | +21,6 % | **+2,3 %** |
| Cataluña | 2.098 | 2.554 | +21,7 % | +20,6 % | **+1,0 %** |
| Comunitat Valenciana | 1.730 | 2.120 | +22,6 % | +22,2 % | **+0,3 %** |
| **Nacional** | 1.955 | 2.377 | +21,6 % | +21,7 % | **−0,1 %** |
| Andalucía | 1.705 | 2.078 | +21,9 % | +22,6 % | −0,6 % |
| Extremadura | 1.598 | 1.938 | +21,3 % | +22,5 % | −1,0 % |
| Castilla y León | 1.751 | 2.126 | +21,5 % | +22,7 % | −1,0 % |
| Murcia | 1.697 | 2.039 | +20,2 % | +21,5 % | −1,1 % |
| Castilla - La Mancha | 1.701 | 2.077 | +22,1 % | +23,7 % | −1,2 % |
| Navarra | 2.122 | 2.542 | +19,8 % | +22,0 % | −1,8 % |
| Aragón | 1.884 | 2.242 | +19,0 % | +22,0 % | −2,5 % |
| Canarias | 1.644 | 1.939 | +18,0 % | +21,3 % | −2,8 % |
| Galicia | 1.762 | 2.097 | +19,0 % | +22,8 % | −3,1 % |
| País Vasco | 2.290 | 2.669 | +16,5 % | +22,3 % | −4,7 % |
| Asturias | 2.008 | 2.256 | +12,4 % | +21,5 % | **−7,5 %** |
| Cantabria | 1.882 | 2.105 | +11,9 % | +21,6 % | **−8,0 %** |

**Observaciones:**
- Con base 2019, Baleares pasa a ganar poder adquisitivo sin el efecto COVID de 2021.
- **Asturias y Cantabria** pierden mucho más que el resto. Hay que revisarlo antes de darlo por bueno: puede deberse a un cambio en la composición del empleo o a un año concreto atípico. Es un candidato para la tarea de valores atípicos.

### 10.3 Pregunta 3: sobrecoste del hogar 2019 → 2025

Gasto medio por hogar de 2019 (EPF) multiplicado por la subida de precio de cada grupo (IPC):

| Comunidad | Gasto 2019 (€/año) | **Sobrecoste** (€/año) | % del gasto | 1.º grupo | 2.º grupo | 3.º grupo |
|---|---|---|---|---|---|---|
| Navarra | 33.910 | **7.479** | 22,1 % | 04 Vivienda 33 % | 01 Alimentos 26 % | 11 Restaurantes 12 % |
| País Vasco | 34.423 | 7.338 | 21,3 % | 04: 34 % | 01: 26 % | 11: 13 % |
| Balears, Illes | 33.126 | 7.149 | 21,6 % | 04: 31 % | 01: 23 % | 07 Transporte 14 % |
| Madrid | 35.798 | 6.690 | 18,7 % | 04: 32 % | 01: 25 % | 11: 15 % |
| Aragón | 30.716 | 6.639 | 21,6 % | 04: 34 % | 01: 27 % | 11: 13 % |
| Cataluña | 32.916 | 6.416 | 19,5 % | 04: 32 % | 01: 25 % | 07: 11 % |
| Comunitat Valenciana | 29.444 | 6.361 | 21,6 % | 04: 32 % | 01: 25 % | 11: 13 % |
| **Nacional** | 30.243 | **6.251** | 20,7 % | 04: 32 % | 01: 26 % | 11: 13 % |
| Rioja, La | 29.149 | 6.042 | 20,7 % | 04: 31 % | 01: 25 % | 11: 14 % |
| Castilla - La Mancha | 26.552 | 5.969 | 22,5 % | 04: 34 % | 01: 26 % | 11: 12 % |
| Cantabria | 29.521 | 5.963 | 20,2 % | 04: 32 % | 01: 27 % | 11: 13 % |
| Murcia | 29.746 | 5.921 | 19,9 % | **01: 29 %** | 04: 26 % | 11: 13 % |
| Andalucía | 27.533 | 5.911 | 21,5 % | 04: 32 % | 01: 27 % | 11: 13 % |
| Galicia | 26.846 | 5.906 | 22,0 % | 04: 32 % | 01: 27 % | 11: 12 % |
| Asturias | 27.367 | 5.898 | 21,6 % | 04: 33 % | 01: 27 % | 11: 13 % |
| Castilla y León | 27.234 | 5.871 | 21,6 % | 04: 33 % | 01: 28 % | 11: 13 % |
| Canarias | 25.390 | 5.215 | 20,5 % | **01: 31 %** | 04: 28 % | 07: 15 % |
| Extremadura | 23.182 | 5.003 | 21,6 % | 04: 37 % | 01: 28 % | 11: 11 % |

Ceuta y Melilla no se pueden calcular: les faltan grupos en la EPF de 2019.

**Observaciones:**
- **El % del gasto se parece mucho al IPC general** de cada comunidad (Madrid: 18,7 % frente a 19,9 %; nacional: 20,7 % frente a 21,7 %). Confirma lo dicho en el apartado 2.4: lo que aporta la pregunta 3 son **los euros y el reparto por grupos**, no el porcentaje.
- La **vivienda** sale como primer grupo en casi todas, pero su contribución está **inflada por el alquiler imputado** (en la EPF nacional de 2019 la vivienda es el 31,3 % del gasto). Hay que tratarlo o explicarlo.

---

## 11. Calidad de los datos y tareas obligatorias del apartado 4

Cada tarea obligatoria del apartado 4 tiene al menos un caso real en las fuentes seleccionadas:

| Tarea | Caso en los datos | Fuente |
|---|---|---|
| Conectar con diferentes fuentes | CSV (descarga masiva del INE), API JSON (INE Tempus), SPARQL (Wikidata), GeoJSON (GISCO) | Todas |
| Fusionar varias fuentes | IPC + ETCL + EPF por territorio, grupo y año, a través de las dimensiones conformadas | IPC, ETCL, EPF |
| Seleccionar campos, filtrar, ordenar | Filtrar `Tipo de dato = Índice` / `Dato base`; seleccionar componentes de la ETCL; filtrar comunidades en Wikidata | Todas |
| **Corregir errores** | Canarias con NUTS `ES7`; espacio final en `Comunitat Valenciana ` (GISCO); nombres distintos de los grupos 02 y 10; nombre larguísimo del sector total; nombres de territorio en cuatro formatos | Wikidata, GISCO, EPF, ETCL |
| **Gestionar valores que faltan** | 84 `.` de Ceuta y Melilla en la EPF (dato base); 7.280 vacíos y 243 `.` en variaciones de la EPF; Ceuta y Melilla ausentes en la ETCL; Castilla y León sin capital | EPF, ETCL, Wikidata |
| **Eliminar o minimizar redundancia** | Las variaciones del IPC y de la EPF se recalculan a partir del dato base; provincias y duplicados en Wikidata (Canarias, Guadalajara); `Índice general` de la EPF = suma de los 13 grupos; el CSV y la API de la EPF contienen lo mismo | IPC, EPF, Wikidata |
| **Crear características** | Separar código y nombre (*splitting*); separar coordenadas; variación anual; poder adquisitivo; sobrecoste por hogar; contribución de cada grupo | Todas |
| **Codificar categóricas** (One-Hot) | Sector de la ETCL (4 valores) o grupo de gasto | ETCL, IPC |
| **Discretizar** (Binning) | Inflación por comunidad en baja / media / alta; poder adquisitivo en gana / se mantiene / pierde; etapas del tiempo | IPC, resultados |
| **Enriquecer** | Wikidata, GISCO (sección 8) | Wikidata, GISCO |
| **Detectar y tratar atípicos** | Baleares 2021T1 (1.639 € frente a 1.795 € en 2020 y 1.823 € en 2022); Asturias y Cantabria en poder adquisitivo; estacionalidad de las pagas extra; máximo del IPC en 2022M07 | ETCL, IPC |
| **Validar** | Recalcular las variaciones del IPC y compararlas con las publicadas; coste laboral = salarial + otros (diferencia 0,00); la distribución de la EPF suma ≈ 100; los 19 NUTS existen en GISCO | IPC, ETCL, EPF, GISCO |
| **Formatos** | Coma decimal y punto de miles; BOM; cuatro formatos de periodo; JSON anidado de la API; coordenadas WKT | Todas |
| Flujo de trabajo (job) | Orden de carga: dimensiones (tiempo, grupo, sector, territorio + Wikidata) → hechos (precios, coste laboral, gasto) → validaciones | — |

---

## 12. Decisiones abiertas

| Decisión | Opciones | Recomendación provisional |
|---|---|---|
| Ceuta y Melilla | Excluir o mantener con huecos | Excluir de las preguntas 2 y 3 (no hay ETCL y la EPF está incompleta); mantener en la 1 |
| Año de referencia | 2016 (inicio EPF), 2019 (último pre-COVID), 2021 | **2019**; 2021 está distorsionado por el COVID |
| Estructura de `dim_tiempo` | Una dimensión con `nivel` o tres dimensiones | Una con `nivel` (sección 5.3) |
| Alquiler imputado | Buscar una tabla de la EPF con desglose o explicarlo | Comprobar si existe desglose; si no, explicarlo en la memoria |
| Medida de salario | Coste salarial total u ordinario | Total, con medias anuales |
| Entidad de Baleares en Wikidata | `Q107356467` u otra | Comprobar en Wikidata |
| Herramienta del mapa | Con polígonos propios (GISCO) o con mapas integrados | Decidir en el apartado 6 |
| Etiqueta de periodo | Incluirla o no | Incluirla: es barata y ayuda a interpretar |
| Asturias y Cantabria | Revisar la caída del poder adquisitivo | Analizar en la tarea de atípicos |

---

## 13. Reproducibilidad, licencias y enlaces

### 13.1 Descarga

- `python3 scripts/descargar_datos.py` descarga las 6 piezas de `data/raw/`. No vuelve a descargar lo que ya existe y al final comprueba que esté todo y que los JSON sean válidos.
- El script anterior, con todas las fuentes, está en `datos/archivo/scripts/descargar_datos.py`.
- `scripts/perfilar_datos.py` todavía busca el fichero del MIVAU, que está archivado; hay que adaptarlo si se quiere seguir usando.

### 13.2 Licencias

| Fuente | Condiciones | Estado |
|---|---|---|
| INE | Reutilización permitida citando la fuente | Según el análisis anterior; confirmar en el aviso legal del INE |
| Wikidata | CC0 (dominio público) | Confirmado por la política de Wikidata |
| GISCO | Condiciones de descarga específicas (enlazadas desde la página de distribución) | **Por leer y citar** |

Todo debe figurar en el README del repositorio (apartado 8).

### 13.3 Enlaces

- API del INE (Tempus): https://servicios.ine.es/wstempus/js/ES/OPERACIONES_DISPONIBLES?geo=1
- Documentación de la API del INE: https://ine.es/dyngs/DAB/index.htm?cid=1100
- Descarga masiva de tablas del INE en CSV: `https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/{tabla}.csv`
- Distribución de NUTS en GISCO: https://gisco-services.ec.europa.eu/distribution/v2/nuts/
- Servicio de consultas de Wikidata: https://query.wikidata.org/
