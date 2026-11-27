-- =====================================================================
-- Pregunta 2. ¿Ha ganado o perdido poder adquisitivo el trabajador
-- medio de cada comunidad?
-- Cruce de dos hechos por año y comunidad (drill-across): coste salarial
-- total del sector total (B_S) frente al IPC general (grupo 00).
-- Poder adquisitivo = (1 + subida salario) / (1 + subida precios) - 1.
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
--     < warehouse/sql/pregunta_2_poder_adquisitivo.sql
-- =====================================================================

WITH ipc_anual AS (
    SELECT p.id_territorio, t.anio, AVG(p.indice) AS ipc_medio
    FROM hecho_precios p
    JOIN dim_tiempo t      ON t.id_tiempo = p.id_tiempo
    JOIN dim_grupo_gasto g ON g.id_grupo  = p.id_grupo
    WHERE g.cod_grupo = '00' AND t.anio IN (2019, 2025)
    GROUP BY p.id_territorio, t.anio
),
salario_anual AS (
    SELECT c.id_territorio, t.anio, AVG(c.coste_salarial_total) AS salario_medio
    FROM hecho_coste_laboral c
    JOIN dim_tiempo t ON t.id_tiempo = c.id_tiempo
    JOIN dim_sector s ON s.id_sector = c.id_sector
    WHERE s.cod_sector = 'B_S' AND t.anio IN (2019, 2025)
    GROUP BY c.id_territorio, t.anio
),
variaciones AS (
    SELECT ter.nombre,
           MAX(CASE WHEN s.anio = 2019 THEN s.salario_medio END) AS salario_2019,
           MAX(CASE WHEN s.anio = 2025 THEN s.salario_medio END) AS salario_2025,
           100 * (MAX(CASE WHEN s.anio = 2025 THEN s.salario_medio END)
                / MAX(CASE WHEN s.anio = 2019 THEN s.salario_medio END) - 1) AS var_salario,
           100 * (MAX(CASE WHEN i.anio = 2025 THEN i.ipc_medio END)
                / MAX(CASE WHEN i.anio = 2019 THEN i.ipc_medio END) - 1)     AS var_precios
    FROM dim_territorio ter
    JOIN salario_anual s ON s.id_territorio = ter.id_territorio
    JOIN ipc_anual i     ON i.id_territorio = ter.id_territorio AND i.anio = s.anio
    WHERE ter.cod_ine NOT IN ('18', '19')
    GROUP BY ter.nombre
)
SELECT RANK() OVER (ORDER BY (100 + var_salario) / (100 + var_precios) DESC) AS puesto,
       nombre AS territorio,
       ROUND(salario_2019) AS salario_mes_2019_eur,
       ROUND(salario_2025) AS salario_mes_2025_eur,
       ROUND(var_salario, 1) AS var_salario_pct,
       ROUND(var_precios, 1) AS var_precios_pct,
       ROUND(100 * ((100 + var_salario) / (100 + var_precios) - 1), 1) AS var_poder_adquisitivo_pct
FROM variaciones
ORDER BY puesto;
