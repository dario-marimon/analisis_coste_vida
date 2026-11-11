"""Perfil rápido de las fuentes definitivas descargadas en data/raw/.

Uso: python3 etl/python/perfilar_datos.py > data/processed/perfil_raw.txt   (desde la raíz del repo)

Hace una "radiografía" de cada fuente antes de diseñar el ETL:
    CSV del INE    filas, columnas, valores distintos por columna, rango de
                   periodos y valores vacíos o no numéricos en la columna de valor.
    API del INE    número de series, variables de los metadatos y años.
    Wikidata       resultados, cuántos son comunidades (NUTS de 4 caracteres),
                   duplicados y campos vacíos.
    GISCO          regiones totales y de España, códigos NUTS y nombres.

Las fuentes descartadas (MIVAU, carburantes, IPCA de Eurostat...) no están en el repo y no se
perfilan aquí. Detalle de cada fuente en docs/analisis_fuentes.md.
"""
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

RAW = Path(__file__).resolve().parents[2] / "data" / "raw"
MAX_MOSTRAR = 25


def a_numero(txt):
    """Formato del INE: punto de miles y coma decimal."""
    txt = txt.strip()
    if not txt:
        return None
    try:
        return float(txt.replace(".", "").replace(",", "."))
    except ValueError:
        return None


def muestra(valores):
    vals = list(valores)
    return f"{vals[:MAX_MOSTRAR]}{' ...' if len(vals) > MAX_MOSTRAR else ''}"


def cabecera(ruta):
    print(f"\n=== {ruta.relative_to(RAW)}")


def perfil_csv(ruta, sep=";", col_valor=None):
    """CSV del INE en formato largo: un valor por fila en la última columna."""
    with open(ruta, encoding="utf-8-sig", newline="") as f:
        filas = list(csv.reader(f, delimiter=sep))
    cab, datos = filas[0], filas[1:]
    col_valor = len(cab) - 1 if col_valor is None else col_valor
    cabecera(ruta)
    print(f"filas: {len(datos)}  columnas: {cab}")
    for i, c in enumerate(cab):
        if i == col_valor:
            continue
        vals = Counter(r[i] for r in datos if len(r) > i)
        print(f"  [{c}] {len(vals)} distintos: {muestra(vals)}")
        if re.search(r"periodo|año", c, re.I):
            print(f"     min={min(vals)}  max={max(vals)}")
    raros = Counter(r[col_valor] for r in datos if a_numero(r[col_valor]) is None)
    print(f"  valor: {len(datos) - sum(raros.values())} numéricos, "
          f"no numéricos/vacíos: {dict(raros.most_common(5))}")


def perfil_ine_api(ruta):
    """JSON de la API Tempus del INE: lista de series con MetaData y Data."""
    series = json.loads(ruta.read_text(encoding="utf-8"))
    cabecera(ruta)
    print(f"series: {len(series)}")
    variables = {}
    for s in series:
        for m in s.get("MetaData", []):
            variables.setdefault(m["T3_Variable"], Counter())[m["Nombre"]] += 1
    for var, vals in variables.items():
        print(f"  [{var}] {len(vals)} distintos: {muestra(vals)}")
    anios = Counter(d.get("Anyo") for s in series for d in s.get("Data", []))
    vacios = sum(1 for s in series for d in s.get("Data", []) if d.get("Valor") is None)
    print(f"  años: min={min(anios)}  max={max(anios)}  "
          f"datos: {sum(anios.values())}  sin valor: {vacios}")
    print(f"  unidades: {dict(Counter(s.get('T3_Unidad') for s in series))}")


def perfil_wikidata(ruta):
    """Resultado SPARQL: head.vars + results.bindings."""
    d = json.loads(ruta.read_text(encoding="utf-8"))
    filas = d["results"]["bindings"]
    variables = d["head"]["vars"]
    cabecera(ruta)
    print(f"resultados: {len(filas)}  variables: {variables}")
    for v in variables:
        vacios = sum(1 for f in filas if v not in f)
        print(f"  [{v}] vacíos: {vacios}")
    nuts = Counter(len(f.get("nuts", {}).get("value", "")) for f in filas)
    print(f"  longitud del código NUTS (4 = comunidad, 5 = provincia): {dict(sorted(nuts.items()))}")
    ccaa = [f for f in filas if len(f.get("nuts", {}).get("value", "")) in (3, 4)]
    print(f"  posibles comunidades (NUTS de 3 o 4 caracteres): {len(ccaa)}")
    for f in sorted(ccaa, key=lambda f: f["nuts"]["value"]):
        print(f"     {f['nuts']['value']:5} {f['iso']['value']:6} "
              f"{f['ccaa']['value'].rsplit('/', 1)[-1]:11} {f.get('ccaaLabel', {}).get('value', '')}")
    entidades = Counter(f["ccaa"]["value"] for f in filas)
    duplicadas = {k.rsplit("/", 1)[-1]: n for k, n in entidades.items() if n > 1}
    print(f"  entidades repetidas: {duplicadas}")


def perfil_gisco(ruta):
    """GeoJSON de GISCO: FeatureCollection con una Feature por región NUTS."""
    d = json.loads(ruta.read_text(encoding="utf-8"))
    regiones = d["features"]
    cabecera(ruta)
    print(f"tipo: {d['type']}  regiones: {len(regiones)}")
    print(f"  propiedades: {list(regiones[0]['properties'])}")
    print(f"  niveles NUTS: {dict(Counter(r['properties']['LEVL_CODE'] for r in regiones))}")
    print(f"  geometrías: {dict(Counter(r['geometry']['type'] for r in regiones))}")
    es = sorted((r for r in regiones if r["properties"]["CNTR_CODE"] == "ES"),
                key=lambda r: r["properties"]["NUTS_ID"])
    print(f"  regiones de España: {len(es)}")
    for r in es:
        p = r["properties"]
        aviso = "  <- espacios sobrantes" if p["NUTS_NAME"] != p["NUTS_NAME"].strip() else ""
        print(f"     {p['NUTS_ID']}  {p['NUTS_NAME']!r}{aviso}")


if __name__ == "__main__":
    for ruta in sorted((RAW / "ine").glob("*.csv")):
        perfil_csv(ruta)
    for ruta in sorted((RAW / "ine_api").glob("*.json")):
        perfil_ine_api(ruta)
    perfil_wikidata(RAW / "wikidata" / "ccaa.json")
    for ruta in sorted((RAW / "gisco").glob("*.geojson")):
        perfil_gisco(ruta)
    sys.stdout.flush()
