"""Premières analyses de la base prévoyance (données simulées)."""
from pathlib import Path
import pandas as pd
from lifelines import KaplanMeierFitter

DOSSIER = Path(__file__).parent / "donnees"
INVENTAIRE = pd.Timestamp("2025-12-31")

expo = pd.read_csv(DOSSIER / "expositions.csv")
arrets = pd.read_csv(DOSSIER / "arrets.csv", parse_dates=["date_debut", "date_fin"])
cotis = pd.read_csv(DOSSIER / "cotisations.csv")
prest = pd.read_csv(DOSSIER / "prestations.csv", parse_dates=["date_survenance", "date_paiement"])

# 1. Fréquence des arrêts par tranche d'âge = nombre d'arrêts / exposition
bornes, noms = [0, 29, 39, 49, 59, 100], ["< 30", "30-39", "40-49", "50-59", "60 +"]
expo["tranche"] = pd.cut(expo["age"], bornes, labels=noms)
arrets["tranche"] = pd.cut(arrets["age_debut"], bornes, labels=noms)
frequence = arrets.groupby("tranche", observed=True).size() / expo.groupby("tranche", observed=True)["exposition"].sum()
print("\n1. Nombre d'arrêts par salarié et par an\n", frequence.round(3))

# 2. Maintien en arrêt (Kaplan-Meier) : les arrêts en cours sont censurés, pas supprimés
arrets["duree"] = (arrets["date_fin"].fillna(INVENTAIRE) - arrets["date_debut"]).dt.days + 1
arrets["termine"] = arrets["date_fin"].notna()
km = KaplanMeierFitter().fit(arrets["duree"], arrets["termine"])
print("\n2. Probabilité d'être encore en arrêt après...")
for jours in (30, 90, 180, 365, 730):
    print(f"   {jours:>4} jours : {km.predict(jours):.2%}")

# 3. Triangle des indemnités journalières et Chain Ladder
ij = prest[prest["garantie"] == "Indemnités journalières"].copy()
ij["surv"] = ij["date_survenance"].dt.year
ij["dev"] = ij["date_paiement"].dt.year - ij["surv"]
triangle = ij.pivot_table(index="surv", columns="dev", values="montant", aggfunc="sum").cumsum(axis=1)
print("\n3. Triangle cumulé (euros)\n", triangle.round(0))
complet = triangle.copy()
for d in range(1, triangle.shape[1]):
    connus = triangle[d].notna()
    facteur = triangle.loc[connus, d].sum() / triangle.loc[connus, d - 1].sum()
    complet[d] = complet[d].fillna(complet[d - 1] * facteur)
ultime = complet.iloc[:, -1]
paye = triangle.ffill(axis=1).iloc[:, -1]
print("\n   Reste à payer estimé\n", (ultime - paye).round(0))

# 4. Prestations payées / cotisations (sans provisions, donc trop optimiste)
total = cotis.filter(like="cotisation_").sum().sum()
print(f"\n4. Prestations payées / cotisations : {prest['montant'].sum() / total:.1%}")
