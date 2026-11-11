"""Descarga las fuentes definitivas del proyecto de coste de la vida por comunidad autónoma.

Uso: python3 etl/python/descargar_datos.py   (desde la raíz del repo)

Guarda cada fichero en data/raw/<fuente>/ tal como lo sirve el origen, sin
modificarlo: la limpieza se hace después, en el ETL de Pentaho. Si un fichero ya
existe no se vuelve a descargar (borrarlo para forzar la descarga).

Fuentes (detalle en docs/analisis_fuentes.md):
    INE       IPC 76136, ETCL 6061 y EPF 73991 (CSV) + EPF 73991 por la API JSON
    Wikidata  comunidades autónomas: identificador, ISO, NUTS, capital, superficie,
              coordenadas (SPARQL)
    GISCO     polígonos de las regiones NUTS 2 (GeoJSON)

Las fuentes descartadas no están en el repo.
"""
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2] / "data" / "raw"
UA = {"User-Agent": "apm-practica-coste-vida/0.2"}

# INE: id de tabla -> nombre del fichero. Se descargan en CSV (fichero completo de la tabla).
TABLAS_INE = {
    76136: "ipc_b2025_indices_ccaa_grupos_mensual",   # hecho_precios
    6061: "etcl_coste_laboral_trabajador_ccaa_trimestral",  # hecho_coste_laboral
    73991: "epf_gasto_ccaa_grupos_anual",             # hecho_gasto_hogares
}
# Tablas que además se piden a la API JSON del INE (vía "servicio web" del apartado 4).
TABLAS_INE_API = [73991]

# Wikidata: entidades con código ISO 3166-2 de España (comunidades y provincias).
# La consulta devuelve también provincias y algún duplicado a propósito: filtrar y
# corregir es parte del ETL (ver analisis_fuentes_v3.md, sección de Wikidata).
SPARQL_CCAA = """
SELECT ?ccaa ?ccaaLabel ?iso ?capital ?capitalLabel ?area ?coord ?nuts WHERE {
  ?ccaa wdt:P300 ?iso .
  FILTER(REGEX(?iso, "^ES-[A-Z]{2}$"))
  OPTIONAL { ?ccaa wdt:P36 ?capital }
  OPTIONAL { ?ccaa wdt:P2046 ?area }
  OPTIONAL { ?ccaa wdt:P625 ?coord }
  OPTIONAL { ?ccaa wdt:P605 ?nuts }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "es". }
}"""

# GISCO: regiones NUTS 2024, nivel 2 (comunidades), escala 1:10 millones, WGS84.
GISCO_BASE = "https://gisco-services.ec.europa.eu/distribution/v2/nuts/geojson"
GISCO_FICHERO = "NUTS_RG_10M_2024_4326_LEVL_2.geojson"

# Lo que debe haber en data/raw/ al terminar (se comprueba al final).
ESPERADOS = (
    [f"ine/{tid}_{nombre}.csv" for tid, nombre in TABLAS_INE.items()]
    + [f"ine_api/{tid}_{TABLAS_INE[tid]}.json" for tid in TABLAS_INE_API]
    + ["wikidata/ccaa.json", f"gisco/{GISCO_FICHERO}"]
)


def bajar(url, destino, timeout=300):
    """Descarga url en destino con tres intentos. No hace nada si destino ya existe."""
    destino = Path(destino)
    if destino.exists():
        print(f"  ya existe {destino.relative_to(RAIZ)}")
        return
    destino.parent.mkdir(parents=True, exist_ok=True)
    for intento in range(3):
        try:
            peticion = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(peticion, timeout=timeout) as r:
                datos = r.read()
            break
        except Exception as e:  # noqa: BLE001
            print(f"  fallo ({e}), reintento {intento + 1}")
            time.sleep(5)
    else:
        print(f"  NO DESCARGADO: {url}", file=sys.stderr)
        return
    destino.write_bytes(datos)
    print(f"  {destino.relative_to(RAIZ)} ({len(datos) / 1e6:.1f} MB)")


def ine():
    print("INE")
    for tid, nombre in TABLAS_INE.items():
        bajar(f"https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/{tid}.csv?nocab=1",
              RAIZ / "ine" / f"{tid}_{nombre}.csv")
    for tid in TABLAS_INE_API:
        bajar(f"https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/{tid}?nult=999&tip=AM",
              RAIZ / "ine_api" / f"{tid}_{TABLAS_INE[tid]}.json")


def wikidata():
    print("Wikidata")
    url = "https://query.wikidata.org/sparql?" + urllib.parse.urlencode(
        {"query": SPARQL_CCAA, "format": "json"})
    bajar(url, RAIZ / "wikidata" / "ccaa.json")


def gisco():
    print("GISCO")
    bajar(f"{GISCO_BASE}/{GISCO_FICHERO}", RAIZ / "gisco" / GISCO_FICHERO)


def comprobar():
    """Avisa si falta algún fichero o si un JSON no se puede leer."""
    print("Comprobación")
    ok = True
    for rel in ESPERADOS:
        ruta = RAIZ / rel
        if not ruta.exists():
            print(f"  FALTA {rel}", file=sys.stderr)
            ok = False
            continue
        if ruta.suffix in (".json", ".geojson"):
            try:
                json.loads(ruta.read_text(encoding="utf-8"))
            except ValueError as e:
                print(f"  JSON NO VÁLIDO {rel}: {e}", file=sys.stderr)
                ok = False
    print("  todo correcto" if ok else "  hay problemas (ver arriba)")
    return ok


if __name__ == "__main__":
    for paso in (ine, wikidata, gisco):
        paso()
    sys.exit(0 if comprobar() else 1)
