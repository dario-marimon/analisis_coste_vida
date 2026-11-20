"""Comprueba que las tripletas de data/rdf/coste_vida.ttl son correctas (apartado 5).

1. El Turtle se carga sin errores.
2. Instancias por clase = filas de los CSV de data/processed/.
3. Propiedades usadas y cuántas veces.
4. Que las clases y propiedades existen en schema.org y se usan en su dominio
   (descarga la definición oficial de schema.org; si no hay red, se salta).
5. Que todas las comunidades y España enlazan con Wikidata.
6. Que ninguna observación está incompleta.
7. Que la suma de los valores de cada variable coincide con la de los CSV.
8. Una consulta de ejemplo.

Uso (desde la raíz del repo):
    .venv/bin/python etl/python/comprobar_tripletas.py
Termina con código 1 si alguna comprobación falla.
"""

import csv
import sys
import urllib.request
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

from rdflib import Graph, Namespace
from rdflib.namespace import RDF, RDFS

RAIZ = Path(__file__).resolve().parents[2]
DIR_PROCESSED = RAIZ / "data" / "processed"
TTL = RAIZ / "data" / "rdf" / "coste_vida.ttl"
URL_SCHEMAORG = "https://schema.org/version/latest/schemaorg-current-https.ttl"

SCHEMA = Namespace("https://schema.org/")
PREFIJOS = """
PREFIX schema: <https://schema.org/>
PREFIX variable: <https://github.com/dariomarimonn/analisis_coste_vida/id/variable/>
PREFIX ecoicop: <https://github.com/dariomarimonn/analisis_coste_vida/id/ecoicop/>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
"""

fallos = []


def comprobar(condicion, texto):
    print(f"  [{'OK' if condicion else 'FALLO'}] {texto}")
    if not condicion:
        fallos.append(texto)


def filas(nombre):
    with open(DIR_PROCESSED / nombre, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def consulta(g, sparql):
    return list(g.query(PREFIJOS + sparql))


def corto(uri):
    return str(uri).replace(str(SCHEMA), "schema:").replace(str(RDF), "rdf:")


def main():
    print("1. Carga del fichero")
    try:
        g = Graph().parse(TTL, format="turtle")
    except Exception as e:  # noqa: BLE001 - cualquier error de parseo es un fallo
        comprobar(False, f"{TTL.name} no es Turtle válido: {e}")
        sys.exit(1)
    comprobar(True, f"{TTL.name} cargado: {len(g)} tripletas")

    print("\n2. Instancias por clase frente a los CSV")
    territorio = filas("dim_territorio.csv")
    gasto = filas("hecho_gasto_hogares.csv")
    coste = filas("hecho_coste_laboral.csv")
    medidas_epf = ("gasto_medio_hogar", "gasto_medio_persona", "pct_gasto")
    esperado = {
        "Country": sum(f["nivel"] == "Nacional" for f in territorio),
        "AdministrativeArea": sum(f["nivel"] == "CCAA" for f in territorio),
        "DefinedTermSet": 2,
        "DefinedTerm": len(filas("dim_grupo_gasto.csv")) + len(filas("dim_sector.csv")),
        "StatisticalVariable": 4,
        "Dataset": 2,
        "GovernmentOrganization": 1,
        "Observation": sum(1 for f in gasto for m in medidas_epf if f[m])
                       + sum(1 for f in coste if f["coste_salarial_total"]),
    }
    obtenido = {corto(c).removeprefix("schema:"): int(n) for c, n in consulta(g, """
        SELECT ?clase (COUNT(DISTINCT ?x) AS ?n) WHERE { ?x a ?clase } GROUP BY ?clase""")}
    print(f"  {'Clase':<24}{'Tripletas':>10}{'CSV':>8}")
    for clase in sorted(obtenido, key=lambda c: -obtenido[c]):
        print(f"  {clase:<24}{obtenido[clase]:>10}{esperado.get(clase, '-'):>8}")
    for clase, n in esperado.items():
        comprobar(obtenido.get(clase) == n, f"{clase}: {obtenido.get(clase, 0)} (esperado {n})")
    nodos_auxiliares = {"PropertyValue", "GeoCoordinates"}
    sobran = set(obtenido) - set(esperado) - nodos_auxiliares
    comprobar(not sobran, f"no hay clases inesperadas {sorted(sobran) if sobran else ''}")

    print("\n3. Propiedades usadas")
    usos = consulta(g, "SELECT ?p (COUNT(*) AS ?n) WHERE { ?s ?p ?o } GROUP BY ?p ORDER BY DESC(?n)")
    for p, n in usos:
        print(f"  {corto(p):<30}{int(n):>8}")
    ajenas = [corto(p) for p, _ in usos if p != RDF.type and not str(p).startswith(str(SCHEMA))]
    comprobar(not ajenas, f"{len(usos)} propiedades, todas de schema.org (salvo rdf:type) {ajenas or ''}")

    print("\n4. Conformidad con schema.org")
    try:
        with urllib.request.urlopen(URL_SCHEMAORG, timeout=30) as r:
            voc = Graph().parse(data=r.read(), format="turtle")
    except Exception as e:  # noqa: BLE001
        print(f"  [AVISO] no se ha podido descargar schema.org ({e}); se salta")
        voc = None
    if voc is not None:
        clases = {c for _, _, c in g.triples((None, RDF.type, None))}
        no_existen = [corto(c) for c in clases if (c, RDF.type, RDFS.Class) not in voc]
        comprobar(not no_existen, f"las {len(clases)} clases existen en schema.org {no_existen or ''}")
        props = {p for p, _ in usos if p != RDF.type}
        no_existen = [corto(p) for p in props if (p, RDF.type, RDF.Property) not in voc]
        comprobar(not no_existen, f"las {len(props)} propiedades existen en schema.org {no_existen or ''}")

        superclases = {c: set(voc.transitive_objects(c, RDFS.subClassOf)) for c in clases}
        tipos = defaultdict(set)
        for s, _, c in g.triples((None, RDF.type, None)):
            tipos[s] |= superclases[c]
        fuera = defaultdict(int)
        for s, p, _ in g:
            if p == RDF.type:
                continue
            dominio = set(voc.objects(p, SCHEMA.domainIncludes))
            if not tipos[s] & dominio:
                fuera[corto(p)] += 1
        comprobar(not fuera, f"cada propiedad se usa en una clase de su dominio {dict(fuera) or ''}")

    print("\n5. Enlace con Wikidata")
    sin_enlace = consulta(g, """
        SELECT ?t WHERE {
          { ?t a schema:AdministrativeArea } UNION { ?t a schema:Country }
          FILTER NOT EXISTS {
            ?t schema:sameAs ?wd
            FILTER STRSTARTS(STR(?wd), "http://www.wikidata.org/entity/Q")
          }
        }""")
    total = esperado["AdministrativeArea"] + esperado["Country"]
    comprobar(not sin_enlace,
              f"{total - len(sin_enlace)} de {total} territorios con sameAs a Wikidata")

    print("\n6. Observaciones completas")
    for prop in ("observationAbout", "variableMeasured", "valueReference",
                 "observationDate", "observationPeriod", "value", "unitCode"):
        mal = consulta(g, f"""
            SELECT (COUNT(?o) AS ?n) WHERE {{
              ?o a schema:Observation .
              OPTIONAL {{ ?o schema:{prop} ?v }}
            }} GROUP BY ?o HAVING (COUNT(?v) != 1)""")
        comprobar(not mal, f"todas tienen exactamente un {prop} ({len(mal)} mal)")
    rotos = consulta(g, """
        SELECT ?o WHERE { ?o a schema:Observation ; schema:observationAbout ?t .
                          FILTER NOT EXISTS { ?t schema:name ?n } }""")
    comprobar(not rotos, f"todas apuntan a un territorio descrito ({len(rotos)} sin él)")

    print("\n7. Valores frente a los CSV")
    sumas_csv = {m: sum(Decimal(f[m]) for f in gasto if f[m]) for m in medidas_epf}
    sumas_csv["coste_salarial_total"] = sum(Decimal(f["coste_salarial_total"])
                                            for f in coste if f["coste_salarial_total"])
    sumas_ttl = {}
    for v, valor in consulta(g, """
            SELECT ?v ?valor WHERE { ?o a schema:Observation ; schema:variableMeasured ?v ;
                                        schema:value ?valor }"""):
        clave = str(v).rsplit("/", 1)[-1]
        sumas_ttl[clave] = sumas_ttl.get(clave, Decimal(0)) + valor.toPython()
    for clave, suma in sumas_csv.items():
        comprobar(sumas_ttl.get(clave) == suma,
                  f"{clave}: suma {sumas_ttl.get(clave)} = {suma} en el CSV")

    print("\n8. Consulta de ejemplo: gasto medio por hogar en 2025, por comunidad")
    filas_ej = consulta(g, """
        SELECT ?nombre ?valor ?wd WHERE {
          ?o a schema:Observation ;
             schema:variableMeasured variable:gasto_medio_hogar ;
             schema:valueReference ecoicop:00 ;
             schema:observationDate "2025-01-01"^^xsd:date ;
             schema:observationAbout ?t ;
             schema:value ?valor .
          ?t schema:name ?nombre ; schema:sameAs ?wd .
        } ORDER BY DESC(?valor)""")
    for nombre, valor, wd in filas_ej:
        print(f"  {str(nombre):<28}{float(valor):>12,.2f} €   {wd}")

    print()
    if fallos:
        print(f"{len(fallos)} comprobaciones fallidas.")
        sys.exit(1)
    print("Todas las comprobaciones son correctas.")


if __name__ == "__main__":
    main()
