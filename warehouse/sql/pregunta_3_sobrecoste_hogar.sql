-- =====================================================================
-- Pregunta 3. ¿Cuántos euros más al año le cuesta a un hogar medio de
-- cada comunidad mantener su consumo, y qué grupos lo explican?
-- Cruce de la EPF con el IPC por grupo: sobrecoste de cada grupo =
-- gasto medio por hogar en 2019 x subida de precios del grupo 2019-2025.
-- Se suma en los 13 grupos (el gasto es aditivo entre grupos) y se da el
-- grupo que más aporta. Ojo: la vivienda sale inflada porque la EPF
-- incluye el alquiler imputado (lo que pagaría quien vive en casa propia).
--
-- Almacén apd_coste_vida (MySQL 8.4), cargado por el ETL. Criterios
-- comunes a las tres preguntas y a visualizations/generar_visualizaciones.py:
--   - 2019 (referencia, antes del COVID) frente a 2025 (último año
--     completo en las tres fuentes).
--   - IPC mensual y ETCL trimestral se comparan con medias anuales (AVG):
--     son medidas no aditivas.
--   - Ceuta y Melilla (INE 18 y 19) fuera de las preguntas 2 y 3: no están
--     en la ETCL y en la EPF les falta un grupo. Sí en la pregunta 1.
--
-- Ejecutar desde la raíz del repo:
--   docker exec -i apd-mysql sh -c 'MYSQL_PWD="$MYSQL_PASSWORD" mysql \
--     --default-character-set=utf8mb4 -t -u "$MYSQL_USER" "$MYSQL_DATABASE"' \
--     < warehouse/sql/pregunta_3_sobrecoste_hogar.sql
-- =====================================================================

WITH ipc AS (
    SELECT p.id_territorio, p.id_grupo,
           AVG(CASE WHEN t.anio = 2025 THEN p.indice END)
         / AVG(CASE WHEN t.anio = 2019 THEN p.indice END) - 1 AS subida
    FROM hecho_precios p
    JOIN dim_tiempo t ON t.id_tiempo = p.id_tiempo
    WHERE t.anio IN (2019, 2025)
    GROUP BY p.id_territorio, p.id_grupo
),
sobrecoste_grupo AS (
    SELECT h.id_territorio, g.nombre_grupo,
           h.gasto_medio_hogar            AS gasto_2019,
           h.gasto_medio_hogar * i.subida AS sobrecoste
    FROM hecho_gasto_hogares h
    JOIN dim_tiempo t      ON t.id_tiempo = h.id_tiempo
    JOIN dim_grupo_gasto g ON g.id_grupo  = h.id_grupo
    JOIN ipc i             ON i.id_territorio = h.id_territorio AND i.id_grupo = h.id_grupo
    WHERE t.nivel = 'año' AND t.anio = 2019 AND g.cod_grupo <> '00'
),
con_ranking AS (
    SELECT s.*,
           SUM(sobrecoste) OVER (PARTITION BY id_territorio) AS sobrecoste_total,
           SUM(gasto_2019) OVER (PARTITION BY id_territorio) AS gasto_total_2019,
           ROW_NUMBER() OVER (PARTITION BY id_territorio ORDER BY sobrecoste DESC) AS puesto
    FROM sobrecoste_grupo s
)
SELECT RANK() OVER (ORDER BY c.sobrecoste_total DESC) AS puesto,
       ter.nombre AS territorio,
       ROUND(c.gasto_total_2019) AS gasto_hogar_2019_eur,
       ROUND(c.sobrecoste_total) AS sobrecoste_eur_anio,
       ROUND(100 * c.sobrecoste_total / c.gasto_total_2019, 1) AS sobrecoste_pct,
       c.nombre_grupo            AS grupo_que_mas_aporta,
       ROUND(c.sobrecoste)       AS grupo_eur,
       ROUND(100 * c.sobrecoste / c.sobrecoste_total, 1) AS grupo_pct_del_sobrecoste
FROM con_ranking c
JOIN dim_territorio ter ON ter.id_territorio = c.id_territorio
WHERE c.puesto = 1 AND ter.cod_ine NOT IN ('18', '19')
ORDER BY puesto;
