# Práctica en grupo — APM (Adquisición y Preparación de Datos)

## Introducción

Esta práctica tiene como objetivo la reutilización de contenidos procedentes de instituciones públicas, organismos de patrimonio cultural, asociaciones o infraestructuras europeas. Los datos pueden ser de diferente tipo y formato, e incluir información relacionada con la movilidad, patrimonio cultural o turismo, entre otros. En algunos casos estarán disponibles como un fichero descargable o carpeta comprimida (p.ej., zip) mientras que en otros pueden estar disponibles a través de una API.

## Resumen de los apartados

1. Seleccionar la temática o el dominio en el que se desarrollará este proyecto: patrimonio cultural, turismo, movilidad, medio ambiente, etc. Identificar algunas preguntas que se puedan realizar para solventar un problema concreto. Por ejemplo, ¿en qué medida ha mejorado Alicante en materia de movilidad en los últimos años? ¿Qué atracciones turísticas se encuentran disponibles en Alicante y cómo podemos visualizarlas de forma atractiva?
2. Seleccionar varios conjuntos de datos relacionados con la temática seleccionada que permitan responder, en cierta medida, a las preguntas identificadas. Puede darse el caso que se deba redefinir las preguntas para ajustarla a los datos disponibles. Describir los cambios y actualizaciones realizadas.
3. Realizar el diseño conceptual, lógico y físico del almacén de datos. El diseño del almacén debe estar orientado a satisfacer las necesidades de información, objetivos y casos de uso identificados en los apartados anteriores.
4. Extraer y preparar los datos para su reutilización. Para ello, se revisará la información disponible, integrar diferentes conjuntos de datos y enriquecerlos cuando sea necesario, con repositorios externos (e.g., incluir información adicional como latitud y longitud). Para este apartado se deben utilizar herramientas de limpieza de datos.
5. Transformar los datos (o una parte de ellos) a tripletas utilizando el vocabulario schema.org. Comprobar que los datos generados son correctos. Es posible utilizar cualquier lenguaje de programación como Java o Python, como también herramientas existentes como OpenRefine. Se valorará positivamente el enriquecimiento de los datos con repositorios externos como Wikidata y vocabularios controlados.
6. Implementar dos visualizaciones que permitan responder a las preguntas identificadas en el punto 1. Las visualizaciones pueden consistir en mapas, gráficas o líneas de tiempo. Es posible realizar las visualizaciones con vuestro propio código o utilizando servicios de terceros.
7. Crear una memoria que documente de forma clara y concisa el trabajo realizado, las principales decisiones adoptadas, su justificación y los resultados obtenidos.
8. Crear un repositorio GitHub que incluya los datos y diferentes transformaciones, un fichero markdown README.md describiendo brevemente el trabajo realizado, y las visualizaciones y código creado.

## Evaluación

El trabajo se realizará en grupo formado por 4 personas. Los criterios de evaluación son los siguientes:

| Apartado | Peso |
|---|---|
| Apartado 1 | 10% |
| Apartado 2 | 10% |
| Apartado 3 | 15% |
| Apartado 4 | 20% |
| Apartado 5 | 15% |
| Apartado 6 | 10% |
| Apartado 7 | 5% |
| Apartado 8 | 5% |
| Exposición y defensa de la práctica realizada | 10% |

## Entrega

La entrega debe incluir los datos, el código generado y la memoria describiendo el trabajo realizado. La entrega se realizará a través de UACloud.

**Fecha de entrega: 11 de diciembre de 2026**

## Notas adicionales

El enunciado puede ser modificado brevemente durante el curso por lo que recomendamos realizar la descarga del documento regularmente. El profesorado comentará en clase si el enunciado ha sido modificado.

---

## Apartado 1: Definir el proyecto centrado en los datos

**Evaluación del apartado: 10%**

### Descripción

Seleccionar la temática o el dominio en el que se desarrollará este proyecto: patrimonio cultural, turismo, movilidad, medio ambiente, etc. Identificar algunas preguntas que se puedan realizar para solventar un problema concreto. Por ejemplo, ¿en qué medida ha mejorado Alicante en materia de movilidad en los últimos años? ¿Qué atracciones turísticas se encuentran disponibles en Alicante y cómo podemos visualizarlas de forma atractiva?

Este apartado está compuesto por las siguientes tareas que deben ser debidamente cumplimentadas y justificadas en el documento final de la entrega. Durante las prácticas se consensuará con el profesorado de la asignatura.

### Tareas

- Seleccionar temática o dominio en el que se desarrollará el proyecto.
- Identificar el problema a resolver.
- Lienzo del problema (4W):
  - **Who**: quiénes son las partes interesadas.
  - **What**: cuál es el problema o necesidad y cuál es su naturaleza.
  - **Where**: la situación, momento y contexto dónde se produce.
  - **Why**: cuál es el beneficio y su impacto, tanto en las partes interesadas como en la sociedad.
- Definir objetivos del proyecto.
- Definir casos de uso.
- Definir métricas clave que permitan evaluar el grado de cumplimiento de los objetivos y casos de uso.

---

## Apartado 2: Analizar y evaluar necesidades de datos

**Evaluación del apartado: 10%**

### Descripción

Seleccionar varios conjuntos de datos relacionados con la temática seleccionada que permitan responder, en cierta medida, a las preguntas identificadas. Puede darse el caso que se deba redefinir las preguntas para ajustarlas a los datos disponibles. Describir los cambios y actualizaciones realizadas.

### Tareas

- Analizar y evaluar necesidades de datos:
  - Qué datos son necesarios: tipo, formato.
  - Características y requisitos de calidad que deben cumplir los datos.
- Analizar las fuentes disponibles.
- Si fuera necesario utilizar datos ficticios, justificarlo adecuadamente.
- Seleccionar varios conjuntos de datos teniendo en cuenta la temática seleccionada y el análisis realizado anteriormente.

---

## Apartado 3: Diseñar e implementar el almacén de datos

**Evaluación del apartado: 15%**

### Descripción

A partir de las necesidades de información y conjuntos de datos identificados en los apartados anteriores, se debe diseñar e implementar un almacén de datos que permita almacenar e integrar los datos necesarios para dar respuesta a los objetivos y casos de uso planteados en el proyecto.

El diseño debe incluir los niveles conceptual, lógico y físico, justificando las principales decisiones adoptadas. En la entrega se deben incluir los esquemas correspondientes y los scripts necesarios para la creación del almacén de datos.

### Tareas

- Realizar el diseño conceptual del almacén de datos, identificando los principales conceptos, relaciones y necesidades de información, de acuerdo con los objetivos y casos de uso planteados.
- Realizar el diseño lógico del almacén de datos, identificando hechos, dimensiones, medidas y nivel de granularidad, definiendo el esquema correspondiente.
- Realizar el diseño físico, definiendo las estructuras necesarias para su implementación en el sistema gestor de bases de datos seleccionado.
- Implementar el almacén de datos.
- Proporcionar los scripts necesarios para la creación de su estructura.
- Justificar las principales decisiones de diseño adoptadas.

---

## Apartado 4: Limpiar, transformar y normalizar los datos

**Evaluación del apartado: 20%**

### Descripción

Extraer y preparar los datos para su reutilización. Para ello, se revisará la información disponible, integrar diferentes conjuntos de datos y enriquecerlos cuando sea necesario, con repositorios externos (e.g., incluir información adicional como latitud y longitud). Para este apartado se deben utilizar herramientas de limpieza de datos.

### Tareas

Utilizando la herramienta **Pentaho Data Integration** diseñar las transformaciones necesarias para la extracción, limpieza, transformación y carga de los datos.

- Conectar con diferentes fuentes de datos: BD, ficheros, servicios web, etc.
- Realizar fusión de varias fuentes de datos.
- Seleccionar campos, filtrar filas, ordenar.

Utilizando la herramienta Pentaho Data Integration se realizarán las transformaciones necesarias para llevar a cabo las siguientes **tareas obligatorias**:

- Corregir errores.
- Gestionar los valores que faltan.
- Eliminar o minimizar la redundancia de datos.
- Crear nuevas características. Ingeniería de características (Feature Engineering), transformación y creación de nuevas características. Es obligatorio utilizar alguna de estas técnicas para la creación de nuevas características:
  - Crear nuevas características: combinar, transformar, extraer o derivar nuevas, por ejemplo Splitting.
  - Codificar variables categóricas, por ejemplo One-Hot Encoding.
  - Discretizar, transformar variables numéricas continuas en categorías, Binning.
- Enriquecer datos.
- Detectar y tratar los valores atípicos (Outliers).
- Validar datos.
- Diseñar un flujo de trabajo que gestione las distintas transformaciones realizadas y la carga de los datos resultantes en el almacén de datos diseñado anteriormente.

\* Si se considera necesario, se puede generar código adicional en Python para llevar a cabo algunas de las tareas, explicando el porqué de la decisión.

---

## Apartado 5: Transformar los datos

**Evaluación del apartado: 15%**

### Descripción

Transforma los datos (o una parte de ellos) a tripletas utilizando el vocabulario schema.org.

En primer lugar, se debe realizar un análisis de los datos a transformar y un diseño de clases y propiedades a utilizar para describir la información. Para ello se deben consultar las clases y propiedades disponibles como, por ejemplo, Person, Event, Place, Restaurant, Book o Movie. Dentro de cada clase se puede consultar las propiedades a utilizar para describir cada uno de los recursos.

Es posible utilizar cualquier lenguaje de programación como Java o Python, como también herramientas existentes como OpenRefine. Se valorará positivamente el enriquecimiento de los datos con repositorios externos como Wikidata y vocabularios controlados.

Una vez generados los datos, se debe comprobar que son correctos. Algunas comprobaciones sencillas pueden ser el número total de registros generados o las distintas clases y propiedades utilizadas para describir la información.

---

## Apartado 6: Visualizar

**Evaluación del apartado: 10%**

### Descripción y tareas

Implementar dos visualizaciones que permitan responder a las preguntas identificadas en el punto 1. Las visualizaciones pueden consistir en mapas, gráficas o líneas de tiempo. Es posible realizar las visualizaciones con código propio o utilizando servicios de terceros como APIs.

---

## Apartado 7: Realizar la memoria

**Evaluación del apartado: 5%**

### Descripción y tareas

Crear una memoria (documento Word, LaTeX o PDF) con una extensión máxima de 10 páginas que incluya el nombre de los autores en la portada y documente de forma clara y concisa el trabajo realizado. La memoria debe describir las principales decisiones adoptadas, justificar las soluciones propuestas y presentar los resultados obtenidos en cada uno de los apartados de la práctica.

La memoria debe recoger todos los requisitos de la práctica. Aquellos aspectos que no queden debidamente documentados no podrán ser evaluados.

**Nota:** la extensión máxima es de 10 páginas, sin contar portada, índice y referencias. No se debe incluir código fuente completo en la memoria, este debe estar disponible en el repositorio.

---

## Apartado 8: Crear el repositorio de código

**Evaluación del apartado: 5%**

### Descripción y tareas

Crear un repositorio GitHub que incluya los datos y diferentes transformaciones, un fichero markdown README.md describiendo brevemente el trabajo realizado, así como las visualizaciones y código creado. Se añadirá la licencia de uso y referencias utilizadas para realizar el trabajo. El repositorio debe mantenerse organizado y permitir la reproducción del trabajo realizado.

---

## Exposición y defensa

**Evaluación del apartado: 10%**

La exposición y defensa del trabajo en grupo deben ser realizadas por todos los integrantes del grupo.

Cada estudiante debe participar en la exposición del trabajo y en la respuesta a las preguntas formuladas por el profesorado. Todos los integrantes deben conocer el conjunto del trabajo realizado y ser capaces de justificar las decisiones tomadas, con independencia del reparto interno de tareas.

La calificación podrá tener carácter individual y tendrá en cuenta, entre otros, los siguientes aspectos:

- Participación activa.
- Claridad y calidad de la exposición.
- Capacidad para responder a las cuestiones planteadas.
- Justificación de las decisiones tomadas en el trabajo.

La fecha prevista para la exposición es el **18 de diciembre de 2026**, en horario de 9:00 a 15:00, en las aulas asignadas a la asignatura durante el curso. Esta información está pendiente de confirmar por lo que podría sufrir cambios, no obstante se comunicará con suficiente antelación.
