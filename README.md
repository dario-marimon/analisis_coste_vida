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
| `data/processed/` | Salidas intermedias |
| `etl/python/` | `descargar_datos.py` (descarga las fuentes) y `perfilar_datos.py` (perfil de cada fuente) |
| `etl/pentaho/` | Transformaciones y jobs de Pentaho |
| `warehouse/` | MySQL 8.4 en Docker (`docker-compose.yml`) y `sql/crear_almacen.sql` |
| `docs/` | `enunciado.md`, `propuesta_coste_de_la_vida.md` (propuesta inicial), `fase1_definicion.md` (apartado 1), `analisis_fuentes.md` (fuentes, diseño y decisiones) y `diagramas/` (diseño conceptual, lógico y físico del almacén) |
| `visualizations/` | Visualizaciones |

## Uso

Desde la raíz del repo:

```bash
python3 etl/python/descargar_datos.py      # solo descarga lo que falte
python3 etl/python/perfilar_datos.py > data/processed/perfil_raw.txt

cd warehouse
cp .env.example .env                       # y cambiar las claves
docker compose up -d                       # la primera vez crea las 7 tablas solo
```

Para volver a crear las tablas (vacías) a mano:

```bash
docker exec -i apd-mysql sh -c 'mysql -u root -p"$MYSQL_ROOT_PASSWORD" apd_coste_vida' < sql/crear_almacen.sql
```
