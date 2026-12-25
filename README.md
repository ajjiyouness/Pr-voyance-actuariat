# Base de prévoyance collective (données simulées)

**Toutes les données sont fictives.** Aucune personne ni entreprise réelle. Les paramètres sont calés sur des statistiques publiques françaises, puis complétés par des hypothèses.

- Survenances : 2021 à 2025. Inventaire : 31/12/2025. Tout ce qui arrive après cette date est inconnu (`date_fin` vide, `statut` « En cours »).
- Une case vide dans un CSV devient `NULL` dans MySQL et `NaN` / `NaT` dans pandas.

## Installation

Placez ce dossier dans `ProjetSQL`, puis dans le terminal normal (pas dans `mysql>`) :

```bash
cd /Users/younessajji/Desktop/ProjectPython/ProjetSQL/prevoyance
mysql --local-infile=1 -u root -p < import_prevoyance.sql
/usr/local/bin/python3 -m pip install -r requirements.txt
/usr/local/bin/python3 demarrage.py
```

L'import crée une base séparée, `prevoyance`. Vos autres bases ne sont pas modifiées. Relancer l'import remplace les tables de `prevoyance`.

## Les 12 tables

| Table | Une ligne = | Colonnes clés |
|---|---|---|
| `entreprises` | une entreprise | `secteur`, `region`, `tranche_effectif`, `effectif_initial` |
| `contrats` | un contrat par entreprise et collège | `franchise_jours`, `taux_ij`, `taux_rente_*`, `taux_capital_deces`, `taux_cotisation_*` |
| `salaries` | un salarié | `sexe`, `date_naissance`, `csp`, `date_sortie`, `motif_sortie` |
| `expositions` | un salarié sur une année | `age`, `exposition` (fraction d'année couverte), `salaire_annuel`, `salaire_periode` |
| `cotisations` | un contrat sur une année | `masse_salariale`, `cotisation_deces`, `_incapacite`, `_invalidite` |
| `arrets` | un arrêt de travail | `date_debut`, `date_fin`, `motif`, `motif_fin`, `ij_complementaire` (par jour), `statut` |
| `invalidites` | une invalidité, liée à un arrêt | `categorie` (1, 2, 3), `rente_annuelle`, `date_fin`, `statut` |
| `deces` | un décès | `cause`, `capital_du`, `date_declaration`, `date_reglement`, `id_arret` (si décès en arrêt ou invalidité) |
| `rentes_education` | un enfant bénéficiaire | `rente_annuelle`, `date_fin_prevue` (25 ans) |
| `prestations` | un paiement | `garantie`, `id_sinistre`, `date_survenance`, `date_paiement`, `montant` |
| `parametres_annuels` | une année | PMSS, PASS, SMIC (au 1er janvier), plafond des IJSS |
| `table_mortalite` | un sexe et un âge | `qx`, probabilité annuelle de décès, population générale |

`prestations.id_sinistre` dépend de `garantie` :

| garantie | id_sinistre renvoie à |
|---|---|
| Indemnités journalières | `arrets.id_arret` |
| Rente d'invalidité | `invalidites.id_invalidite` |
| Capital décès | `deces.id_deces` |
| Rente éducation | `rentes_education.id_rente` |

## Points à connaître

- `age` = année - année de naissance, partout. Les taux arrêts / exposition sont donc cohérents.
- La date de survenance d'une invalidité est celle du début de l'arrêt, comme pour un provisionnement par survenance.
- Un arrêt plus court que la franchise n'est pas indemnisé : `ij_complementaire` est vide.
- Un arrêt plus long que la franchise mais sans `date_declaration` n'est pas encore connu de l'assureur (tardif). Même logique pour les décès et invalidités.
- Après la résiliation d'un contrat, les sinistres déjà survenus continuent d'être payés.
- `corrige_charge_ultime.csv` donne le coût final simulé, paiements après 2025 compris. **Ne l'ouvrez qu'après avoir fait votre provisionnement**, pour comparer. Pour la rente éducation, l'année de survenance est celle du décès.
- `parametres_annuels.plafond_ijss_en_smic` vaut 1,8. Pour les arrêts débutant à partir du 01/04/2025, le plafond est de 1,4 SMIC.

## Calage

| Indicateur | Référence publique | Base simulée |
|---|---|---|
| Taux d'absentéisme | 4,3 % (Malakoff Humanis 2025), 4,8 % (AXA 2025), 4,95 % (WTW 2025) | 4,9 % en 2025 |
| Taux cadres / non-cadres | 2,6 % / 4,8 % (Malakoff Humanis), 2,6 % / 5,7 % (AXA) | 2,6 % / environ 5,3 % sur 2021-2025 |
| Salariés avec au moins un arrêt dans l'année | 30,6 % (Malakoff Humanis) | 30,2 % |
| Durée moyenne d'un arrêt | 23,7 j (Malakoff Humanis), 38 j (WTW) | 31,6 j |
| Arrêts de plus de 60 jours | 9,4 % des arrêts, 63,8 % des jours (Malakoff Humanis) | 10,1 % et 68,3 % |
| Troubles psychiques parmi les arrêts longs | 37,8 % (Malakoff Humanis), 38 % (AXA) | 35,7 % |
| Nouvelles invalidités, catégories 1 / 2 / 3 | 34 % / 56 % / moins de 1 %, plus 10 % autres (DREES 2023) | 35 % / 63 % / 2 % |

2021 affiche un absentéisme plus faible (3,0 %) car les arrêts commencés avant 2021 ne sont pas dans la base.

**Hypothèses de ma part, sans source directe :** incidence de l'invalidité, mortalité en arrêt et en invalidité, turnover, garanties des contrats, délais de déclaration et de paiement, répartition des arrêts courts par motif, et cotisations (fixées pour viser environ 80 % de charge ultime / cotisations).

## Simplifications

Pas de revalorisation des rentes, pas de taux d'actualisation, pas de temps partiel thérapeutique, pas de maternité ni de portabilité, IJSS versées pendant tout l'arrêt, rentes d'invalidité arrêtées à 62 ans, maintien de salaire de l'employeur ignoré. Cette base sert à apprendre : elle ne convient ni à un tarif ni à des provisions réels. Les tables réglementaires du BCAC ne sont pas incluses.

## Sources

- Mortalité 2020-2022 : [INED / Insee](https://ined.fr/en/everything_about_population/data/france/deaths-causes-mortality/mortality-tables), valeurs publiées tous les 5 ans puis interpolées
- Mortalité par catégorie sociale : [Insee Première 2005](https://www.insee.fr/fr/statistiques/8220688)
- Salaires 2024 (ordres de grandeur) : [Insee Première 2079](https://www.insee.fr/fr/statistiques/fichier/8657156/ip2079.pdf)
- Absentéisme : [Malakoff Humanis](https://newsroom.malakoffhumanis.com/download-pdf/6a26d83cd5254e219402be7d), [AXA Datascope 2026](https://media.axa.fr/content/dam/axa-fr/image/espace-presse/2026/datascope-2026/Etude%20d%C3%A9taill%C3%A9e%20Datascope%202026.pdf), [WTW 2026](https://www.wtwco.com/fr-fr/insights/2026/10/barometre-absenteisme-wtw-2026-taux-dabsenteisme-chiffres-cles-et-tendances-rh)
- Arrêts maladie : [DREES, Études et Résultats 1321](https://drees.solidarites-sante.gouv.fr/sites/default/files/2024-12/ER1321.pdf)
- Invalidité : [DREES, fiche 24](https://drees.solidarites-sante.gouv.fr/sites/default/files/2025-07/Fiche%2024%20-%20Le%20profil%20des%20b%C3%A9n%C3%A9ficiaires%20d%27une%20pension%20d%27invalidit%C3%A9.pdf)
- PMSS : [Apicil](https://pro.apicil.com/prevoyance/pmss-2026/)
- Indemnités journalières : [Service-Public](https://www.service-public.gouv.fr/particuliers/vosdroits/F3053)

Les montants du SMIC et le plafond des IJ d'accident du travail viennent de mes connaissances, sans vérification en ligne.
