# Propuesta de tema: coste de la vida y poder adquisitivo por comunidad

Práctica de Adquisición y preparación de datos · Grupo: Unai, Álvaro, Darío y María

> Es una propuesta para discutir, no una decisión. Lo que está marcado como **(confirmado)** se ha comprobado en la documentación o en la API del INE. Lo marcado como **(por comprobar)** hay que mirarlo antes de decidir. Abajo hay tareas cortas para repartirnos la comprobación.

---

## 1. La idea en tres líneas

Analizar cómo han evolucionado los **precios por tipo de gasto** (alimentación, vivienda, transporte...) en cada **comunidad autónoma**, y compararlos con el **coste laboral** y con **lo que gastan los hogares**, para ver dónde se ha ganado o perdido poder adquisitivo.

Casi todos los datos salen de la API del INE, que es abierta y no pide clave.

## 2. Preguntas que queremos responder

1. ¿Qué grupos de gasto han subido más en cada comunidad en los últimos años?
2. ¿Cómo se compara la evolución de los precios con la del coste laboral por comunidad? (poder adquisitivo)
3. ¿Cuánto gastan los hogares en cada grupo (EPF) y cuánto ha subido el precio de ese mismo grupo (IPC)?

## 3. Borrador del lienzo 4W (para el apartado 1)

| | |
|---|---|
| **Who** | Ciudadanía, administraciones regionales, analistas de política económica |
| **What** | Evolución de precios, costes laborales y gasto de los hogares por comunidad y grupo de gasto |
| **Where** | Comunidades y ciudades autónomas de España |
| **Why** | Entender las diferencias territoriales en el coste de la vida y el poder adquisitivo |

## 4. Fuentes de datos

Todas son operaciones del INE que aparecen con desglose geográfico en la API. **(confirmado)**

Lista completa: https://servicios.ine.es/wstempus/js/ES/OPERACIONES_DISPONIBLES?geo=1

| Qué aporta | Operación | Código |
|---|---|---|
| Precios mensuales por comunidad y grupo de gasto | Índice de Precios de Consumo | `IPC` |
| Gasto de los hogares por grupo | Encuesta de Presupuestos Familiares | `EPF` |
| Salarios y coste del trabajo | Encuesta Anual / Trimestral de Coste Laboral | `EACL`, `ETCL` |
| Evolución del coste del trabajo | Índice de Precios del Trabajo | `IPT` |
| Empleo | Encuesta de Población Activa | `EPA` |
| Precio de la vivienda | Índice de Precios de la Vivienda | `IPV` |
| Actividad económica por comunidad | Contabilidad Regional de España | `CRE` |
| Población (para normalizar) | Cifras oficiales de población (padrón) | `DPOP` |

Una tabla concreta ya identificada en la documentación del INE: la **50913**, "Índices por comunidades autónomas: general y de grupos ECOICOP", que tiene un grupo de valores "Comunidades y Ciudades Autónomas". **(confirmado)**

Para ver las tablas de una operación con contenido geográfico:

```
https://servicios.ine.es/wstempus/js/ES/TABLAS_OPERACION/IPC?geo=1
```

(sustituyendo `IPC` por el código que queramos mirar)

### Cómo pedir datos a la API (resumen)

- Patrón: `https://servicios.ine.es/wstempus/js/{idioma}/{función}/{input}[?parámetros]`
- Una tabla completa: `DATOS_TABLA/{id}`
- Solo el último periodo: añadir `?nult=1`
- Entre dos fechas: `?date=aaaammdd:aaaammdd`
- La API no necesita clave.
- Documentación oficial: https://ine.es/dyngs/DAB/index.htm?cid=1100

## 5. Por qué encaja con la práctica

- **Varios conjuntos que hay que integrar:** IPC, EPF, coste laboral, vivienda, población.
- **Servicio web y ficheros:** API JSON del INE más descarga en CSV o Excel de las tablas.
- **Almacén de datos:** hechos de precio (mes × comunidad × grupo de gasto) y de gasto (año × comunidad × grupo), con dimensiones compartidas de tiempo, territorio y grupo de gasto.
- **Limpieza real:** la EPF cambió a la clasificación COICOP 2018 en su edición de 2024, y los grupos del IPC pueden no coincidir con ella en todos los años. Armonizarlos es un problema auténtico. **(confirmado el cambio de la EPF; por comprobar cómo encaja con el IPC)**
- **Feature engineering:** variación interanual, base 100 común, binning de inflación por comunidad (baja, media, alta), diferencia entre precio y coste laboral.
- **Visualizaciones:** un mapa de inflación por comunidad y una línea temporal de precios frente a coste laboral.
- **Datos actuales:** el IPC es mensual y la EPF tiene edición publicada el 25 de junio de 2026. **(confirmado para la EPF; por comprobar el último dato del resto)**

## 6. Enfoque de análisis que proponemos

**Híbrido** (orientado a requisitos y a datos). Partimos de las preguntas (requisitos) y las contrastamos con lo que realmente hay en las tablas. El enunciado permite ajustar las preguntas a los datos disponibles si documentamos los cambios, que es justo el ciclo del enfoque híbrido.

## 7. Riesgos y puntos débiles

- **Casi todo es del INE.** Son operaciones distintas, pero un solo organismo. Confirmar en el enunciado que no se exige variedad de organismos. Podemos añadir Eurostat (comparación europea) y Wikidata (enriquecimiento).
- **Tripletas schema.org:** es el apartado más flojo, porque las entidades son territorios y categorías de gasto, y las cifras son observaciones. Hay que pensar bien cómo modelarlo.
- **Salarios por comunidad:** no sabemos aún si `EACL` o `ETCL` tienen tablas por comunidad con la periodicidad que necesitamos. De eso depende la pregunta 2.
- **Cobertura:** no hemos comprobado desde qué año hay datos en cada operación ni el último periodo disponible.
- **Causalidad:** el cruce de precios y salarios muestra asociación, no causa. Hay que decirlo en la memoria.

## 8. Tareas para esta semana (propuesta, cambiad lo que queráis)

Cada tarea son 20-30 minutos. La idea es traer los resultados a la próxima reunión para decidir.

- [ ] **María (necesidades de datos):** abrir `IPC?geo=1` y `EPF?geo=1`, localizar las tablas por comunidad, anotar el último periodo disponible (con `?nult=1`) y rellenar una ficha por conjunto: formato, licencia, cobertura y tamaño.
- [ ] **Unai (almacén):** esbozar los hechos, dimensiones y granularidad tentativos (precio mensual por comunidad y grupo, gasto anual por comunidad y grupo) y ver qué granularidad compartida tienen.
- [ ] **Álvaro (limpieza):** comparar la lista de grupos de gasto del IPC con la de la EPF, y apuntar valores faltantes, cambios de base y problemas de formato que se ven en una descarga de prueba.
- [ ] **Darío (tripletas):** explorar cómo representar territorios y grupos de gasto en schema.org y qué aporta Wikidata para comunidades.
- [ ] **Todos:** cada uno busca una fuente que **no sea del INE** (Eurostat u otra) que se pueda cruzar por comunidad o por grupo de gasto, y la trae a la reunión.

## 9. Criterios para decidir

- Si **no hay coste laboral por comunidad**, quitamos la pregunta 2 y el tema sigue en pie con IPC y EPF.
- Si **los grupos del IPC y de la EPF no se pueden armonizar**, replanteamos la pregunta 3.
- Si fallan las dos cosas, **descartamos** el tema y pasamos a la siguiente propuesta.
- Si ninguna fuente nueva fuera del INE funciona, valoramos con el profesorado si un solo organismo es suficiente.

## 10. Enlaces

- Lista de operaciones del INE con desglose geográfico: https://servicios.ine.es/wstempus/js/ES/OPERACIONES_DISPONIBLES?geo=1
- Referencia de la API del INE: https://ine.es/dyngs/DAB/index.htm?cid=1100
- Casos de uso de la API: https://ine.es/dyngs/DAB/index.htm?cid=1103
- Guía de la API de Eurostat: https://ec.europa.eu/eurostat/web/user-guides/data-browser/api-data-access/api-getting-started/api
- Catálogo nacional de datos abiertos: https://datos.gob.es
