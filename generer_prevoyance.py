"""Génère une base SIMULÉE de prévoyance collective (survenances 2021-2025, inventaire au 31/12/2025).
Aucune personne ni entreprise réelle. Usage : python generer_prevoyance.py  -> dossier donnees/"""
from datetime import date, timedelta
from pathlib import Path
import calendar
import numpy as np
import pandas as pd

rng = np.random.default_rng(2025)
OUT = Path(__file__).parent / "donnees"; OUT.mkdir(exist_ok=True)
DEB, INV = date(2021, 1, 1), date(2025, 12, 31)
JOUR = timedelta(days=1)
LOIN = date(2100, 1, 1)

# --- Paramètres annuels -------------------------------------------------------
PMSS = {2021: 3428, 2022: 3428, 2023: 3666, 2024: 3864, 2025: 3925}
SMIC = {2021: 1554.58, 2022: 1603.12, 2023: 1709.28, 2024: 1766.92, 2025: 1801.80}  # brut mensuel au 1er janvier
HAUSSE = {2021: 0.925, 2022: 0.950, 2023: 0.985, 2024: 1.010, 2025: 1.030}           # niveau des salaires, base 2023-2024
FREQ_AN = {2021: 0.97, 2022: 1.15, 2023: 0.98, 2024: 1.02, 2025: 1.05}

# --- Mortalité : survivants INED/Insee 2020-2022, lissés en qx annuels ---------
AGES = np.arange(20, 71, 5)
LX = {"H": [99255, 98964, 98623, 98193, 97589, 96725, 95387, 93267, 90058, 85228, 78574],
      "F": [99443, 99334, 99206, 99025, 98757, 98327, 97632, 96498, 94834, 92375, 88906]}
QX = {}
for s, l in LX.items():
    mu = -np.diff(np.log(l)) / 5
    mil = AGES[:-1] + 2.5
    for a in range(18, 71):
        pente = (np.log(mu[-1]) - np.log(mu[-2])) / 5
        lm = np.interp(a + .5, mil, np.log(mu)) if a + .5 <= mil[-1] else np.log(mu[-1]) + pente * (a + .5 - mil[-1])
        QX[s, a] = 1 - np.exp(-np.exp(lm))
MULT_DC = {("H", "Cadre"): .36, ("H", "Profession intermédiaire"): .50, ("H", "Employé"): .75, ("H", "Ouvrier"): .90,
           ("F", "Cadre"): .48, ("F", "Profession intermédiaire"): .55, ("F", "Employé"): .70, ("F", "Ouvrier"): .95}

# --- Entreprises et contrats --------------------------------------------------
SECT = {  # poids, part cadres, part ouvriers des non-cadres, part femmes, facteur arrêts, facteur salaire
    "Industrie": (.18, .20, .65, .30, 1.05, 1.03), "Construction": (.11, .13, .75, .13, 1.05, .98),
    "Commerce": (.18, .17, .25, .50, 1.00, .95), "Transport et logistique": (.10, .12, .65, .27, 1.20, .97),
    "Santé et action sociale": (.13, .12, .10, .78, 1.35, .93), "Services aux entreprises": (.14, .35, .25, .45, .95, 1.02),
    "Numérique": (.09, .65, .05, .31, .70, 1.10), "Banque et assurance": (.07, .50, .02, .58, .80, 1.12)}
REG = ["Île-de-France", "Auvergne-Rhône-Alpes", "Nouvelle-Aquitaine", "Occitanie", "Hauts-de-France", "Grand Est",
       "Provence-Alpes-Côte d'Azur", "Pays de la Loire", "Bretagne", "Normandie", "Bourgogne-Franche-Comté", "Centre-Val de Loire"]
PREG = np.array([.28, .13, .08, .08, .08, .08, .07, .06, .05, .04, .03, .02])
noms = list(SECT); poids = np.array([SECT[s][0] for s in noms])
ent, con = [], []
for i in range(1, 301):
    s = noms[rng.choice(len(noms), p=poids / poids.sum())]
    eff = int(np.clip(rng.lognormal(3.45, 1.0), 6, 900))
    eff_taille = "Moins de 20" if eff < 20 else "20 à 49" if eff < 50 else "50 à 249" if eff < 250 else "250 et plus"
    ent.append((i, s, REG[rng.choice(12, p=PREG / PREG.sum())], eff_taille, eff))
    deb = date(int(rng.choice([2015, 2018, 2020, 2021, 2022, 2023, 2024], p=[.25, .25, .2, .1, .08, .07, .05])), 1, 1)
    fin = None
    for y in range(max(2021, deb.year + 1), 2025):
        if rng.random() < .035: fin = date(y, 12, 31); break
    for col in ("Cadres", "Non-cadres"):
        n = eff * SECT[s][1] if col == "Cadres" else eff * (1 - SECT[s][1])
        n = int(round(n))
        if n == 0: continue
        cad = col == "Cadres"
        fr = int(rng.choice([30, 60, 90], p=[.15, .25, .60] if cad else [.35, .30, .35]))
        tij = float(rng.choice([.75, .80, .85, .90] if cad else [.70, .75, .80], p=[.15, .45, .2, .2] if cad else [.3, .35, .35]))
        con.append(dict(id_contrat=len(con) + 1, id_entreprise=i, college=col, date_effet=deb, date_resiliation=fin,
                        franchise_jours=fr, taux_ij=tij, taux_rente_cat1=round(tij * .6, 3), taux_rente_cat2_3=tij,
                        taux_capital_deces=float(rng.choice([2., 2.5, 3.] if cad else [1., 1.5, 2.])),
                        majoration_enfant=float(rng.choice([.25, .5])),
                        taux_rente_education=float(rng.choice([0, .10, .12], p=[.35, .4, .25] if cad else [.6, .3, .1])),
                        _n=n, _s=s, _loi=rng.gamma(12, 1 / 12)))
ENT = pd.DataFrame(ent, columns=["id_entreprise", "secteur", "region", "tranche_effectif", "effectif_initial"])

# --- Lois d'arrêt -------------------------------------------------------------
MOTIF_COURT = {"Infection / virus": .42, "Troubles musculo-squelettiques": .16, "Troubles psychiques": .10, "Traumatisme": .09,
               "Digestif": .11, "Gynécologie / obstétrique": .04, "Autre": .08}
MOTIF_LONG = {"Troubles psychiques": .345, "Troubles musculo-squelettiques": .235, "Traumatisme": .151, "Cancer": .077,
              "Gynécologie / obstétrique": .066, "Neurologique": .039, "Cardiovasculaire": .040, "Digestif": .029, "Autre": .018}

def tirer_motif(long, sexe, age, csp):
    d = dict(MOTIF_LONG if long else MOTIF_COURT)
    if sexe == "H": d["Gynécologie / obstétrique"] = 0; d["Troubles psychiques"] *= .82; d["Traumatisme"] *= 1.35
    else:
        d["Gynécologie / obstétrique"] *= 1.8 if age < 45 else .5; d["Troubles psychiques"] *= 1.12
    if csp == "Cadre": d["Troubles psychiques"] *= 1.35; d["Troubles musculo-squelettiques"] *= .6
    if long:
        d["Troubles psychiques"] *= 1.35 if age < 40 else .85
        d["Troubles musculo-squelettiques"] *= .75 if age < 40 else 1.2
        for m in ("Cancer", "Cardiovasculaire"): d[m] *= np.exp((age - 45) * .045)
    p = np.array(list(d.values())); return list(d)[rng.choice(len(p), p=p / p.sum())]

def tirer_duree(age, csp):
    k = np.exp((age - 42) * .024) * (.90 if csp == "Cadre" else 1.03)   # la part des arrêts longs croît avec l'âge
    pl = np.array([.095 * k, .105 * k, .20 * k ** .4]); r = 1 - pl.sum()
    c = rng.choice(5, p=[pl[0], pl[1], pl[2], r * .62, r * .38])
    if c == 3: return int(rng.integers(1, 4))
    if c == 4: return int(rng.integers(4, 9))
    if c == 2: return int(9 + 21 * rng.beta(1, 1.5))
    if c == 1: return int(rng.integers(31, 61))
    return int(61 + 128 * k ** .5 * rng.weibull(.80))

anniv = lambda d, n: date(d.year + n, d.month, min(d.day, 28))
j = lambda a, b: (b - a).days

SAL, EXPO, ARR, INVAL, DEC, EDU, PRE = [], [], [], [], [], [], []
ultime = {}

def payer(garantie, id_sin, id_con, surv, per_deb, per_fin, d_pay, montant):
    k = (surv.year, garantie); ultime[k] = ultime.get(k, 0) + montant
    if d_pay <= INV and montant > 0:
        PRE.append((garantie, id_sin, id_con, surv, per_deb, per_fin, d_pay, round(montant, 2)))

def mois(d, f):
    """Découpe [d, f] en mois civils."""
    while d <= f:
        m = date(d.year, d.month, calendar.monthrange(d.year, d.month)[1]); e = min(m, f)
        yield d, e; d = e + JOUR

SAL_BASE = {"Cadre": 5100, "Profession intermédiaire": 3050, "Employé": 2250, "Ouvrier": 2350}

def declarer_deces(sid, c, dd, sal_an, sit, nenf, age, aid, motif):
    decl = dd + timedelta(days=int(5 + rng.gamma(1.6, 28)))
    regl = decl + timedelta(days=int(10 + rng.gamma(2, 22)))
    base = min(sal_an, 48 * PMSS[min(dd.year, 2025)])
    cap = round(base * (c["taux_capital_deces"] * (1.25 if sit == "En couple" else 1) + c["majoration_enfant"] * nenf), 2)
    did = len(DEC) + 1
    DEC.append(dict(id_deces=did, id_salarie=sid, id_contrat=c["id_contrat"], id_arret=aid, date_deces=dd, age_deces=age,
                    cause=motif, salaire_reference=round(sal_an, 2), capital_du=cap, date_declaration=decl, date_reglement=regl))
    payer("Capital décès", did, c["id_contrat"], dd, None, None, regl, cap)
    if c["taux_rente_education"]:
        for _ in range(nenf):
            ne = date(dd.year - int(rng.integers(0, min(24, max(1, age - 20)))), int(rng.integers(1, 13)), int(rng.integers(1, 28)))
            if ne > dd: ne = dd - timedelta(days=90)
            fin = anniv(ne, 25); an = round(base * c["taux_rente_education"], 2); eid = len(EDU) + 1
            EDU.append((eid, did, ne, dd + JOUR, fin, an))
            for a, b in mois(dd + JOUR, fin):
                payer("Rente éducation", eid, c["id_contrat"], dd, a, b, max(b + timedelta(days=5), regl + timedelta(days=20)),
                      an / 12 * (j(a, b) + 1) / calendar.monthrange(a.year, a.month)[1])

def simuler(c, entree, neuf):
    s = c["_s"]; _, _, pouv, pf, farr, fsal = SECT[s]
    sid = len(SAL) + 1
    sexe = "F" if rng.random() < (pf * (.8 if c["college"] == "Cadres" else 1)) else "H"
    if c["college"] == "Cadres": csp = "Cadre"
    else:
        u = rng.random(); po = pouv * (1.12 if sexe == "H" else .75)
        csp = "Ouvrier" if u < po else "Profession intermédiaire" if u < po + (1 - po) * .42 else "Employé"
    mini = 23 if csp == "Cadre" else 18
    age0 = float(np.clip(rng.gamma(4, 3.2) + mini, mini, 60)) if neuf else float(mini + (63 - mini) * rng.beta(1.75, 1.6))
    nais = entree - timedelta(days=int(age0 * 365.25))
    # ancienneté : les salariés déjà présents ont une embauche antérieure
    embauche = entree if neuf else entree - timedelta(days=int(min(rng.exponential(7), max(0, age0 - mini)) * 365.25))
    debut = max(entree, DEB)
    age_deb = debut.year - nais.year
    sal_m = SAL_BASE[csp] * fsal * (1 + (.013 if csp == "Cadre" else .006) * (min(age0, 58) - 42)) * (.90 if sexe == "F" else 1.03) * rng.lognormal(-.02, .20)
    sal = {y: round(12 * max(sal_m * HAUSSE[y], SMIC[y]), 2) for y in PMSS}
    sit = "En couple" if rng.random() < np.interp(age0, [20, 30, 40, 60], [.12, .52, .66, .66]) else "Seul"
    nenf = int(rng.poisson(np.interp(age0, [20, 28, 38, 46, 56, 62], [.02, .4, 1.55, 1.5, .5, .1]) * (1.1 if sit == "En couple" else .65)))
    nenf = min(nenf, 5)
    fr = rng.gamma(1 / 1.3, 1.3)                                       # hétérogénéité individuelle
    lam = .60 * fr * farr * c["_loi"] * (.63 if csp == "Cadre" else 1.08 if csp == "Ouvrier" else 1.0)
    lam *= (1.24 if sexe == "F" else .88)
    tresil = (c["date_resiliation"] or LOIN)
    turn = np.interp(age0, [20, 30, 45, 60], [.20, .13, .07, .03])
    tvol = debut + timedelta(days=int(min(rng.exponential(1 / turn) * 365.25, 25000)))
    tret = anniv(nais, int(rng.choice([62, 63, 64, 65, 67], p=[.35, .25, .22, .1, .08])))
    if tret <= debut: tret = debut + timedelta(days=int(rng.integers(60, 500)))
    tdc = LOIN
    for y in range(debut.year, 2026):
        q = QX[sexe, min(max(y - nais.year, 18), 70)] * MULT_DC[sexe, csp]
        if rng.random() < q:
            d = date(y, 1, 1) + timedelta(days=int(rng.integers(0, 365)))
            if d > debut: tdc = d; break
    t, sortie, motif_s = debut, None, None
    while True:
        fin = min(tvol, tret, tdc, tresil, INV + JOUR)
        lt = lam * FREQ_AN[min(t.year, 2025)] * np.interp(t.year - nais.year, [22, 30, 45, 60], [1.18, 1.05, .97, .86])
        d0 = t + timedelta(days=int(min(rng.exponential(1 / max(lt, 1e-4)) * 365.25, 9000)) + 1)
        if d0 > min(fin, date(t.year, 12, 31)):                          # taux constant par année civile
            if date(t.year, 12, 31) < fin and t.year < 2025: t = date(t.year + 1, 1, 1)
            else:
                if fin <= INV:
                    sortie = fin
                    motif_s = "Décès" if fin == tdc else "Résiliation du contrat" if fin == tresil else "Retraite" if fin == tret else "Départ de l'entreprise"
                    if fin == tdc:
                        a = fin.year - nais.year
                        cause = str(rng.choice(["Cancer", "Cardiovasculaire", "Accident / suicide", "Autre"], p=[.30, .22, .26, .22] if a > 45 else [.18, .12, .52, .18]))
                        declarer_deces(sid, c, fin, sal[fin.year], sit, nenf, a, None, cause)
                break
            continue
        # ---- un arrêt commence en d0
        age = d0.year - nais.year
        D = tirer_duree(age, csp); motif = tirer_motif(D > 30, sexe, age, csp)
        if motif == "Cancer": D = max(D, 45) + int(rng.integers(30, 260))
        orig = "Accident du travail / maladie professionnelle" if motif in ("Traumatisme", "Troubles musculo-squelettiques") and csp != "Cadre" and rng.random() < .33 else "Maladie ou accident de la vie privée"
        f1, cause_fin = d0 + timedelta(days=D - 1), "Reprise du travail"
        cat = None
        if D > 270:
            pinv = np.interp(age, [25, 40, 50, 60], [.15, .30, .48, .62])
            if D >= 1095 or rng.random() < pinv:
                di = d0 + timedelta(days=int(min(1095, rng.integers(330, 1096) if D < 1095 else rng.integers(700, 1096))))
                if rng.random() < (.9 if D >= 1095 else 1) and di < anniv(nais, 62): f1, cause_fin = di - JOUR, "Passage en invalidité"
                else: f1, cause_fin = min(f1, d0 + timedelta(days=1094)), ("Fin des droits" if D >= 1095 else "Reprise du travail")
        # décès pendant un arrêt long
        haz = {"Cancer": .17, "Cardiovasculaire": .035, "Neurologique": .02}.get(motif, .004) if D > 30 else 0
        dcs = d0 + timedelta(days=int(min(rng.exponential(1 / haz) * 365.25, 30000)) + 5) if haz else LOIN
        dc_arr = min(dcs, tdc)
        if dc_arr <= f1: f1, cause_fin = dc_arr, "Décès"
        if tret <= f1 and D > 1: f1, cause_fin = max(tret - JOUR, d0), "Retraite"
        aid = len(ARR) + 1
        duree = j(d0, f1) + 1; fran = c["franchise_jours"]
        decl = d0 + timedelta(days=int(fran + 5 + rng.gamma(1.5, 25))) if duree > fran else None
        S = sal[d0.year]; ij = None
        if decl:
            caps = (1.4 if d0 >= date(2025, 4, 1) else 1.8) * 12 * SMIC[d0.year]
            at = orig.startswith("Acc")
            ss = min(S / 365 * .8, .00834 * 12 * PMSS[d0.year] * 4 / 3) if at else .5 * min(S, caps) / 365
            ij = round(max(0., c["taux_ij"] * min(S, 96 * PMSS[d0.year] / 2) / 365 - ss), 2)
            retard = int(rng.gamma(2, 10)) + 12
            for a, b in mois(d0 + timedelta(days=fran), f1):
                payer("Indemnités journalières", aid, c["id_contrat"], d0, a, b,
                      max(b, decl) + timedelta(days=retard + int(rng.integers(0, 12))), ij * (j(a, b) + 1))
        ARR.append(dict(id_arret=aid, id_salarie=sid, id_contrat=c["id_contrat"], date_debut=d0, date_fin=f1, age_debut=age, origine=orig,
                        motif=motif, motif_fin=cause_fin, franchise_jours=fran, salaire_reference=S, ij_complementaire=ij, date_declaration=decl))
        if cause_fin == "Décès":
            if f1 <= INV: declarer_deces(sid, c, f1, S, sit, nenf, f1.year - nais.year, aid, motif if motif in ("Cancer", "Cardiovasculaire") else "Autre")
            if tresil > f1: sortie, motif_s = f1, "Décès"
        elif cause_fin == "Retraite":
            if tresil > f1: sortie, motif_s = tret, "Retraite"
        elif cause_fin == "Passage en invalidité":
            di = f1 + JOUR
            cat = int(rng.choice([1, 2, 3], p=[.33, .655, .015]))
            finth = anniv(nais, 62); pr = 0.03 + (.05 if motif == "Cancer" else 0)
            dcv = di + timedelta(days=int(min(rng.exponential(1 / pr) * 365.25, 30000)))
            susp = di + timedelta(days=int(min(rng.exponential(1 / .035) * 365.25, 30000))) if cat == 1 else LOIN
            fr_ = min(finth, dcv, susp)
            mf = "Retraite" if fr_ == finth else "Décès" if fr_ == dcv else "Suspension (reprise d'activité)"
            tx = c["taux_rente_cat1"] if cat == 1 else c["taux_rente_cat2_3"]
            ssr = (.3 if cat == 1 else .5) * min(S, 12 * PMSS[d0.year])
            rente = round(max(0., tx * min(S, 48 * PMSS[d0.year]) - ssr), 2)
            iid = len(INVAL) + 1; dn = di + timedelta(days=int(20 + rng.gamma(2, 25)))
            INVAL.append(dict(id_invalidite=iid, id_arret=aid, id_salarie=sid, id_contrat=c["id_contrat"], date_invalidite=di, age_invalidite=di.year - nais.year,
                              categorie=cat, salaire_reference=S, pension_ss_annuelle=round(ssr, 2), rente_annuelle=rente, date_declaration=dn, date_fin=fr_, motif_fin=mf))
            for a, b in mois(di, fr_ - JOUR):
                payer("Rente d'invalidité", iid, c["id_contrat"], d0, a, b, max(b + timedelta(days=5), dn + timedelta(days=30)),
                      rente / 12 * (j(a, b) + 1) / calendar.monthrange(a.year, a.month)[1])
            if mf == "Décès" and fr_ <= INV:
                declarer_deces(sid, c, fr_, S, sit, nenf, fr_.year - nais.year, aid, motif if motif in ("Cancer", "Cardiovasculaire") else "Autre")
            if tresil > di: sortie, motif_s = di, "Invalidité"
        if cause_fin not in ("Reprise du travail", "Fin des droits"):
            if sortie is None: sortie, motif_s = tresil, "Résiliation du contrat"
            break
        t = f1
        if tresil <= t: sortie, motif_s = tresil, "Résiliation du contrat"; break
        if tvol <= t: tvol = t + timedelta(days=int(rng.integers(15, 200)))
        if cause_fin == "Fin des droits": tvol = min(tvol, t + timedelta(days=30))
        if t >= INV: break
    if sortie and sortie > INV: sortie = motif_s = None
    SAL.append((sid, c["id_contrat"], sexe, nais, csp, sit, nenf, embauche, sortie, motif_s))
    f = sortie or INV
    for y in range(debut.year, f.year + 1):
        a, b = max(debut, date(y, 1, 1)), min(f, date(y, 12, 31)); n = 366 if calendar.isleap(y) else 365
        e = (j(a, b) + 1) / n
        EXPO.append((sid, c["id_contrat"], y, y - nais.year, round(e, 4), sal[y], round(sal[y] * e, 2)))

for c in con:
    d0 = max(c["date_effet"], DEB); fin = c["date_resiliation"] or INV
    if d0 > fin: continue
    for _ in range(c["_n"]): simuler(c, d0, False)
    for _ in range(rng.poisson(c["_n"] * .115 * j(d0, fin) / 365.25)):
        simuler(c, d0 + timedelta(days=int(rng.integers(1, j(d0, fin)))), True)

# --- Mise en tables, en masquant tout ce qui est inconnu à l'inventaire --------
CON = pd.DataFrame(con)
SAL = pd.DataFrame(SAL, columns=["id_salarie", "id_contrat", "sexe", "date_naissance", "csp", "situation_familiale", "nb_enfants", "date_embauche", "date_sortie", "motif_sortie"])
EXPO = pd.DataFrame(EXPO, columns=["id_salarie", "id_contrat", "annee", "age", "exposition", "salaire_annuel", "salaire_periode"])
ARR, INVAL, DEC = map(pd.DataFrame, (ARR, INVAL, DEC))
EDU = pd.DataFrame(EDU, columns=["id_rente", "id_deces", "date_naissance_enfant", "date_debut", "date_fin_prevue", "rente_annuelle"])
PRE = pd.DataFrame(PRE, columns=["garantie", "id_sinistre", "id_contrat", "date_survenance", "periode_debut", "periode_fin", "date_paiement", "montant"])

def masque(df, cols, ref):
    m = df[ref].map(lambda d: d is not None and not pd.isna(d) and d > INV)
    for k in cols: df[k] = df[k].astype(object); df.loc[m, k] = None
masque(ARR, ["motif_fin", "date_fin"], "date_fin")
masque(ARR, ["ij_complementaire", "date_declaration"], "date_declaration")
# un arrêt n'est « déclaré » que si la franchise est dépassée à l'inventaire
INVAL = INVAL[INVAL.date_invalidite.map(lambda d: d <= INV)].copy()
masque(INVAL, ["motif_fin", "date_fin"], "date_fin"); masque(INVAL, ["date_declaration"], "date_declaration")
masque(DEC, ["date_reglement"], "date_reglement"); masque(DEC, ["date_declaration"], "date_declaration")
ARR["statut"] = np.where(ARR.date_fin.isna(), "En cours", "Clos"); INVAL["statut"] = np.where(INVAL.date_fin.isna(), "En cours", "Clos")
PRE = PRE.sort_values(["date_paiement", "garantie", "id_sinistre"], kind="stable").reset_index(drop=True)
PRE.insert(0, "id_prestation", PRE.index + 1)

# --- Cotisations : S/P à l'ultime visé d'environ 80 % ---------------------------
col = CON.set_index("id_contrat").college
FAM = {"Capital décès": "Décès", "Rente éducation": "Décès", "Indemnités journalières": "Incapacité", "Rente d'invalidité": "Invalidité"}
tot = pd.Series(ultime).groupby(level=1).sum()
mass = EXPO.salaire_periode.sum()
tg = {}
for g, v in tot.items(): tg[FAM[g]] = tg.get(FAM[g], 0) + v / mass / .80
FC = {"Cadres": {"Décès": 1.05, "Incapacité": .75, "Invalidité": .85}, "Non-cadres": {"Décès": .97, "Incapacité": 1.13, "Invalidité": 1.08}}
for g, nom in (("Décès", "taux_cotisation_deces"), ("Incapacité", "taux_cotisation_incapacite"), ("Invalidité", "taux_cotisation_invalidite")):
    CON[nom] = [round(tg[g] * FC[k][g] * rng.normal(1, .10) * ({30: 1.3, 60: 1.0, 90: .85}[f] if g == "Incapacité" else 1), 5) for k, f in zip(CON.college, CON.franchise_jours)]
base = EXPO.groupby(["id_contrat", "annee"]).agg(effectif_moyen=("exposition", "sum"), masse_salariale=("salaire_periode", "sum")).round(2).reset_index()
base = base.merge(CON[["id_contrat", "taux_cotisation_deces", "taux_cotisation_incapacite", "taux_cotisation_invalidite"]], on="id_contrat")
for g in ("deces", "incapacite", "invalidite"): base["cotisation_" + g] = (base.masse_salariale * base.pop("taux_cotisation_" + g)).round(2)
CON = CON[[k for k in CON.columns if k[0] != "_"]]

PAR = pd.DataFrame([(y, PMSS[y], 12 * PMSS[y], SMIC[y], 1.8) for y in PMSS], columns=["annee", "pmss", "pass_annuel", "smic_mensuel_brut", "plafond_ijss_en_smic"])
MOR = pd.DataFrame([(s, a, round(q, 6)) for (s, a), q in QX.items()], columns=["sexe", "age", "qx"])

tables = dict(parametres_annuels=PAR, table_mortalite=MOR, entreprises=ENT, contrats=CON, salaries=SAL, expositions=EXPO, cotisations=base,
              arrets=ARR, invalidites=INVAL, deces=DEC, rentes_education=EDU, prestations=PRE)
for n, d in tables.items(): d.to_csv(OUT / f"{n}.csv", index=False, encoding="utf-8", lineterminator="\n"); print(f"{n:20s}{len(d):>8}")
u = pd.Series(ultime).rename_axis(["annee_survenance", "garantie"]).rename("charge_ultime_simulee").round(2).reset_index().sort_values(["garantie", "annee_survenance"])
u.to_csv(OUT.parent / "corrige_charge_ultime.csv", index=False)
