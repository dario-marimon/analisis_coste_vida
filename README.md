# Coste de la vida y poder adquisitivo por comunidad autónoma

Práctica de Adquisición y Preparación de Datos (Universidad de Alicante, curso 2026-27). Cruzamos tres encuestas del INE (precios, salarios y gasto de los hogares) en un almacén de datos para analizar el coste de la vida de cada comunidad entre 2019 y 2025.

## Preguntas y resultados

De 2019 a 2025:

| Pregunta | Resultado |
|---|---|
| 1. ¿Qué grupos de gasto han subido más de precio en cada comunidad? | **Alimentos y bebidas**, el primero en todas: +37,9 % en España (entre +34,9 % y +43,7 % según la comunidad) |
| 2. ¿Ha ganado o perdido poder adquisitivo el trabajador medio de cada comunidad? | En España, empate (−0,1 %). Pero **5 comunidades ganan** (Baleares, +4,2 %) y **12 pierden** (Cantabria, −8,0 %) |
| 3. ¿Cuántos euros más al año le cuesta a un hogar medio mantener su consumo, y qué grupos de gasto lo explican? | **6.251 € más al año.** Un tercio, vivienda y suministros |

Cada respuesta se obtiene con una consulta al almacén, en [`warehouse/sql/`](warehouse/sql/); su resultado está en el `.txt` del mismo nombre.

<table>
  <tr>
    <td width="50%"><img src="visualizations/mapa_3d.gif" alt="Mapa 3D de las comunidades, de 2019 a 2025: la altura es el sobrecoste anual del hogar medio y el color, la variación del poder adquisitivo del salario"></td>
    <td width="50%"><img src="visualizations/evolucion_precios.png" alt="Evolución del IPC por grupo de gasto, con 2019 = 100"></td>
  </tr>
  <tr>
    <td align="center"><a href="visualizations/mapa_3d.html">Mapa 3D</a>: altura, euros de más al año por hogar; color, poder adquisitivo del salario</td>
    <td align="center"><a href="visualizations/evolucion_precios.html">Evolución de precios</a> por grupo de gasto (2019 = 100)</td>
  </tr>
</table>

## Fuentes

| Fuente | Para qué | Granularidad |
|---|---|---|
| INE, IPC base 2025 (tabla 76136) | Precios por grupo de gasto | Mensual, comunidad, 13 grupos |
| INE, Encuesta Trimestral de Coste Laboral (tabla 6061) | Salario medio por trabajador | Trimestral, comunidad, 3 sectores y total |
| INE, Encuesta de Presupuestos Familiares (tabla 73991) | Gasto medio por hogar | Anual, comunidad, 13 grupos |
| Wikidata (SPARQL) | Capital, superficie y coordenadas de cada comunidad | Comunidad |
| Eurostat GISCO, NUTS 2024 | Polígonos del mapa | Comunidad (NUTS-2) |

Detalle de cada fichero en [`data/README.md`](data/README.md).

## Proceso

```
INE, Wikidata, GISCO ──► Pentaho (ETL) ──► CSV + MySQL ──► consultas SQL, tripletas y visualizaciones
```

- **Almacén:** constelación de tres hechos (precios, coste laboral y gasto de los hogares) que comparten las dimensiones de tiempo y territorio. Diagramas conceptual, lógico y físico en [`warehouse/diagramas/`](warehouse/diagramas/).
- **ETL:** un job de Pentaho con cuatro transformaciones: dimensiones y un hecho en cada una. Limpia, enriquece y valida los datos, escribe los CSV y los carga en MySQL.
- **Tripletas:** el almacén publicado con el vocabulario de schema.org (110.045 tripletas), con las comunidades enlazadas a Wikidata. Un segundo script lo comprueba con consultas SPARQL.

<p align="center">
  <img src="warehouse/diagramas/diseno_conceptual.png" width="700" alt="Diseño conceptual del almacén">
</p>

## Estructura

```
data/
├── raw/                    fuentes tal como se descargan (INE, Wikidata, GISCO)
├── processed/              las 7 tablas del almacén en CSV, generadas por Pentaho
│   └── validacion/         resultado de las comprobaciones del ETL
└── rdf/                    tripletas (coste_vida.ttl) y su comprobación
etl/
├── pentaho/                etl_completo.kjb y sus cuatro transformaciones
└── python/                 descarga y perfilado de las fuentes; generación y comprobación de las tripletas
warehouse/
├── docker-compose.yml      MySQL 8.4
├── diagramas/              diseño conceptual, lógico y físico
└── sql/                    creación del almacén y una consulta por pregunta
visualizations/             mapa 3D, evolución de precios y el script que los genera
presentacion/               presentación de la exposición: HTML (con sus dos gráficos interactivos al lado) y PDF
requirements.txt            librerías de Python (tripletas y visualizaciones)
LICENSE                     licencia MIT
```

## Validaciones

En [`data/processed/validacion/`](data/processed/validacion/). Un CSV vacío significa que la comprobación se supera.

| Comprobación | Resultado |
|---|---|
| Coste laboral total = salarial + otros costes | ✔ vacío |
| Variación anual del IPC recalculada = la del INE | ✔ vacío |
| Todas las comunidades tienen polígono en GISCO | ✔ vacío |
| Huecos de la EPF | 21, todos de Ceuta y Melilla |
| Salarios atípicos (±8 % frente al año anterior y al siguiente) | 128, reales; se mantienen |

## Cómo reproducirlo

**Dependencias:** Python 3, Docker y [Pentaho Data Integration](https://pentaho.com/) 10.2 (no incluido en el repositorio).

Desde la raíz del repositorio:

```bash
# 1. Fuentes
python3 etl/python/descargar_datos.py

# 2. MySQL
cp warehouse/.env.example warehouse/.env
(cd warehouse && docker compose up -d)

# 3. ETL (Pentaho)
<ruta de Pentaho>/data-integration/kitchen.sh -file="$(pwd)/etl/pentaho/etl_completo.kjb"

# 4. Tripletas y visualizaciones
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python etl/python/generar_tripletas.py
.venv/bin/python etl/python/comprobar_tripletas.py
.venv/bin/python visualizations/generar_visualizaciones.py
```

Para cargar MySQL, Pentaho necesita el driver `mysql-connector-j` en `data-integration/lib/` y estas variables en `~/.kettle/kettle.properties`: `APD_DB_HOST`, `APD_DB_PORT`, `APD_DB_NAME`, `APD_DB_USER` y `APD_DB_PASSWORD`.

## Autores

- Unai Harvey ([@UnaiHarvey](https://github.com/UnaiHarvey))
- Álvaro López ([@alvarolopez6](https://github.com/alvarolopez6))
- Darío Marimón ([@dario-marimon](https://github.com/dario-marimon))
- María Ripoll ([@mariaripoll4](https://github.com/mariaripoll4))

## Referencias

- INE. Índice de Precios de Consumo, base 2025 (tabla 76136). https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/76136.csv
- INE. Encuesta Trimestral de Coste Laboral (tabla 6061). https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/6061.csv
- INE. Encuesta de Presupuestos Familiares (tabla 73991). https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/73991.csv
- INE. API Tempus. https://ine.es/dyngs/DAB/index.htm?cid=1100
- Wikidata Query Service (SPARQL). https://query.wikidata.org/
- Eurostat GISCO, regiones NUTS 2024. https://gisco-services.ec.europa.eu/distribution/v2/nuts/
- Schema.org. https://schema.org/
- Pentaho Data Integration. https://pentaho.com/
- rdflib. https://rdflib.readthedocs.io/
- Plotly. https://plotly.com/python/
- deck.gl. https://deck.gl/

## Licencia

MIT. Ver [`LICENSE`](LICENSE).
