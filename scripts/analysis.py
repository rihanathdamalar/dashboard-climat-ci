def add_season(df):
    """
    Ajoute une colonne saison selon le mois.
    """

    def saison(mois):
        if mois in [5, 6, 7]:
            return "Grande saison des pluies"
        elif mois in [8, 9]:
            return "Petite saison sèche"
        elif mois in [10, 11]:
            return "Petite saison des pluies"
        else:
            return "Grande saison sèche"

    # extraire le mois depuis la date
    df["saison"] = df["date"].dt.month.apply(saison)

    return df


def add_risk(df):

    df["pluie_mensuelle"] = df["pluie"] * 30

    moyenne = df.groupby("ville")["pluie_mensuelle"].transform("mean")

    df["secheresse"] = df["pluie_mensuelle"] < moyenne * 0.5
    df["inondation"] = df["pluie_mensuelle"] > moyenne * 1.7

    return df