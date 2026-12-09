# Análisis del coste de la vida por comunidad autónoma

Práctica de Adquisición y Preparación de Datos (curso 2026-27). Grupo: Unai, Álvaro, Darío y María.

Preguntas:

1. ¿Qué grupos de gasto han subido más de precio en cada comunidad?
2. ¿Ha ganado o perdido poder adquisitivo el trabajador medio de cada comunidad?
3. ¿Cuántos euros más al año le cuesta a un hogar medio mantener su consumo, y qué grupos de gasto lo explican?

## Estructura

| Ruta | Contenido |
|---|---|
| `data/raw/` | Fuentes tal como se descargan (INE, Wikidata, GISCO). Ver `data/README.md` |
| `data/processed/` | Tablas del almacén en CSV y validaciones, generadas por Pentaho |
| `etl/python/` | Descarga y perfilado de las fuentes |
| `etl/pentaho/` | ETL: `etl_completo.kjb` y cuatro transformaciones |
| `warehouse/` | MySQL 8.4 en Docker y `sql/crear_almacen.sql` |
| `visualizations/` | Visualizaciones |

## Uso

Desde la raíz del repo:

```bash
python3 etl/python/descargar_datos.py                    # descarga las fuentes que falten
(cd warehouse && docker compose up -d)                   # MySQL (necesita warehouse/.env)
kitchen.sh -file="$(pwd)/etl/pentaho/etl_completo.kjb"   # ETL: CSV en data/processed y carga en MySQL
```

Para la carga en MySQL, Pentaho necesita el driver `mysql-connector-j` en `data-integration/lib/` y las variables `APD_DB_HOST`, `APD_DB_PORT`, `APD_DB_NAME`, `APD_DB_USER` y `APD_DB_PASSWORD` en `~/.kettle/kettle.properties`.

## Referencias

- INE. Índice de Precios de Consumo, base 2025 (tabla 76136). https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/76136.csv
- INE. Encuesta Trimestral de Coste Laboral (tabla 6061). https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/6061.csv
- INE. Encuesta de Presupuestos Familiares (tabla 73991). https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/73991.csv
- INE. API Tempus. https://ine.es/dyngs/DAB/index.htm?cid=1100
- Wikidata Query Service (SPARQL). https://query.wikidata.org/
- Eurostat GISCO, regiones NUTS 2024. https://gisco-services.ec.europa.eu/distribution/v2/nuts/

## Licencia

MIT. Ver `LICENSE`.
