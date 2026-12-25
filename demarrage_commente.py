"""
Premières analyses de la base prévoyance (données simulées), version commentée.
À placer dans le dossier prevoyance, à côté du dossier donnees.
"""

# =============================================================================
# ÉTAPE 0 : PRÉPARATION
# =============================================================================

# Les bibliothèques utilisées
from pathlib import Path                    # gérer les chemins de fichiers
import pandas as pd                         # manipuler les tableaux
from lifelines import KaplanMeierFitter     # étudier des durées

# Dossier des CSV : on part de l'emplacement de ce script
DOSSIER = Path(__file__).parent / "donnees"

# Date d'inventaire : tout ce qui arrive après est inconnu
INVENTAIRE = pd.Timestamp("2025-12-31")

# Lecture des 4 tables utiles.
# parse_dates transforme le texte "2024-03-15" en vraie date, pour pouvoir calculer des durées.
expo = pd.read_csv(DOSSIER / "expositions.csv")
arrets = pd.read_csv(DOSSIER / "arrets.csv", parse_dates=["date_debut", "date_fin"])
cotis = pd.read_csv(DOSSIER / "cotisations.csv")
prest = pd.read_csv(DOSSIER / "prestations.csv", parse_dates=["date_survenance", "date_paiement"])


# =============================================================================
# ANALYSE 1 : FRÉQUENCE DES ARRÊTS PAR ÂGE
# Question : combien d'arrêts par salarié et par an, selon l'âge ?
# =============================================================================

# Étape 1.1 : définir les tranches d'âge (0-29, 30-39, etc.)
bornes = [0, 29, 39, 49, 59, 100]
noms = ["< 30", "30-39", "40-49", "50-59", "60 +"]

# Étape 1.2 : ranger chaque ligne dans sa tranche, avec pd.cut
expo["tranche"] = pd.cut(expo["age"], bornes, labels=noms)
arrets["tranche"] = pd.cut(arrets["age_debut"], bornes, labels=noms)

# Étape 1.3 : compter les arrêts de chaque tranche (le numérateur)
nb_arrets = arrets.groupby("tranche", observed=True).size()

# Étape 1.4 : additionner l'exposition de chaque tranche (le dénominateur).
# Un salarié présent 6 mois compte pour 0,5 : on ne divise donc pas par le nombre de salariés.
exposition = expo.groupby("tranche", observed=True)["exposition"].sum()

# Étape 1.5 : fréquence = nombre d'arrêts / exposition
frequence = nb_arrets / exposition
print("\n1. Nombre d'arrêts par salarié et par an")
print(frequence.round(3))

# INTERPRÉTATION
# La fréquence baisse avec l'âge : 0,65 arrêt par an avant 30 ans, contre 0,44 à partir de 60 ans.
# Cela ne veut pas dire que les seniors coûtent moins cher : leurs arrêts sont moins nombreux,
# mais plus longs. Il faut toujours regarder la fréquence ET la durée.


# =============================================================================
# ANALYSE 2 : MAINTIEN EN ARRÊT (KAPLAN-MEIER)
# Question : quelle est la probabilité d'être encore en arrêt après X jours ?
# =============================================================================

# Étape 2.1 : calculer la durée de chaque arrêt.
# Si l'arrêt est en cours (date_fin vide), on compte jusqu'à l'inventaire, grâce à fillna.
arrets["duree"] = (arrets["date_fin"].fillna(INVENTAIRE) - arrets["date_debut"]).dt.days + 1

# Étape 2.2 : indiquer si l'arrêt est terminé (True) ou encore en cours (False).
# Un arrêt en cours est dit « censuré » : on sait qu'il dure AU MOINS ce temps-là.
arrets["termine"] = arrets["date_fin"].notna()

# Étape 2.3 : estimer la courbe de maintien
km = KaplanMeierFitter()
km.fit(arrets["duree"], arrets["termine"])

# Étape 2.4 : lire la probabilité à quelques durées clés
print("\n2. Probabilité d'être encore en arrêt après...")
for jours in (30, 90, 180, 365, 730):
    print(f"   {jours:>4} jours : {km.predict(jours):.2%}")

# INTERPRÉTATION
# La plupart des arrêts sont courts : après 30 jours, il n'en reste que 20 %, et 8 % après 90 jours.
# Le choix de la franchise est donc décisif : avec 90 jours, l'assureur n'indemnise que 8 % des
# arrêts environ, mais ce sont les plus longs et les plus coûteux. Moins de 2 % dépassent un an.
# Supprimer les arrêts en cours fausserait le résultat : on enlèverait surtout des arrêts longs.


# =============================================================================
# ANALYSE 3 : PROVISIONNEMENT (TRIANGLE ET CHAIN LADDER)
# Question : combien reste-t-il à payer sur les arrêts déjà survenus ?
# =============================================================================

# Étape 3.1 : garder seulement les indemnités journalières
ij = prest[prest["garantie"] == "Indemnités journalières"].copy()

# Étape 3.2 : calculer l'année de survenance (début de l'arrêt)
# et l'année de développement (0 = payé la même année, 1 = l'année suivante...)
ij["surv"] = ij["date_survenance"].dt.year
ij["dev"] = ij["date_paiement"].dt.year - ij["surv"]

# Étape 3.3 : construire le triangle, puis cumuler les paiements de gauche à droite
triangle = ij.pivot_table(index="surv", columns="dev", values="montant", aggfunc="sum")
triangle = triangle.cumsum(axis=1)
print("\n3. Triangle cumulé des paiements (euros)")
print(triangle.round(0))

# Étape 3.4 : compléter les cases vides, colonne par colonne
complet = triangle.copy()
print("\n   Facteurs de développement")
for d in range(1, triangle.shape[1]):
    # Années pour lesquelles la colonne d est déjà connue
    connus = triangle[d].notna()
    # Facteur = total de la colonne d / total de la colonne précédente, sur ces mêmes années
    facteur = triangle.loc[connus, d].sum() / triangle.loc[connus, d - 1].sum()
    print(f"   année {d - 1} vers année {d} : {facteur:.3f}")
    # Case manquante = case de gauche x facteur
    complet[d] = complet[d].fillna(complet[d - 1] * facteur)

# Étape 3.5 : reste à payer = coût final estimé - déjà payé
ultime = complet.iloc[:, -1]                    # dernière colonne du triangle complété
paye = triangle.ffill(axis=1).iloc[:, -1]       # dernier montant connu de chaque ligne
reste = ultime - paye
print("\n   Reste à payer estimé (euros)")
print(reste.round(0))
print(f"   Total : {reste.sum():,.0f}".replace(",", " "))

# INTERPRÉTATION
# Les paiements s'étalent sur plusieurs années : le cumul est multiplié par 2,8 environ entre la
# première et la deuxième année. Il resterait environ 4,4 M€ à payer, dont 3,4 M€ pour 2025, l'année
# la plus récente. C'est aussi l'estimation la plus fragile : elle repose sur une seule valeur connue.
# Chain Ladder suppose que le rythme des paiements passés va se répéter, et le script suppose
# qu'il n'y a plus rien à payer après l'année 3.


# =============================================================================
# ANALYSE 4 : PRESTATIONS PAYÉES / COTISATIONS
# Question : le portefeuille est-il rentable ?
# =============================================================================

# Étape 4.1 : additionner les 3 colonnes de cotisations (décès, incapacité, invalidité)
total_cotisations = cotis.filter(like="cotisation_").sum().sum()

# Étape 4.2 : additionner tous les paiements
total_prestations = prest["montant"].sum()

# Étape 4.3 : calculer le ratio
ratio = total_prestations / total_cotisations
print(f"\n4. Prestations payées / cotisations : {ratio:.1%}")

# INTERPRÉTATION
# Pour 100 € de cotisations, l'assureur a déjà versé environ 41 €. Le contrat semble très rentable,
# mais c'est trompeur : les rentes d'invalidité peuvent durer jusqu'à 62 ans et ne font que commencer.
# Pour juger la rentabilité, il faut ajouter les provisions (analyse 3, et la même démarche pour
# l'invalidité et le décès), puis les frais de l'assureur.
