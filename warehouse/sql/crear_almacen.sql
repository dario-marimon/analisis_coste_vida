-- MySQL Workbench Forward Engineering

SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0;
SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0;
SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='ONLY_FULL_GROUP_BY,STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION';

-- -----------------------------------------------------
-- Schema apd_coste_vida
-- -----------------------------------------------------
CREATE SCHEMA IF NOT EXISTS `apd_coste_vida` DEFAULT CHARACTER SET utf8mb4 ;
USE `apd_coste_vida` ;

-- -----------------------------------------------------
-- Table `apd_coste_vida`.`dim_tiempo`
-- -----------------------------------------------------
DROP TABLE IF EXISTS `apd_coste_vida`.`dim_tiempo` ;

CREATE TABLE IF NOT EXISTS `apd_coste_vida`.`dim_tiempo` (
  `id_tiempo` INT NOT NULL AUTO_INCREMENT,
  `nivel` VARCHAR(9) NOT NULL,
  `anio` SMALLINT NOT NULL,
  `trimestre` SMALLINT NULL,
  `mes` SMALLINT NULL,
  `etiqueta_periodo` VARCHAR(60) NULL,
  PRIMARY KEY (`id_tiempo`),
  UNIQUE INDEX `uq_tiempo_periodo` (`nivel` ASC, `anio` ASC, (IFNULL(`trimestre`, 0)) ASC, (IFNULL(`mes`, 0)) ASC) VISIBLE,
  CONSTRAINT `ck_tiempo_nivel` CHECK (`nivel` IN ('mes', 'trimestre', 'año')),
  CONSTRAINT `ck_tiempo_anio` CHECK (`anio` BETWEEN 1900 AND 2100),
  CONSTRAINT `ck_tiempo_trimestre` CHECK (`trimestre` BETWEEN 1 AND 4),
  CONSTRAINT `ck_tiempo_mes` CHECK (`mes` BETWEEN 1 AND 12),
  CONSTRAINT `ck_tiempo_nivel_coherente` CHECK (
       (`nivel` = 'año' AND `trimestre` IS NULL AND `mes` IS NULL)
    OR (`nivel` = 'trimestre' AND `trimestre` IS NOT NULL AND `mes` IS NULL)
    OR (`nivel` = 'mes' AND `trimestre` IS NOT NULL AND `mes` IS NOT NULL AND `trimestre` = (`mes` + 2) DIV 3)))
ENGINE = InnoDB
COMMENT = 'Tiempo en tres niveles: mes, trimestre y año.';


-- -----------------------------------------------------
-- Table `apd_coste_vida`.`dim_territorio`
-- -----------------------------------------------------
DROP TABLE IF EXISTS `apd_coste_vida`.`dim_territorio` ;

CREATE TABLE IF NOT EXISTS `apd_coste_vida`.`dim_territorio` (
  `id_territorio` INT NOT NULL AUTO_INCREMENT,
  `nombre` VARCHAR(60) NOT NULL,
  `nivel` VARCHAR(8) NOT NULL,
  `cod_ine` CHAR(2) NULL,
  `cod_iso` VARCHAR(6) NULL,
  `cod_nuts` VARCHAR(5) NULL,
  `qid_wikidata` VARCHAR(12) NULL,
  `capital` VARCHAR(80) NULL,
  `superficie` DECIMAL(9,2) NULL,
  `lat` DECIMAL(8,5) NULL,
  `lon` DECIMAL(8,5) NULL,
  PRIMARY KEY (`id_territorio`),
  UNIQUE INDEX `uq_territorio_nombre` (`nombre` ASC) VISIBLE,
  UNIQUE INDEX `uq_territorio_ine` (`cod_ine` ASC) VISIBLE,
  UNIQUE INDEX `uq_territorio_iso` (`cod_iso` ASC) VISIBLE,
  UNIQUE INDEX `uq_territorio_nuts` (`cod_nuts` ASC) VISIBLE,
  UNIQUE INDEX `uq_territorio_wikidata` (`qid_wikidata` ASC) VISIBLE,
  CONSTRAINT `ck_territorio_nivel` CHECK (`nivel` IN ('CCAA', 'Nacional')),
  CONSTRAINT `ck_territorio_superficie` CHECK (`superficie` > 0),
  CONSTRAINT `ck_territorio_lat` CHECK (`lat` BETWEEN -90 AND 90),
  CONSTRAINT `ck_territorio_lon` CHECK (`lon` BETWEEN -180 AND 180))
ENGINE = InnoDB
COMMENT = 'Comunidades autónomas y total nacional.';


-- -----------------------------------------------------
-- Table `apd_coste_vida`.`dim_grupo_gasto`
-- -----------------------------------------------------
DROP TABLE IF EXISTS `apd_coste_vida`.`dim_grupo_gasto` ;

CREATE TABLE IF NOT EXISTS `apd_coste_vida`.`dim_grupo_gasto` (
  `id_grupo` INT NOT NULL AUTO_INCREMENT,
  `cod_grupo` CHAR(2) NOT NULL,
  `nombre_grupo` VARCHAR(120) NOT NULL,
  PRIMARY KEY (`id_grupo`),
  UNIQUE INDEX `uq_grupo_cod` (`cod_grupo` ASC) VISIBLE)
ENGINE = InnoDB
COMMENT = 'Grupos de gasto ECOICOP.';


-- -----------------------------------------------------
-- Table `apd_coste_vida`.`dim_sector`
-- -----------------------------------------------------
DROP TABLE IF EXISTS `apd_coste_vida`.`dim_sector` ;

CREATE TABLE IF NOT EXISTS `apd_coste_vida`.`dim_sector` (
  `id_sector` INT NOT NULL AUTO_INCREMENT,
  `cod_sector` VARCHAR(10) NOT NULL,
  `nombre_sector` VARCHAR(60) NOT NULL,
  PRIMARY KEY (`id_sector`),
  UNIQUE INDEX `uq_sector_cod` (`cod_sector` ASC) VISIBLE)
ENGINE = InnoDB
COMMENT = 'Sectores de la ETCL.';


-- -----------------------------------------------------
-- Table `apd_coste_vida`.`hecho_precios`
-- -----------------------------------------------------
DROP TABLE IF EXISTS `apd_coste_vida`.`hecho_precios` ;

CREATE TABLE IF NOT EXISTS `apd_coste_vida`.`hecho_precios` (
  `id_tiempo` INT NOT NULL,
  `id_territorio` INT NOT NULL,
  `id_grupo` INT NOT NULL,
  `indice` DECIMAL(10,3) NULL COMMENT 'Base 2025 = 100. No aditiva (AVG).',
  `var_anual` DECIMAL(7,2) NULL COMMENT 'Variación anual en %, calculada en el ETL.',
  PRIMARY KEY (`id_tiempo`, `id_territorio`, `id_grupo`),
  INDEX `ix_precios_territorio` (`id_territorio` ASC) VISIBLE,
  INDEX `ix_precios_grupo` (`id_grupo` ASC) VISIBLE,
  CONSTRAINT `fk_precios_tiempo`
    FOREIGN KEY (`id_tiempo`)
    REFERENCES `apd_coste_vida`.`dim_tiempo` (`id_tiempo`)
    ON DELETE NO ACTION
    ON UPDATE NO ACTION,
  CONSTRAINT `fk_precios_territorio`
    FOREIGN KEY (`id_territorio`)
    REFERENCES `apd_coste_vida`.`dim_territorio` (`id_territorio`)
    ON DELETE NO ACTION
    ON UPDATE NO ACTION,
  CONSTRAINT `fk_precios_grupo`
    FOREIGN KEY (`id_grupo`)
    REFERENCES `apd_coste_vida`.`dim_grupo_gasto` (`id_grupo`)
    ON DELETE NO ACTION
    ON UPDATE NO ACTION)
ENGINE = InnoDB
COMMENT = 'IPC. Grano: mes x territorio x grupo.';


-- -----------------------------------------------------
-- Table `apd_coste_vida`.`hecho_coste_laboral`
-- -----------------------------------------------------
DROP TABLE IF EXISTS `apd_coste_vida`.`hecho_coste_laboral` ;

CREATE TABLE IF NOT EXISTS `apd_coste_vida`.`hecho_coste_laboral` (
  `id_tiempo` INT NOT NULL,
  `id_territorio` INT NOT NULL,
  `id_sector` INT NOT NULL,
  `coste_salarial_total` DECIMAL(10,2) NULL COMMENT '€ por trabajador y mes. No aditiva (AVG).',
  PRIMARY KEY (`id_tiempo`, `id_territorio`, `id_sector`),
  INDEX `ix_coste_territorio` (`id_territorio` ASC) VISIBLE,
  INDEX `ix_coste_sector` (`id_sector` ASC) VISIBLE,
  CONSTRAINT `fk_coste_tiempo`
    FOREIGN KEY (`id_tiempo`)
    REFERENCES `apd_coste_vida`.`dim_tiempo` (`id_tiempo`)
    ON DELETE NO ACTION
    ON UPDATE NO ACTION,
  CONSTRAINT `fk_coste_territorio`
    FOREIGN KEY (`id_territorio`)
    REFERENCES `apd_coste_vida`.`dim_territorio` (`id_territorio`)
    ON DELETE NO ACTION
    ON UPDATE NO ACTION,
  CONSTRAINT `fk_coste_sector`
    FOREIGN KEY (`id_sector`)
    REFERENCES `apd_coste_vida`.`dim_sector` (`id_sector`)
    ON DELETE NO ACTION
    ON UPDATE NO ACTION)
ENGINE = InnoDB
COMMENT = 'ETCL. Grano: trimestre x territorio x sector.';


-- -----------------------------------------------------
-- Table `apd_coste_vida`.`hecho_gasto_hogares`
-- -----------------------------------------------------
DROP TABLE IF EXISTS `apd_coste_vida`.`hecho_gasto_hogares` ;

CREATE TABLE IF NOT EXISTS `apd_coste_vida`.`hecho_gasto_hogares` (
  `id_tiempo` INT NOT NULL,
  `id_territorio` INT NOT NULL,
  `id_grupo` INT NOT NULL,
  `gasto_medio_hogar` DECIMAL(12,2) NULL COMMENT '€ por hogar y año. Semiaditiva (SUM entre grupos).',
  `gasto_medio_persona` DECIMAL(12,2) NULL COMMENT '€ por persona y año. Semiaditiva (SUM entre grupos).',
  `pct_gasto` DECIMAL(5,2) NULL,
  PRIMARY KEY (`id_tiempo`, `id_territorio`, `id_grupo`),
  INDEX `ix_gasto_territorio` (`id_territorio` ASC) VISIBLE,
  INDEX `ix_gasto_grupo` (`id_grupo` ASC) VISIBLE,
  CONSTRAINT `ck_gasto_pct` CHECK (`pct_gasto` BETWEEN 0 AND 100),
  CONSTRAINT `fk_gasto_tiempo`
    FOREIGN KEY (`id_tiempo`)
    REFERENCES `apd_coste_vida`.`dim_tiempo` (`id_tiempo`)
    ON DELETE NO ACTION
    ON UPDATE NO ACTION,
  CONSTRAINT `fk_gasto_territorio`
    FOREIGN KEY (`id_territorio`)
    REFERENCES `apd_coste_vida`.`dim_territorio` (`id_territorio`)
    ON DELETE NO ACTION
    ON UPDATE NO ACTION,
  CONSTRAINT `fk_gasto_grupo`
    FOREIGN KEY (`id_grupo`)
    REFERENCES `apd_coste_vida`.`dim_grupo_gasto` (`id_grupo`)
    ON DELETE NO ACTION
    ON UPDATE NO ACTION)
ENGINE = InnoDB
COMMENT = 'EPF. Grano: año x territorio x grupo.';


SET SQL_MODE=@OLD_SQL_MODE;
SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS;
SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS;
