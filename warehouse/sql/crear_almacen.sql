-- =====================================================================
-- Almacén de datos: coste de la vida por comunidad autónoma
-- Constelación de 3 hechos con dimensiones compartidas.
-- Diseño: docs/diagramas/diseno_logico.drawio y docs/analisis_fuentes.md
--         (secciones 5 y 7).
--
-- SGBD: MySQL 8.4. Se ejecuta sobre la BD apd_coste_vida, que crea el
-- contenedor a partir de MYSQL_DATABASE. El contenedor lo ejecuta solo
-- la primera vez que arranca (docker-entrypoint-initdb.d).
-- Solo crea la estructura: la carga la hace el ETL.
-- Idempotente: borra y recrea las 7 tablas.
--
-- Claves subrogadas: INT AUTO_INCREMENT. La BD numera sola si el ETL no
-- da la clave, pero Pentaho puede insertar la suya si la genera él.
-- Motor InnoDB (el único de MySQL que aplica claves ajenas).
-- =====================================================================

SET NAMES utf8mb4;

-- Se desactivan las FK solo para poder borrar las tablas en cualquier orden.
SET FOREIGN_KEY_CHECKS = 0;
DROP TABLE IF EXISTS hecho_precios, hecho_coste_laboral, hecho_gasto_hogares,
                     dim_tiempo, dim_territorio, dim_grupo_gasto, dim_sector;
SET FOREIGN_KEY_CHECKS = 1;

-- ---------------------------------------------------------------------
-- Dimensiones
-- ---------------------------------------------------------------------

CREATE TABLE dim_tiempo (
    id_tiempo        INT         NOT NULL AUTO_INCREMENT,
    nivel            VARCHAR(9)  NOT NULL COMMENT 'Nivel de la fila: mes | trimestre | año.',
    anio             SMALLINT    NOT NULL COMMENT 'Año; común a todos los niveles, permite cruzar hechos por año.',
    trimestre        SMALLINT    NULL     COMMENT '1-4; NULL en filas de nivel año.',
    mes              SMALLINT    NULL     COMMENT '1-12; solo en filas de nivel mes.',
    etiqueta_periodo VARCHAR(60) NULL     COMMENT 'Opcional: etapa o etiqueta descriptiva del periodo.',
    PRIMARY KEY (id_tiempo),
    CONSTRAINT ck_tiempo_nivel CHECK (nivel IN ('mes', 'trimestre', 'año')),
    CONSTRAINT ck_tiempo_anio CHECK (anio BETWEEN 1900 AND 2100),
    CONSTRAINT ck_tiempo_trimestre CHECK (trimestre BETWEEN 1 AND 4),
    CONSTRAINT ck_tiempo_mes CHECK (mes BETWEEN 1 AND 12),
    -- Cada nivel rellena solo sus columnas. DIV es la división entera
    -- (en MySQL, / devuelve decimales: (3 + 2) / 3 = 1.6667).
    CONSTRAINT ck_tiempo_nivel_coherente CHECK (
           (nivel = 'año'       AND trimestre IS NULL     AND mes IS NULL)
        OR (nivel = 'trimestre' AND trimestre IS NOT NULL AND mes IS NULL)
        OR (nivel = 'mes'       AND trimestre IS NOT NULL AND mes IS NOT NULL
                                AND trimestre = (mes + 2) DIV 3)
    ),
    -- Un periodo no se repite. En un UNIQUE normal NULL <> NULL, así que
    -- dos filas ('año', 2024, NULL, NULL) no chocarían: por eso el índice
    -- se hace sobre IFNULL(..., 0) (índice funcional, MySQL 8.0.13+).
    UNIQUE KEY uq_tiempo_periodo (nivel, anio, (IFNULL(trimestre, 0)), (IFNULL(mes, 0)))
) ENGINE = InnoDB
  COMMENT = 'Tiempo en tres niveles (mes, trimestre, año) en una sola tabla; cada hecho apunta a filas de su nivel.';

CREATE TABLE dim_territorio (
    id_territorio INT          NOT NULL AUTO_INCREMENT,
    nombre        VARCHAR(60)  NOT NULL,
    nivel         VARCHAR(8)   NOT NULL COMMENT 'CCAA | Nacional.',
    cod_ine       CHAR(2)      NULL     COMMENT 'Código INE de dos dígitos con cero a la izquierda (p. ej. 08).',
    cod_iso       VARCHAR(6)   NULL     COMMENT 'ISO 3166-2 (p. ej. ES-CM), de Wikidata.',
    cod_nuts      VARCHAR(5)   NULL     COMMENT 'NUTS 2 (p. ej. ES42), para unir con GISCO.',
    qid_wikidata  VARCHAR(12)  NULL     COMMENT 'Identificador de Wikidata (p. ej. Q5748).',
    capital       VARCHAR(80)  NULL,
    superficie    DECIMAL(9,2) NULL     COMMENT 'Superficie en km2 (Wikidata).',
    lat           DECIMAL(8,5) NULL     COMMENT 'Latitud en grados decimales (WGS84).',
    lon           DECIMAL(8,5) NULL     COMMENT 'Longitud en grados decimales (WGS84).',
    PRIMARY KEY (id_territorio),
    UNIQUE KEY uq_territorio_nombre (nombre),
    UNIQUE KEY uq_territorio_ine (cod_ine),
    UNIQUE KEY uq_territorio_iso (cod_iso),
    UNIQUE KEY uq_territorio_nuts (cod_nuts),
    UNIQUE KEY uq_territorio_wikidata (qid_wikidata),
    CONSTRAINT ck_territorio_nivel CHECK (nivel IN ('CCAA', 'Nacional')),
    CONSTRAINT ck_territorio_superficie CHECK (superficie > 0),
    CONSTRAINT ck_territorio_lat CHECK (lat BETWEEN -90 AND 90),
    CONSTRAINT ck_territorio_lon CHECK (lon BETWEEN -180 AND 180)
) ENGINE = InnoDB
  COMMENT = '19 comunidades y ciudades autónomas + fila Nacional. Hace también de tabla de correspondencias de códigos.';

CREATE TABLE dim_grupo_gasto (
    id_grupo     INT          NOT NULL AUTO_INCREMENT,
    cod_grupo    CHAR(2)      NOT NULL COMMENT 'Código ECOICOP de dos dígitos (00-13).',
    nombre_grupo VARCHAR(120) NOT NULL,
    PRIMARY KEY (id_grupo),
    UNIQUE KEY uq_grupo_cod (cod_grupo)
) ENGINE = InnoDB
  COMMENT = '13 grupos ECOICOP + 00 (índice general / gasto total). Compartida por precios y gasto de hogares.';

CREATE TABLE dim_sector (
    id_sector     INT         NOT NULL AUTO_INCREMENT,
    cod_sector    VARCHAR(10) NOT NULL COMMENT 'Código del sector (p. ej. B_S para el total).',
    nombre_sector VARCHAR(60) NOT NULL,
    PRIMARY KEY (id_sector),
    UNIQUE KEY uq_sector_cod (cod_sector)
) ENGINE = InnoDB
  COMMENT = '4 sectores de la ETCL: total, industria, construcción y servicios.';

-- ---------------------------------------------------------------------
-- Hechos (PK = las tres FK; índice en las FK que no son prefijo de la PK)
-- Las FK se declaran como CONSTRAINT ... FOREIGN KEY: MySQL ignora el
-- REFERENCES escrito junto a la columna.
-- ---------------------------------------------------------------------

CREATE TABLE hecho_precios (
    id_tiempo     INT           NOT NULL COMMENT 'FK a dim_tiempo, filas de nivel mes.',
    id_territorio INT           NOT NULL,
    id_grupo      INT           NOT NULL,
    indice        DECIMAL(10,3) NULL     COMMENT 'Índice de precios, base 2025 = 100. No aditiva: se agrega con AVG.',
    var_anual     DECIMAL(7,2)  NULL     COMMENT 'Variación anual en %, calculada en el ETL. No aditiva: no se agrega, se recalcula.',
    PRIMARY KEY (id_tiempo, id_territorio, id_grupo),
    KEY ix_precios_territorio (id_territorio),
    KEY ix_precios_grupo (id_grupo),
    CONSTRAINT fk_precios_tiempo     FOREIGN KEY (id_tiempo)     REFERENCES dim_tiempo (id_tiempo),
    CONSTRAINT fk_precios_territorio FOREIGN KEY (id_territorio) REFERENCES dim_territorio (id_territorio),
    CONSTRAINT fk_precios_grupo      FOREIGN KEY (id_grupo)      REFERENCES dim_grupo_gasto (id_grupo)
) ENGINE = InnoDB
  COMMENT = 'IPC (INE 76136). Grano: mes x territorio x grupo de gasto.';

CREATE TABLE hecho_coste_laboral (
    id_tiempo            INT           NOT NULL COMMENT 'FK a dim_tiempo, filas de nivel trimestre.',
    id_territorio        INT           NOT NULL,
    id_sector            INT           NOT NULL,
    coste_salarial_total DECIMAL(10,2) NULL     COMMENT 'Coste salarial medio por trabajador y mes (€). No aditiva: AVG de los trimestres.',
    PRIMARY KEY (id_tiempo, id_territorio, id_sector),
    KEY ix_coste_territorio (id_territorio),
    KEY ix_coste_sector (id_sector),
    CONSTRAINT fk_coste_tiempo     FOREIGN KEY (id_tiempo)     REFERENCES dim_tiempo (id_tiempo),
    CONSTRAINT fk_coste_territorio FOREIGN KEY (id_territorio) REFERENCES dim_territorio (id_territorio),
    CONSTRAINT fk_coste_sector     FOREIGN KEY (id_sector)     REFERENCES dim_sector (id_sector)
) ENGINE = InnoDB
  COMMENT = 'ETCL (INE 6061). Grano: trimestre x territorio x sector.';

CREATE TABLE hecho_gasto_hogares (
    id_tiempo           INT           NOT NULL COMMENT 'FK a dim_tiempo, filas de nivel año.',
    id_territorio       INT           NOT NULL,
    id_grupo            INT           NOT NULL,
    gasto_medio_hogar   DECIMAL(12,2) NULL     COMMENT 'Gasto medio anual por hogar (€). Semiaditiva: SUM entre grupos, AVG entre territorios y años.',
    gasto_medio_persona DECIMAL(12,2) NULL     COMMENT 'Gasto medio anual por persona (€). Semiaditiva: SUM entre grupos, AVG entre territorios y años.',
    pct_gasto           DECIMAL(5,2)  NULL     COMMENT '% del gasto total del hogar. No aditiva: no se agrega, sirve para validar.',
    PRIMARY KEY (id_tiempo, id_territorio, id_grupo),
    KEY ix_gasto_territorio (id_territorio),
    KEY ix_gasto_grupo (id_grupo),
    CONSTRAINT ck_gasto_pct CHECK (pct_gasto BETWEEN 0 AND 100),
    CONSTRAINT fk_gasto_tiempo     FOREIGN KEY (id_tiempo)     REFERENCES dim_tiempo (id_tiempo),
    CONSTRAINT fk_gasto_territorio FOREIGN KEY (id_territorio) REFERENCES dim_territorio (id_territorio),
    CONSTRAINT fk_gasto_grupo      FOREIGN KEY (id_grupo)      REFERENCES dim_grupo_gasto (id_grupo)
) ENGINE = InnoDB
  COMMENT = 'EPF (INE 73991). Grano: año x territorio x grupo de gasto.';
