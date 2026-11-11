# Datos

| Papel en el almacén | Fuente | Fichero en `raw/` |
|---|---|---|
| `hecho_precios` | INE, IPC base 2025 (tabla 76136), mensual | `ine/76136_ipc_b2025_indices_ccaa_grupos_mensual.csv` |
| `hecho_coste_laboral` | INE, ETCL (tabla 6061), trimestral | `ine/6061_etcl_coste_laboral_trabajador_ccaa_trimestral.csv` |
| `hecho_gasto_hogares` | INE, EPF (tabla 73991), anual | `ine/73991_epf_gasto_ccaa_grupos_anual.csv` y `ine_api/73991_epf_gasto_ccaa_grupos_anual.json` |
| Enriquecimiento de `dim_territorio` | Wikidata (SPARQL) | `wikidata/ccaa.json` |
| Polígonos del mapa | Eurostat GISCO, NUTS 2024 nivel 2 | `gisco/NUTS_RG_10M_2024_4326_LEVL_2.geojson` |

CSV del INE: separador `;`, UTF-8 con BOM, coma decimal y punto de miles, formato largo.
