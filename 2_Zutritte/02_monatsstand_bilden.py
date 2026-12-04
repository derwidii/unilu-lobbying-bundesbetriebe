"""Schritt 2: Ein Stichtag pro Rat und Monat; teilt die Funktionsangabe in Kategorie und Organisation."""
import json
import os
import re

import pandas as pd

DATEN = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "final_daten", "2_Zutritte"))
SP = os.path.join(DATEN, "ergebnisse")
N = json.load(open(os.path.join(DATEN, "personen_korrekturen.json"), encoding="utf-8"))  # lokale Datei mit Personennamen, nicht im Repository

df = pd.read_csv(os.path.join(SP, "zutritt_all.csv")); df["function"] = df["function"].fillna("")
df["name_clean"] = df["name_clean"].replace(N["verklebter_name_monat"])
# Monats-Snapshot: erste Liste pro Rat und Monat
df["ym"] = df.date.str[:7]
first = df.groupby(["chamber", "ym"]).date.min().reset_index()
m = df.merge(first, on=["chamber", "ym", "date"])
print("Monats-Snapshots NR", m[m.chamber == "NR"].ym.nunique(), "SR", m[m.chamber == "SR"].ym.nunique(), "Einträge", len(m))
PRE = r"^(Interessenvertreter/in|Représentant/e de milieux intéressés|Représentant\(e\) de|Rappresentante di gruppi d'interesse|Rappresentante[^:]*)\s*:?\s*"


def cat(f):
    f = f.strip()
    if not f:
        return "leer", ""
    if re.match(r"^(Gast|Invité|Ospite)", f):
        return "Gast", ""
    if re.match(r"^(Persönliche|Collaborat|Collaborator|Sprachassist)", f):
        return "Persönliche/r Mitarbeiter/in", ""
    org = re.sub(PRE, "", f).strip(" :")
    return "Interessenvertretung", org


m[["kat", "org"]] = m.function.apply(lambda f: pd.Series(cat(f)))
print(m.kat.value_counts())
m.to_csv(os.path.join(SP, "monthly.csv"), index=False)
