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
