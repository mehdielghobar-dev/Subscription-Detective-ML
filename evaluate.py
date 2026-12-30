import pandas as pd
from detector import clean, detect

expected = {"Netflix", "Spotify", "Salle de sport", "Adobe"}
found = {s["name"] for s in detect(clean(pd.read_csv("releve_exemple.csv", dtype=str)))}
ok = len(found & expected)
print(f"Précision : {ok / max(len(found), 1):.0%}  Rappel : {ok / len(expected):.0%}")
print("Faux positifs :", found - expected, " Manqués :", expected - found)
