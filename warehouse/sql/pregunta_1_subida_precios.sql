-- =====================================================================
-- Pregunta 1. ¿Qué grupos de gasto han subido más de precio en cada
-- comunidad?
-- Subida del IPC de cada grupo entre 2019 y 2025 y los tres grupos que
-- más suben en cada territorio (RANK por territorio).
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
--     < warehouse/sql/pregunta_1_subida_precios.sql
-- =====================================================================

WITH ipc AS (
    SELECT p.id_territorio, p.id_grupo,
           AVG(CASE WHEN t.anio = 2019 THEN p.indice END) AS ipc_2019,
           AVG(CASE WHEN t.anio = 2025 THEN p.indice END) AS ipc_2025
    FROM hecho_precios p
    JOIN dim_tiempo t ON t.id_tiempo = p.id_tiempo
    WHERE t.anio IN (2019, 2025)
    GROUP BY p.id_territorio, p.id_grupo
),
ranking AS (
    SELECT ter.nombre AS territorio, g.cod_grupo, g.nombre_grupo,
           100 * (i.ipc_2025 / i.ipc_2019 - 1) AS subida_pct,
           RANK() OVER (PARTITION BY ter.id_territorio
                        ORDER BY i.ipc_2025 / i.ipc_2019 DESC) AS puesto
    FROM ipc i
    JOIN dim_territorio ter ON ter.id_territorio = i.id_territorio
    JOIN dim_grupo_gasto g  ON g.id_grupo        = i.id_grupo
    WHERE g.cod_grupo <> '00'
)
SELECT territorio, puesto, cod_grupo, nombre_grupo, ROUND(subida_pct, 1) AS subida_pct
FROM ranking
WHERE puesto <= 3
ORDER BY territorio = 'Total Nacional' DESC, territorio, puesto;
