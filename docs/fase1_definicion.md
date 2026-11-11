# Apartado 1: definición del proyecto centrado en los datos

Práctica de Adquisición y Preparación de Datos · Grupo: Unai, Álvaro, Darío y María

Parte de `propuesta_coste_de_la_vida.md` y la actualiza con las preguntas reformuladas. Sigue la etapa 1 del tema 4: problema → objetivos → casos de uso → métricas.

---

## 1. Temática

**Coste de la vida y poder adquisitivo por comunidad autónoma.**

## 2. Problema

Desde 2021 los precios han subido de forma desigual entre grupos de gasto y entre comunidades. El IPC general nacional esconde esas diferencias y no dice si los salarios han seguido a los precios. Los datos para saberlo existen, pero están repartidos en tres estadísticas del INE (precios, salarios y gasto de los hogares) que no se ofrecen cruzadas.

Preguntas:

1. ¿Qué grupos de gasto han subido más de precio en cada comunidad?
2. ¿Ha ganado o ha perdido poder adquisitivo el trabajador medio de cada comunidad? Es decir, ¿su salario ha crecido más o menos que los precios?
3. ¿Cuántos euros más al año le cuesta a un hogar medio de cada comunidad mantener su consumo, y qué grupos de gasto explican la mayor parte de ese aumento?

Las preguntas 2 y 3 se reformularon respecto a la propuesta; se explica en el apartado 2.

## 3. Lienzo del problema (4W)

| | |
|---|---|
| **Who** | Ciudadanía (trabajadores y hogares), administraciones autonómicas, sindicatos y patronal, medios y asociaciones de consumidores. |
| **What** | Los precios han subido de forma desigual y no se sabe si los salarios lo han compensado ni cuánto supone en euros para un hogar. Es un problema de información: los datos están dispersos y sin integrar. |
| **Where** | Las 17 comunidades autónomas (Ceuta y Melilla solo en la pregunta 1, por falta de datos), entre 2019 (último año antes del COVID) y 2025 (último año completo), en el contexto de la inflación posterior a la pandemia. |
| **Why** | Permite a la ciudadanía saber si su comunidad ha ganado o perdido poder adquisitivo, a las administraciones dirigir ayudas a los gastos y territorios más afectados y a los agentes sociales tener una referencia para la negociación salarial. Además, deja los datos integrados y publicados para que otros los reutilicen. |

## 4. Objetivos

**General.** Integrar datos públicos de precios, salarios y gasto de los hogares en un almacén de datos para analizar el coste de la vida y el poder adquisitivo por comunidad entre 2019 y 2025.

**Específicos.**

- **OE1.** Identificar los grupos de gasto que más han subido en cada comunidad (pregunta 1).
- **OE2.** Calcular si el salario medio de cada comunidad ha ganado o perdido poder adquisitivo (pregunta 2).
- **OE3.** Estimar en euros el sobrecoste anual de un hogar medio y qué grupos lo explican (pregunta 3).
- **OE4.** Publicar los resultados de forma reutilizable: visualizaciones, tripletas schema.org y repositorio.

## 5. Casos de uso

| | Quién | Qué hace | Objetivo |
|---|---|---|---|
| CU1 | Un ciudadano | Consulta en un mapa si su comunidad ha ganado o perdido poder adquisitivo desde 2019. | OE2 |
| CU2 | Una administración autonómica | Ve qué grupos de gasto han subido más en su comunidad y cuánto le cuestan de más a un hogar, para orientar ayudas. | OE1, OE3 |
| CU3 | Un reutilizador de datos | Descarga los datos integrados y las tripletas enlazadas con Wikidata para usarlos en otra aplicación. | OE4 |

## 6. Métricas clave

Como no hay un modelo que evaluar, las métricas miden si las preguntas quedan respondidas y si los datos que las responden son fiables. Son metas que se comprueban al terminar el apartado 4.

| Métrica | Qué mide | Objetivo |
|---|---|---|
| Cobertura | Comunidades (y grupos, en la pregunta 1) con resultado calculado frente a las esperadas | 100 % |
| Completitud | Valores no nulos en las tablas de hechos del almacén | 100 % |
| Consistencia | Comunidades y grupos de gasto que casan entre todas las fuentes | 100 % |
| Validación | Registros que cumplen las reglas de control (por ejemplo, coste laboral = coste salarial + otros costes) | 100 % |
| Reproducibilidad | El almacén se reconstruye desde cero con el repositorio y todas las fuentes tienen licencia citada | sí |

## 7. Limitaciones

- El salario es bruto y medio, y el cruce con los precios muestra asociación, no causa.
- En la pregunta 3 la vivienda sale sobreestimada porque la EPF incluye el alquiler imputado y el IPC no.
