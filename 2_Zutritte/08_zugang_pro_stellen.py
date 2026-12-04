"""Schritt 8: Zugang zum Bundeshaus pro 100'000 Vollzeitstellen (Tabelle 6)."""
import os

import pandas as pd

DATEN = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "final_daten", "2_Zutritte"))
SP = os.path.join(DATEN, "ergebnisse")
XLSX = os.path.join(DATEN, "Zugang_pro_Stellen.xlsx")
CH = 4_327_000

st = pd.read_excel(XLSX, sheet_name="Stellen Bundesbetriebe")
bund = st.Vollzeitstellen.sum()
rest = CH - bund

u = pd.read_csv(os.path.join(SP, "cmp_UNT.csv"))
u = u[u.Variante == "A"]
own_b = u[u.Typ == "Bundesbetrieb (SPK-N)"].Personen.sum()
own_r = u[u.Typ.isin(["Privates Unternehmen", "Öffentliches Unternehmen (Kanton/Gemeinde)"])].Personen.sum()

ex = pd.read_excel(XLSX, sheet_name="Ex-Ratsmitglieder")
ex = ex[~ex["Doppelter Eintrag"]]                       # eine Person steht zweimal auf der Liste
ex_b = ex.Kategorie.str.contains("Bundesbetrieb").sum()
ex_r = ex.Kategorie.str.contains("Privat|Kantonal").sum()   # pro Person nur einmal, auch bei mehreren Funktionen

per = lambda n, fte: n / fte * 100_000
tab = pd.DataFrame([
    ("Vollzeitstellen", bund, rest),
    ("Anteil an allen Vollzeitstellen", bund / CH, rest / CH),
    ("Personen mit eigenem Firmenbadge, 12/2021–09/2026", own_b, own_r),
    ("Ehemalige Ratsmitglieder mit Badge in Unternehmensfunktion", ex_b, ex_r),
    ("Personen mit Zugang, total", own_b + ex_b, own_r + ex_r),
    ("Eigene Badges pro 100'000 Stellen", per(own_b, bund), per(own_r, rest)),
    ("Ehemalige Ratsmitglieder pro 100'000 Stellen", per(ex_b, bund), per(ex_r, rest)),
    ("Zugang total pro 100'000 Stellen", per(own_b + ex_b, bund), per(own_r + ex_r, rest)),
    ("Anteil am gesamten Zugang von Unternehmen", (own_b + ex_b) / (own_b + ex_b + own_r + ex_r), (own_r + ex_r) / (own_b + ex_b + own_r + ex_r)),
], columns=["Mass", "Bundesbetriebe", "Übrige Unternehmen"])
pd.set_option("display.width", 200)
print(tab.round(3).to_string(index=False))
print("Faktor total %.1f | eigene Badges %.1f | Ehemalige %.1f" % (
    per(own_b + ex_b, bund) / per(own_r + ex_r, rest), per(own_b, bund) / per(own_r, rest), per(ex_b, bund) / per(ex_r, rest)))
tab.to_csv(os.path.join(SP, "zugang_pro_stellen.csv"), index=False)
