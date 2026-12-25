-- Base SIMULEE de prevoyance collective (inventaire au 31/12/2025)
-- A lancer depuis le dossier prevoyance :  mysql --local-infile=1 -u root -p < import_prevoyance.sql
-- Cree une base separee : vos autres bases (demotest1...) ne sont pas touchees.
-- Relancer ce script remplace les tables de la base prevoyance.

CREATE DATABASE IF NOT EXISTS prevoyance CHARACTER SET utf8mb4;
USE prevoyance;
SET GLOBAL local_infile = 1;

DROP TABLE IF EXISTS prestations, rentes_education, deces, invalidites, arrets, cotisations, expositions, salaries, contrats, entreprises, table_mortalite, parametres_annuels;

CREATE TABLE parametres_annuels (
    annee INT PRIMARY KEY,
    pmss DECIMAL(10,2) NOT NULL,
    pass_annuel DECIMAL(10,2) NOT NULL,
    smic_mensuel_brut DECIMAL(10,2) NOT NULL,
    plafond_ijss_en_smic DECIMAL(4,2) NOT NULL
);
LOAD DATA LOCAL INFILE 'donnees/parametres_annuels.csv'
INTO TABLE parametres_annuels
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(annee, pmss, pass_annuel, smic_mensuel_brut, plafond_ijss_en_smic);

CREATE TABLE table_mortalite (
    sexe CHAR(1) NOT NULL,
    age INT NOT NULL,
    qx DECIMAL(9,6) NOT NULL,
    PRIMARY KEY (sexe, age)
);
LOAD DATA LOCAL INFILE 'donnees/table_mortalite.csv'
INTO TABLE table_mortalite
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(sexe, age, qx);

CREATE TABLE entreprises (
    id_entreprise INT PRIMARY KEY,
    secteur VARCHAR(50) NOT NULL,
    region VARCHAR(50) NOT NULL,
    tranche_effectif VARCHAR(20) NOT NULL,
    effectif_initial INT NOT NULL
);
LOAD DATA LOCAL INFILE 'donnees/entreprises.csv'
INTO TABLE entreprises
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(id_entreprise, secteur, region, tranche_effectif, effectif_initial);

CREATE TABLE contrats (
    id_contrat INT PRIMARY KEY,
    id_entreprise INT NOT NULL,
    college VARCHAR(20) NOT NULL,
    date_effet DATE NOT NULL,
    date_resiliation DATE,
    franchise_jours INT NOT NULL,
    taux_ij DECIMAL(5,3) NOT NULL,
    taux_rente_cat1 DECIMAL(5,3) NOT NULL,
    taux_rente_cat2_3 DECIMAL(5,3) NOT NULL,
    taux_capital_deces DECIMAL(5,2) NOT NULL,
    majoration_enfant DECIMAL(5,2) NOT NULL,
    taux_rente_education DECIMAL(5,3) NOT NULL,
    taux_cotisation_deces DECIMAL(8,5) NOT NULL,
    taux_cotisation_incapacite DECIMAL(8,5) NOT NULL,
    taux_cotisation_invalidite DECIMAL(8,5) NOT NULL,
    FOREIGN KEY (id_entreprise) REFERENCES entreprises (id_entreprise)
);
LOAD DATA LOCAL INFILE 'donnees/contrats.csv'
INTO TABLE contrats
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(id_contrat, id_entreprise, college, date_effet, @date_resiliation, franchise_jours, taux_ij, taux_rente_cat1, taux_rente_cat2_3, taux_capital_deces, majoration_enfant, taux_rente_education, taux_cotisation_deces, taux_cotisation_incapacite, taux_cotisation_invalidite)
SET date_resiliation = NULLIF(@date_resiliation, '');

CREATE TABLE salaries (
    id_salarie INT PRIMARY KEY,
    id_contrat INT NOT NULL,
    sexe CHAR(1) NOT NULL,
    date_naissance DATE NOT NULL,
    csp VARCHAR(40) NOT NULL,
    situation_familiale VARCHAR(20) NOT NULL,
    nb_enfants INT NOT NULL,
    date_embauche DATE NOT NULL,
    date_sortie DATE,
    motif_sortie VARCHAR(40),
    FOREIGN KEY (id_contrat) REFERENCES contrats (id_contrat)
);
LOAD DATA LOCAL INFILE 'donnees/salaries.csv'
INTO TABLE salaries
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(id_salarie, id_contrat, sexe, date_naissance, csp, situation_familiale, nb_enfants, date_embauche, @date_sortie, @motif_sortie)
SET date_sortie = NULLIF(@date_sortie, ''), motif_sortie = NULLIF(@motif_sortie, '');

CREATE TABLE expositions (
    id_salarie INT NOT NULL,
    id_contrat INT NOT NULL,
    annee INT NOT NULL,
    age INT NOT NULL,
    exposition DECIMAL(6,4) NOT NULL,
    salaire_annuel DECIMAL(12,2) NOT NULL,
    salaire_periode DECIMAL(12,2) NOT NULL,
    PRIMARY KEY (id_salarie, annee),
    FOREIGN KEY (id_salarie) REFERENCES salaries (id_salarie),
    FOREIGN KEY (id_contrat) REFERENCES contrats (id_contrat)
);
LOAD DATA LOCAL INFILE 'donnees/expositions.csv'
INTO TABLE expositions
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(id_salarie, id_contrat, annee, age, exposition, salaire_annuel, salaire_periode);

CREATE TABLE cotisations (
    id_contrat INT NOT NULL,
    annee INT NOT NULL,
    effectif_moyen DECIMAL(10,2) NOT NULL,
    masse_salariale DECIMAL(14,2) NOT NULL,
    cotisation_deces DECIMAL(12,2) NOT NULL,
    cotisation_incapacite DECIMAL(12,2) NOT NULL,
    cotisation_invalidite DECIMAL(12,2) NOT NULL,
    PRIMARY KEY (id_contrat, annee),
    FOREIGN KEY (id_contrat) REFERENCES contrats (id_contrat)
);
LOAD DATA LOCAL INFILE 'donnees/cotisations.csv'
INTO TABLE cotisations
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(id_contrat, annee, effectif_moyen, masse_salariale, cotisation_deces, cotisation_incapacite, cotisation_invalidite);

CREATE TABLE arrets (
    id_arret INT PRIMARY KEY,
    id_salarie INT NOT NULL,
    id_contrat INT NOT NULL,
    date_debut DATE NOT NULL,
    date_fin DATE,
    age_debut INT NOT NULL,
    origine VARCHAR(60) NOT NULL,
    motif VARCHAR(50) NOT NULL,
    motif_fin VARCHAR(40),
    franchise_jours INT NOT NULL,
    salaire_reference DECIMAL(12,2) NOT NULL,
    ij_complementaire DECIMAL(10,2),
    date_declaration DATE,
    statut VARCHAR(10) NOT NULL,
    FOREIGN KEY (id_salarie) REFERENCES salaries (id_salarie),
    FOREIGN KEY (id_contrat) REFERENCES contrats (id_contrat)
);
LOAD DATA LOCAL INFILE 'donnees/arrets.csv'
INTO TABLE arrets
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(id_arret, id_salarie, id_contrat, date_debut, @date_fin, age_debut, origine, motif, @motif_fin, franchise_jours, salaire_reference, @ij_complementaire, @date_declaration, statut)
SET date_fin = NULLIF(@date_fin, ''), motif_fin = NULLIF(@motif_fin, ''), ij_complementaire = NULLIF(@ij_complementaire, ''), date_declaration = NULLIF(@date_declaration, '');

CREATE TABLE invalidites (
    id_invalidite INT PRIMARY KEY,
    id_arret INT NOT NULL,
    id_salarie INT NOT NULL,
    id_contrat INT NOT NULL,
    date_invalidite DATE NOT NULL,
    age_invalidite INT NOT NULL,
    categorie INT NOT NULL,
    salaire_reference DECIMAL(12,2) NOT NULL,
    pension_ss_annuelle DECIMAL(12,2) NOT NULL,
    rente_annuelle DECIMAL(12,2) NOT NULL,
    date_declaration DATE,
    date_fin DATE,
    motif_fin VARCHAR(40),
    statut VARCHAR(10) NOT NULL,
    FOREIGN KEY (id_arret) REFERENCES arrets (id_arret),
    FOREIGN KEY (id_salarie) REFERENCES salaries (id_salarie),
    FOREIGN KEY (id_contrat) REFERENCES contrats (id_contrat)
);
LOAD DATA LOCAL INFILE 'donnees/invalidites.csv'
INTO TABLE invalidites
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(id_invalidite, id_arret, id_salarie, id_contrat, date_invalidite, age_invalidite, categorie, salaire_reference, pension_ss_annuelle, rente_annuelle, @date_declaration, @date_fin, @motif_fin, statut)
SET date_declaration = NULLIF(@date_declaration, ''), date_fin = NULLIF(@date_fin, ''), motif_fin = NULLIF(@motif_fin, '');

CREATE TABLE deces (
    id_deces INT PRIMARY KEY,
    id_salarie INT NOT NULL,
    id_contrat INT NOT NULL,
    id_arret INT,
    date_deces DATE NOT NULL,
    age_deces INT NOT NULL,
    cause VARCHAR(40) NOT NULL,
    salaire_reference DECIMAL(12,2) NOT NULL,
    capital_du DECIMAL(12,2) NOT NULL,
    date_declaration DATE,
    date_reglement DATE,
    FOREIGN KEY (id_arret) REFERENCES arrets (id_arret),
    FOREIGN KEY (id_salarie) REFERENCES salaries (id_salarie),
    FOREIGN KEY (id_contrat) REFERENCES contrats (id_contrat)
);
LOAD DATA LOCAL INFILE 'donnees/deces.csv'
INTO TABLE deces
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(id_deces, id_salarie, id_contrat, @id_arret, date_deces, age_deces, cause, salaire_reference, capital_du, @date_declaration, @date_reglement)
SET id_arret = NULLIF(@id_arret, ''), date_declaration = NULLIF(@date_declaration, ''), date_reglement = NULLIF(@date_reglement, '');

CREATE TABLE rentes_education (
    id_rente INT PRIMARY KEY,
    id_deces INT NOT NULL,
    date_naissance_enfant DATE NOT NULL,
    date_debut DATE NOT NULL,
    date_fin_prevue DATE NOT NULL,
    rente_annuelle DECIMAL(12,2) NOT NULL,
    FOREIGN KEY (id_deces) REFERENCES deces (id_deces)
);
LOAD DATA LOCAL INFILE 'donnees/rentes_education.csv'
INTO TABLE rentes_education
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(id_rente, id_deces, date_naissance_enfant, date_debut, date_fin_prevue, rente_annuelle);

CREATE TABLE prestations (
    id_prestation INT PRIMARY KEY,
    garantie VARCHAR(40) NOT NULL,
    id_sinistre INT NOT NULL,
    id_contrat INT NOT NULL,
    date_survenance DATE NOT NULL,
    periode_debut DATE,
    periode_fin DATE,
    date_paiement DATE NOT NULL,
    montant DECIMAL(12,2) NOT NULL,
    FOREIGN KEY (id_contrat) REFERENCES contrats (id_contrat),
    INDEX (garantie, id_sinistre)
);
LOAD DATA LOCAL INFILE 'donnees/prestations.csv'
INTO TABLE prestations
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(id_prestation, garantie, id_sinistre, id_contrat, date_survenance, @periode_debut, @periode_fin, date_paiement, montant)
SET periode_debut = NULLIF(@periode_debut, ''), periode_fin = NULLIF(@periode_fin, '');

SET GLOBAL local_infile = 0;

-- Controle : nombre de lignes par table
SELECT 'parametres_annuels' AS nom_table, COUNT(*) AS nb_lignes FROM parametres_annuels
UNION ALL SELECT 'table_mortalite' AS nom_table, COUNT(*) AS nb_lignes FROM table_mortalite
UNION ALL SELECT 'entreprises' AS nom_table, COUNT(*) AS nb_lignes FROM entreprises
UNION ALL SELECT 'contrats' AS nom_table, COUNT(*) AS nb_lignes FROM contrats
UNION ALL SELECT 'salaries' AS nom_table, COUNT(*) AS nb_lignes FROM salaries
UNION ALL SELECT 'expositions' AS nom_table, COUNT(*) AS nb_lignes FROM expositions
UNION ALL SELECT 'cotisations' AS nom_table, COUNT(*) AS nb_lignes FROM cotisations
UNION ALL SELECT 'arrets' AS nom_table, COUNT(*) AS nb_lignes FROM arrets
UNION ALL SELECT 'invalidites' AS nom_table, COUNT(*) AS nb_lignes FROM invalidites
UNION ALL SELECT 'deces' AS nom_table, COUNT(*) AS nb_lignes FROM deces
UNION ALL SELECT 'rentes_education' AS nom_table, COUNT(*) AS nb_lignes FROM rentes_education
UNION ALL SELECT 'prestations' AS nom_table, COUNT(*) AS nb_lignes FROM prestations;
