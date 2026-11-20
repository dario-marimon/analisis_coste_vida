"""Genera las tripletas schema.org del proyecto (apartado 5) a partir del almacén en CSV.

Convierte territorio, grupos de gasto, sectores, la EPF (3 medidas) y la ETCL (trimestral)
y escribe data/rdf/coste_vida.ttl. El diseño y su justificación están en CONSIDERACIONES.md.

Uso (desde la raíz del repo):
    .venv/bin/python etl/python/generar_tripletas.py
"""

import csv
from decimal import Decimal
from pathlib import Path

from rdflib import BNode, Graph, Literal, Namespace, URIRef
from rdflib.namespace import RDF, XSD

RAIZ = Path(__file__).resolve().parents[2]
DIR_PROCESSED = RAIZ / "data" / "processed"
SALIDA = RAIZ / "data" / "rdf" / "coste_vida.ttl"

SCHEMA = Namespace("https://schema.org/")
WD = Namespace("http://www.wikidata.org/entity/")
ID = Namespace("https://github.com/dariomarimonn/analisis_coste_vida/id/")

QID_ESPANA = "Q29"
URL_INE = "https://www.ine.es"

# Variables medidas: clave -> (nombre, descripción, tipo estadístico, unidad UN/CEFACT, fuente)
VARIABLES = {
    "gasto_medio_hogar": ("Gasto medio por hogar",
                          "Gasto anual medio por hogar en euros corrientes (EPF).",
                          "media", "EUR", "epf"),
    "gasto_medio_persona": ("Gasto medio por persona",
                            "Gasto anual medio por persona en euros corrientes (EPF).",
                            "media", "EUR", "epf"),
    "pct_gasto": ("Porcentaje sobre el gasto total",
                  "Peso del grupo de gasto sobre el gasto total del hogar, en porcentaje (EPF).",
                  "proporción", "P1", "epf"),
    "coste_salarial_total": ("Coste salarial total por trabajador y mes",
                             "Coste salarial total (sueldo bruto) por trabajador y mes, "
                             "en euros (ETCL).",
                             "media", "EUR", "etcl"),
}

DATASETS = {
    "epf": {
        "nombre": "Encuesta de Presupuestos Familiares (EPF). Gasto por grupos y comunidad autónoma",
        "descripcion": "Gasto medio por hogar y por persona y porcentaje sobre el gasto total, "
                       "por grupo de gasto ECOICOP y comunidad autónoma. Anual. Tabla 73991 del INE.",
        "url": "https://www.ine.es/jaxiT3/Tabla.htm?t=73991",
        "cobertura": "2016/2025",
        "tecnica": "Encuesta de Presupuestos Familiares (INE)",
    },
    "etcl": {
        "nombre": "Encuesta Trimestral de Coste Laboral (ETCL). Coste por trabajador y comunidad autónoma",
        "descripcion": "Coste salarial total por trabajador y mes, por sector de actividad y "
                       "comunidad autónoma. Trimestral. Tabla 6061 del INE.",
        "url": "https://www.ine.es/jaxiT3/Tabla.htm?t=6061",
        "cobertura": "2008-01-01/2026-06-30",
        "tecnica": "Encuesta Trimestral de Coste Laboral (INE)",
    },
}

INICIO_TRIMESTRE = {"1": "01-01", "2": "04-01", "3": "07-01", "4": "10-01"}


def leer_csv(nombre):
    with open(DIR_PROCESSED / nombre, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def decimal(texto):
    return Literal(Decimal(texto), datatype=XSD.decimal)


def propiedad_valor(g, sujeto, propiedad, property_id, valor, nombre=None, unidad=None):
    """Añade un schema:PropertyValue (nodo en blanco) colgado de `sujeto`."""
    nodo = BNode()
    g.add((sujeto, propiedad, nodo))
    g.add((nodo, RDF.type, SCHEMA.PropertyValue))
    g.add((nodo, SCHEMA.propertyID, Literal(property_id)))
    if nombre:
        g.add((nodo, SCHEMA.name, Literal(nombre, lang="es")))
    g.add((nodo, SCHEMA.value, valor))
    if unidad:
        g.add((nodo, SCHEMA.unitCode, Literal(unidad)))


def anadir_ine(g):
    ine = ID["organizacion/ine"]
    g.add((ine, RDF.type, SCHEMA.GovernmentOrganization))
    g.add((ine, SCHEMA.name, Literal("Instituto Nacional de Estadística", lang="es")))
    g.add((ine, SCHEMA.url, URIRef(URL_INE)))
    return ine


def anadir_territorios(g):
    """dim_territorio -> Country (España) + AdministrativeArea. Devuelve id_territorio -> URI."""
    uris = {}
    espana = ID["territorio/ES"]
    for fila in leer_csv("dim_territorio.csv"):
        if fila["nivel"] == "Nacional":
            uri = espana
            g.add((uri, RDF.type, SCHEMA.Country))
            g.add((uri, SCHEMA.name, Literal("España", lang="es")))
            g.add((uri, SCHEMA.identifier, Literal("ES")))
            g.add((uri, SCHEMA.sameAs, WD[QID_ESPANA]))
        else:
            uri = ID[f"territorio/{fila['cod_iso']}"]
            g.add((uri, RDF.type, SCHEMA.AdministrativeArea))
            g.add((uri, SCHEMA.name, Literal(fila["nombre"], lang="es")))
            propiedad_valor(g, uri, SCHEMA.identifier, "INE", Literal(fila["cod_ine"]))
            propiedad_valor(g, uri, SCHEMA.identifier, "ISO 3166-2", Literal(fila["cod_iso"]))
            propiedad_valor(g, uri, SCHEMA.identifier, "NUTS 2024", Literal(fila["cod_nuts"]))
            g.add((uri, SCHEMA.sameAs, WD[fila["qid_wikidata"]]))
            g.add((uri, SCHEMA.containedInPlace, espana))

            geo = BNode()
            g.add((uri, SCHEMA.geo, geo))
            g.add((geo, RDF.type, SCHEMA.GeoCoordinates))
            g.add((geo, SCHEMA.latitude, decimal(fila["lat"])))
            g.add((geo, SCHEMA.longitude, decimal(fila["lon"])))

            # Castilla y León no tiene capital fijada por su Estatuto: se omite.
            if fila["capital"]:
                propiedad_valor(g, uri, SCHEMA.additionalProperty, "wdt:P36",
                                Literal(fila["capital"], lang="es"), nombre="capital")
            propiedad_valor(g, uri, SCHEMA.additionalProperty, "wdt:P2046",
                            decimal(fila["superficie"]), nombre="superficie", unidad="KMK")
        uris[fila["id_territorio"]] = uri
    return uris


def anadir_conjunto_terminos(g, csv_nombre, clave, nombre_conjunto, descripcion,
                             col_id, col_cod, col_nombre):
    """Una dimensión de códigos -> DefinedTermSet + DefinedTerm. Devuelve id -> URI."""
    conjunto = ID[clave]
    g.add((conjunto, RDF.type, SCHEMA.DefinedTermSet))
    g.add((conjunto, SCHEMA.name, Literal(nombre_conjunto)))
    g.add((conjunto, SCHEMA.description, Literal(descripcion, lang="es")))
    uris = {}
    for fila in leer_csv(csv_nombre):
        termino = ID[f"{clave}/{fila[col_cod]}"]
        g.add((termino, RDF.type, SCHEMA.DefinedTerm))
        g.add((termino, SCHEMA.termCode, Literal(fila[col_cod])))
        g.add((termino, SCHEMA.name, Literal(fila[col_nombre], lang="es")))
        g.add((termino, SCHEMA.inDefinedTermSet, conjunto))
        g.add((conjunto, SCHEMA.hasDefinedTerm, termino))
        uris[fila[col_id]] = termino
    return uris


def anadir_variables_y_datasets(g, ine, espana):
    """StatisticalVariable (4) y Dataset (2). Devuelve clave -> URI de la variable."""
    variables = {}
    for clave, (nombre, descripcion, tipo, _, fuente) in VARIABLES.items():
        uri = ID[f"variable/{clave}"]
        g.add((uri, RDF.type, SCHEMA.StatisticalVariable))
        g.add((uri, SCHEMA.name, Literal(nombre, lang="es")))
        g.add((uri, SCHEMA.description, Literal(descripcion, lang="es")))
        g.add((uri, SCHEMA.statType, Literal(tipo, lang="es")))
        g.add((uri, SCHEMA.measurementTechnique, Literal(DATASETS[fuente]["tecnica"], lang="es")))
        variables[clave] = uri

    for clave, d in DATASETS.items():
        uri = ID[f"dataset/{clave}"]
        g.add((uri, RDF.type, SCHEMA.Dataset))
        g.add((uri, SCHEMA.name, Literal(d["nombre"], lang="es")))
        g.add((uri, SCHEMA.description, Literal(d["descripcion"], lang="es")))
        g.add((uri, SCHEMA.url, URIRef(d["url"])))
        g.add((uri, SCHEMA.creator, ine))
        g.add((uri, SCHEMA.temporalCoverage, Literal(d["cobertura"])))
        g.add((uri, SCHEMA.spatialCoverage, espana))
        for var, (*_, fuente) in VARIABLES.items():
            if fuente == clave:
                g.add((uri, SCHEMA.variableMeasured, variables[var]))
    return variables


def anadir_observacion(g, uri, lugar, variable, referencia, fecha, periodo, valor, unidad):
    g.add((uri, RDF.type, SCHEMA.Observation))
    g.add((uri, SCHEMA.observationAbout, lugar))
    g.add((uri, SCHEMA.variableMeasured, variable))
    g.add((uri, SCHEMA.valueReference, referencia))
    g.add((uri, SCHEMA.observationDate, Literal(fecha, datatype=XSD.date)))
    g.add((uri, SCHEMA.observationPeriod, Literal(periodo)))
    g.add((uri, SCHEMA.value, decimal(valor)))
    g.add((uri, SCHEMA.unitCode, Literal(unidad)))


def codigo_territorio(uri):
    return str(uri).rsplit("/", 1)[-1]


def anadir_epf(g, territorios, grupos, variables):
    n = 0
    for fila in leer_csv("hecho_gasto_hogares.csv"):
        anio = fila["id_tiempo"]
        lugar = territorios[fila["id_territorio"]]
        grupo = grupos[fila["id_grupo"]]
        for medida in ("gasto_medio_hogar", "gasto_medio_persona", "pct_gasto"):
            if not fila[medida]:
                continue
            uri = ID[f"observacion/epf/{anio}/{codigo_territorio(lugar)}/"
                     f"{codigo_territorio(grupo)}/{medida}"]
            anadir_observacion(g, uri, lugar, variables[medida], grupo, f"{anio}-01-01", "P1Y",
                               fila[medida], VARIABLES[medida][3])
            n += 1
    return n


def anadir_etcl(g, territorios, sectores, variables):
    n = 0
    for fila in leer_csv("hecho_coste_laboral.csv"):
        if not fila["coste_salarial_total"]:
            continue
        anio, trimestre = fila["id_tiempo"][:4], fila["id_tiempo"][4]
        lugar = territorios[fila["id_territorio"]]
        sector = sectores[fila["id_sector"]]
        uri = ID[f"observacion/etcl/{anio}T{trimestre}/{codigo_territorio(lugar)}/"
                 f"{codigo_territorio(sector)}"]
        anadir_observacion(g, uri, lugar, variables["coste_salarial_total"], sector,
                           f"{anio}-{INICIO_TRIMESTRE[trimestre]}", "P3M",
                           fila["coste_salarial_total"], "EUR")
        n += 1
    return n


def main():
    g = Graph()
    g.bind("schema", SCHEMA)
    g.bind("wd", WD)
    g.bind("xsd", XSD)
    g.bind("id", ID)

    ine = anadir_ine(g)
    territorios = anadir_territorios(g)
    grupos = anadir_conjunto_terminos(
        g, "dim_grupo_gasto.csv", "ecoicop", "ECOICOP",
        "Clasificación europea del consumo individual por finalidad (ECOICOP), grupos como los "
        "publica el INE. El código 00 (total) no es de la clasificación: se añade para el "
        "índice general y el gasto total.",
        "id_grupo", "cod_grupo", "nombre_grupo")
    sectores = anadir_conjunto_terminos(
        g, "dim_sector.csv", "sector", "Sectores CNAE-2009 de la ETCL",
        "Agrupaciones de secciones de la CNAE-2009 que usa la ETCL: B-S (total), "
        "B-E (industria), F (construcción) y G-S (servicios).",
        "id_sector", "cod_sector", "nombre_sector")
    variables = anadir_variables_y_datasets(g, ine, territorios["1"])

    n_epf = anadir_epf(g, territorios, grupos, variables)
    n_etcl = anadir_etcl(g, territorios, sectores, variables)

    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    g.serialize(SALIDA, format="turtle", encoding="utf-8")

    print(f"Observaciones EPF:  {n_epf}")
    print(f"Observaciones ETCL: {n_etcl}")
    print(f"Tripletas: {len(g)}")
    print(f"Escrito en {SALIDA.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
