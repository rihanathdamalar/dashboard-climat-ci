# 🌦️ Dashboard Climatique — Côte d'Ivoire

> Analyse des données climatiques de 5 villes ivoiriennes (2015–2025) pour accompagner les décisions agricoles.  
> Stack : **NASA POWER API → Python → CSV → Power BI**

---

## 🎯 Contexte et utilité métier

Ce projet a été conçu pour une entreprise travaillant avec des **agriculteurs en Côte d'Ivoire**. L'agriculture ivoirienne (cacao, café, anacarde, riz, maïs) est entièrement dépendante du calendrier climatique. Pourtant, la majorité des décisions — semis, traitements, récoltes, stockage — se prennent encore sans données fiables.

Ce dashboard répond à des questions concrètes :

| Question métier | Ce que le dashboard apporte |
|---|---|
| Quand planter ? | Visualisation des saisons des pluies par ville |
| Risque d'inondation ce mois-ci ? | Historique des épisodes d'inondation par ville et mois |
| Risque de sécheresse ? | Fréquence et tendance des épisodes secs sur 10 ans |
| Quelle ville est la plus chaude en saison sèche ? | Heatmap de température par ville et mois |
| Les pluies ont-elles changé depuis 2015 ? | Courbe d'évolution annuelle des précipitations |

### Qui peut l'utiliser ?

- **Agronomes et conseillers agricoles** : pour adapter leurs recommandations par zone
- **Responsables logistique** : pour anticiper les problèmes de transport en saison des pluies
- **Direction** : pour piloter les interventions terrain selon les risques climatiques
- **Partenaires financiers** : pour évaluer l'exposition climatique des agriculteurs accompagnés

---

## 🗂️ Structure du projet

```
📁 dashboard-climat-ci/
│
├── 📁 data/
│   └── climat_ci.csv              # Données nettoyées (5 villes, 2015–2025)
│
├── 📁 scripts/
│   ├── nasa_api.py                # Extraction NASA POWER API
│   └── analysis.py                # Calcul saisons et indicateurs de risque
│
├── 📁 powerbi/
│   ├── fond_page1_vue_ensemble.png
│   ├── fond_page2_temperatures.png
│   ├── fond_page3_precipitations.png
│   ├── fond_page4_risques.png
│   └── theme_climat_CI.json       # Thème Power BI
│
├── main.py                        # Point d'entrée du pipeline
└── README.md
```

---

## 📡 Étape 1 — Extraction NASA POWER (`scripts/nasa_api.py`)

Les données proviennent de **NASA POWER** (Prediction Of Worldwide Energy Resources), une API gratuite qui fournit des données météorologiques historiques calibrées par satellite depuis 1981.

**Paramètres extraits :**

| Paramètre NASA | Renommé en | Signification | Unité |
|---|---|---|---|
| `PRECTOTCORR` | `pluie` | Précipitations corrigées | mm/jour |
| `T2M` | `temperature` | Température à 2m | °C |
| `RH2M` | `humidite` | Humidité relative à 2m | % |

**Villes couvertes :**

| Ville | Latitude | Longitude |
|---|---|---|
| Abidjan | 5.36 | -4.01 |
| Bouaké | 7.69 | -5.03 |
| Korhogo | 9.46 | -5.64 |
| San Pedro | 4.75 | -6.64 |
| Yamoussoukro | 6.82 | -5.27 |

```python
import requests
import pandas as pd

# ------------------------------------------------------------
# Coordonnées géographiques des principales villes étudiées
# ------------------------------------------------------------
VILLES = {
    "Abidjan":       (5.36,  -4.01),
    "Bouake":        (7.69,  -5.03),
    "Korhogo":       (9.46,  -5.64),
    "San_Pedro":     (4.75,  -6.64),
    "Yamoussoukro":  (6.82,  -5.27)
}


def get_nasa_data(start="2015", end="2025"):
    """
    Récupère les données climatiques mensuelles de l'API NASA POWER
    pour plusieurs villes de Côte d'Ivoire.

    Variables récupérées :
    - pluie        : précipitations corrigées (mm/jour)
    - temperature  : température moyenne à 2 mètres (°C)
    - humidite     : humidité relative à 2 mètres (%)

    Retour : DataFrame pandas
    """
    all_data = []

    for ville, (lat, lon) in VILLES.items():
        print(f"Chargement des données pour {ville}")

        url = "https://power.larc.nasa.gov/api/temporal/monthly/point"
        params = {
            "parameters": "T2M,PRECTOTCORR,RH2M",
            "community":  "AG",
            "latitude":   lat,
            "longitude":  lon,
            "start":      start,
            "end":        end,
            "format":     "JSON"
        }

        response = requests.get(url, params=params)
        if response.status_code != 200:
            raise Exception(f"Erreur API pour {ville}")

        data    = response.json()
        records = data["properties"]["parameter"]

        # Reconstruction du DataFrame par variable
        df = pd.DataFrame()
        for variable in records.keys():
            temp = pd.DataFrame.from_dict(
                records[variable], orient="index", columns=[variable]
            )
            df = temp if df.empty else df.join(temp)

        # Format index YYYYMM → date
        df.reset_index(inplace=True)
        df.rename(columns={"index": "date"}, inplace=True)
        df["date"] = df["date"].astype(str).str[:6]
        df["date"] = pd.to_datetime(df["date"], format="%Y%m", errors="coerce")

        # Infos géographiques
        df["ville"]     = ville
        df["pays"]      = "Côte d'Ivoire"
        df["latitude"]  = lat
        df["longitude"] = lon

        # Renommage colonnes NASA
        df.columns = df.columns.str.strip()
        df.rename(columns={
            "PRECTOTCORR": "pluie",
            "T2M":         "temperature",
            "RH2M":        "humidite"
        }, inplace=True)

        # Sécurisation si variable absente
        for col in ["pluie", "temperature", "humidite"]:
            if col not in df.columns:
                df[col] = 0

        df = df[["date","ville","pays","latitude","longitude",
                 "pluie","temperature","humidite"]]
        all_data.append(df)

    df_final = pd.concat(all_data, ignore_index=True)
    print("Récupération terminée avec succès")
    return df_final
```

---

## 🐍 Étape 2 — Traitement et enrichissement (`scripts/analysis.py`)

Deux fonctions enrichissent le DataFrame brut avec les saisons et les indicateurs de risque.

```python
def add_season(df):
    """
    Ajoute une colonne 'saison' selon le mois.

    Calendrier agricole ivoirien :
    - Mai, Juin, Juillet       → Grande saison des pluies
    - Août, Septembre          → Petite saison sèche
    - Octobre, Novembre        → Petite saison des pluies
    - Décembre → Avril         → Grande saison sèche
    """
    def saison(mois):
        if mois in [5, 6, 7]:    return "Grande saison des pluies"
        elif mois in [8, 9]:     return "Petite saison sèche"
        elif mois in [10, 11]:   return "Petite saison des pluies"
        else:                     return "Grande saison sèche"

    df["saison"] = df["date"].dt.month.apply(saison)
    return df


def add_risk(df):
    """
    Ajoute les indicateurs de risque climatique.

    - pluie_mensuelle : estimation mm/mois (pluie journalière × 30)
    - secheresse      : True si pluie du mois < 50% de la moyenne de la ville
    - inondation      : True si pluie du mois > 170% de la moyenne de la ville
    """
    df["pluie_mensuelle"] = df["pluie"] * 30

    # Seuils relatifs à la moyenne historique par ville
    moyenne = df.groupby("ville")["pluie_mensuelle"].transform("mean")

    df["secheresse"] = df["pluie_mensuelle"] < moyenne * 0.5
    df["inondation"] = df["pluie_mensuelle"] > moyenne * 1.7

    return df
```

> **Pourquoi des seuils relatifs ?**  
> Une pluie de 80mm/mois représente la sécheresse à Abidjan (moyenne ~160mm) mais est normale à Korhogo (moyenne ~90mm). Les seuils sont donc calculés par rapport à la moyenne historique de chaque ville, pas en valeur absolue.

---

## ▶️ Étape 3 — Exécution du pipeline (`main.py`)

```python
from scripts.nasa_api import get_nasa_data
from scripts.analysis import add_season, add_risk

# 1. Extraction NASA POWER
df = get_nasa_data()

# 2. Enrichissement
df = add_season(df)
df = add_risk(df)

# 3. Vérification
print(df.head())
print(df.columns)

# 4. Export CSV
df.to_csv("data/climat_ci.csv", index=False)
```

**Structure du CSV final :**

| Colonne | Type | Description |
|---|---|---|
| `date` | datetime | Premier jour du mois |
| `ville` | string | Nom de la ville |
| `pays` | string | Côte d'Ivoire |
| `latitude` | float | Coordonnée GPS |
| `longitude` | float | Coordonnée GPS |
| `pluie` | float | Précipitations moy. journalières (mm/j) |
| `temperature` | float | Température moy. mensuelle (°C) |
| `humidite` | float | Humidité relative moy. (%) |
| `saison` | string | Saison climatique ivoirienne |
| `pluie_mensuelle` | float | Pluie estimée mensuelle (mm/mois) |
| `secheresse` | bool | True si pluie < 50% de la moyenne ville |
| `inondation` | bool | True si pluie > 170% de la moyenne ville |

---

## 📊 Étape 4 — Dashboard Power BI

Le rapport contient **4 pages** avec fond de page personnalisé + visuels dynamiques filtrables par ville, année, saison et mois.

### Page 1 — Vue d'ensemble
- 5 cartes KPI : température moy., pluie mensuelle moy., humidité moy., épisodes inondation, épisodes sécheresse
- Histogramme pluie mensuelle moy. par ville
- Courbe évolution température 2015–2025
- Carte géographique des 5 villes
- Anneau répartition par saison

### Page 2 — Températures
- Heatmap température mensuelle par ville (mise en forme conditionnelle bleu → orange)
- Courbe température mensuelle toutes villes superposées
- Nuage de points température vs humidité

### Page 3 — Précipitations
- Histogramme saisonnalité pluie mensuelle (12 mois, moyenne sur 10 ans)
- Barres groupées pluie cumulée par ville
- KPI : pluie annuelle moy., mois le plus pluvieux, humidité max moy.

### Page 4 — Risques climatiques
- Barres horizontales inondations vs sécheresses par ville
- Courbe évolution annuelle des risques (2015–2025)
- KPI : total inondations, total sécheresses, % mois sans risque

### Mesures DAX principales

```dax
// Pluie annuelle moyenne
Pluie Annuelle Moy =
VAR PluieParAn = AVERAGEX(
    VALUES(climat_ci[Année]),
    CALCULATE(SUM(climat_ci[pluie_mensuelle]))
)
RETURN FORMAT(PluieParAn, "#,##0") & " mm/an"

// Mois le plus pluvieux
Mois Le Plus Pluvieux =
VAR TableMois = ADDCOLUMNS(
    VALUES(climat_ci[Mois Num]),
    "MoisNom", CALCULATE(MAX(climat_ci[Mois Nom])),
    "PluieMoy", CALCULATE(AVERAGE(climat_ci[pluie_mensuelle]))
)
VAR MaxPluie = MAXX(TableMois, [PluieMoy])
RETURN MAXX(FILTER(TableMois, [PluieMoy] = MaxPluie), [MoisNom])

// % mois sans risque
Nb Mois Sans Risque =
VAR Total = COUNTROWS(climat_ci)
VAR AvecRisque = COUNTROWS(
    FILTER(climat_ci,
        climat_ci[inondation] = TRUE() ||
        climat_ci[secheresse] = TRUE()
    )
)
RETURN FORMAT(DIVIDE(Total - AvecRisque, Total) * 100, "0.0") & " %"
```

---

## 🚀 Comment aller plus loin

### Court terme — Enrichissement des données
- **Ajouter d'autres villes** : Man, Daloa, Bondoukou, Grand-Bassam
- **Indice ETP** (Évapotranspiration) : disponible sur NASA POWER, crucial pour estimer les besoins en eau des cultures
- **Refresh automatique** : planifier `main.py` avec un cron job pour mettre à jour le CSV chaque mois automatiquement
- **Données de culture** : croiser avec les calendriers agricoles officiels (cacao, anacarde, riz) pour contextualiser les risques

### Moyen terme — Analyse prédictive
- **Prévision des précipitations** : utiliser Prophet (Facebook) ou ARIMA pour anticiper les 3 prochains mois
- **Score de risque agricole** : indice composite (pluie + température + humidité) personnalisé par culture et par zone
- **Alertes automatiques** : si seuil dépassé → notification email ou SMS aux conseillers terrain

### Long terme — Plateforme décision
- **API interne** : exposer les données via FastAPI pour d'autres outils internes
- **Application mobile** : dashboard consultable par les agriculteurs sur smartphone sans Power BI
- **Intégration satellite** : croiser avec les indices NDVI (Sentinel-2, Landsat) pour suivre l'état des cultures en temps réel
- **Machine learning** : prédire les rendements à partir des données climatiques historiques

---

## 🛠️ Prérequis

```bash
pip install requests pandas
```

**Power BI Desktop** (gratuit) : https://powerbi.microsoft.com/fr-fr/desktop/

---

## 📄 Sources

- **NASA POWER** : https://power.larc.nasa.gov
- **Documentation API** : https://power.larc.nasa.gov/docs/services/api/
- Période couverte : janvier 2015 – décembre 2025
- 5 villes · 12 mois · 11 années = **660 observations par variable**

---

*Projet d'aide à la décision agricole en Côte d'Ivoire.*