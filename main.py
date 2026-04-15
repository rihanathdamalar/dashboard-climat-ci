from scripts.nasa_api import get_nasa_data
from scripts.analysis import add_season, add_risk

df = get_nasa_data()

df = add_season(df)
df = add_risk(df)

print(df.head())
print(df.columns)

df.to_csv("data/climat_ci.csv", index=False)