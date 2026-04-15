import pandas as pd

def clean_data(df):

    # nettoyage date
    df['date'] = (
        df['date']
        .astype(str)
        .str[:6]
    )

    df['date'] = pd.to_datetime(df['date'], format='%Y%m', errors='coerce')

    # rename colonnes
    df.rename(columns={
        "PRECTOTCORR": "pluie",
        "T2M": "temperature",
        "RH2M": "humidite"
    }, inplace=True)

    return df