import requests
import pandas as pd

# ------------------------------------------------------------
# Coordonnées géographiques des principales villes étudiées
# ------------------------------------------------------------
# Format :
# "Nom de la ville": (latitude, longitude)

VILLES = {
    "Abidjan": (5.36, -4.01),
    "Bouake": (7.69, -5.03),
    "Korhogo": (9.46, -5.64),
    "San_Pedro": (4.75, -6.64),
    "Yamoussoukro": (6.82, -5.27)
}


def get_nasa_data(start="2015", end="2025"):
    """
    Récupère les données climatiques mensuelles de l'API NASA POWER
    pour plusieurs villes de Côte d'Ivoire.

    Variables récupérées :
    - pluie        : précipitations corrigées
    - temperature  : température moyenne à 2 mètres
    - humidite     : humidité relative à 2 mètres

    Paramètres :
        start (str) : année de début
        end   (str) : année de fin

    Retour :
        DataFrame pandas contenant :

        date
        ville
        pays
        latitude
        longitude
        pluie
        temperature
        humidite
    """

    all_data = []

    # ------------------------------------------------------------
    # Boucle sur chaque ville
    # ------------------------------------------------------------
    for ville, (lat, lon) in VILLES.items():

        print(f"Chargement des données pour {ville}")

        url = "https://power.larc.nasa.gov/api/temporal/monthly/point"

        params = {
            "parameters": "T2M,PRECTOTCORR,RH2M",
            "community": "AG",
            "latitude": lat,
            "longitude": lon,
            "start": start,
            "end": end,
            "format": "JSON"
        }

        response = requests.get(url, params=params)

        if response.status_code != 200:
            raise Exception(
                f"Erreur lors de la récupération des données pour {ville}"
            )

        data = response.json()

        # ------------------------------------------------------------
        # Extraction des variables climatiques
        # ------------------------------------------------------------
        records = data["properties"]["parameter"]

        # Création du tableau temporaire
        df = pd.DataFrame()

        for variable in records.keys():

            temp = pd.DataFrame.from_dict(
                records[variable],
                orient="index",
                columns=[variable]
            )

            df = temp if df.empty else df.join(temp)

        # ------------------------------------------------------------
        # Transformation de la date
        # ------------------------------------------------------------
        df.reset_index(inplace=True)
        df.rename(columns={"index": "date"}, inplace=True)

        # Format YYYYMM -> Date
        df["date"] = df["date"].astype(str).str[:6]
        df["date"] = pd.to_datetime(
            df["date"],
            format="%Y%m",
            errors="coerce"
        )

        # ------------------------------------------------------------
        # Ajout des informations géographiques
        # ------------------------------------------------------------
        df["ville"] = ville
        df["pays"] = "Côte d'Ivoire"
        df["latitude"] = lat
        df["longitude"] = lon

        # ------------------------------------------------------------
        # Renommage des colonnes techniques NASA
        # ------------------------------------------------------------
        df.columns = df.columns.str.strip()

        df.rename(columns={
            "PRECTOTCORR": "pluie",
            "T2M": "temperature",
            "RH2M": "humidite"
        }, inplace=True)

        # ------------------------------------------------------------
        # Sécurisation si variable absente
        # ------------------------------------------------------------
        for col in ["pluie", "temperature", "humidite"]:
            if col not in df.columns:
                df[col] = 0

        # ------------------------------------------------------------
        # Organisation finale des colonnes
        # ------------------------------------------------------------
        df = df[
            [
                "date",
                "ville",
                "pays",
                "latitude",
                "longitude",
                "pluie",
                "temperature",
                "humidite"
            ]
        ]

        all_data.append(df)

    # ------------------------------------------------------------
    # Fusion de toutes les villes
    # ------------------------------------------------------------
    df_final = pd.concat(all_data, ignore_index=True)

    print("Récupération des données terminée avec succès")

    return df_final