"""Schritt 6: Gleicht die Personen im Register mit Lobbywatch ab (Abruf vom 16. November 2026)."""
import json
import os
import re
import unicodedata
import urllib.request

import pandas as pd

from einheiten import ENT

DATEN = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "final_daten", "2_Zutritte"))
SP = os.path.join(DATEN, "ergebnisse")
LW = os.path.join(DATEN, "lobbywatch")
os.makedirs(LW, exist_ok=True)
B = "https://cms.lobbywatch.ch/de/data/interface/v1/json"
for t in ["person", "mandat", "zutrittsberechtigung"]:
    ziel = os.path.join(LW, f"{t}.json")
    if not os.path.exists(ziel):
        with urllib.request.urlopen(f"{B}/table/{t}/flat/list?limit=100000", timeout=300) as r:
            open(ziel, "wb").write(r.read())
    print(t, json.load(open(ziel))["count"])

pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 140); pd.set_option("display.max_rows", 500)
P = pd.DataFrame(json.load(open(os.path.join(LW, "person.json")))["data"])
M = pd.DataFrame(json.load(open(os.path.join(LW, "mandat.json")))["data"])
df = pd.read_csv(os.path.join(SP, "zutritt_all.csv")); df["function"] = df["function"].fillna("")
df["mp_name"] = df["mp"].str.replace(r",\s*\S+ ?/ ?[A-Za-z]{2}$", "", regex=True).str.replace(r",\s*\S+$", "", regex=True).str.strip()


def norm(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return set(t for t in re.split(r"[\s\-\.]+", s) if len(t) > 1)


reg = df.groupby("name_clean").agg(first=("date", "min"), last=("date", "max"), mps=("mp_name", lambda s: "; ".join(sorted(set(s)))),
                                   funcs=("function", lambda s: " | ".join(sorted(set(s))))).reset_index()
reg["tok"] = reg.name_clean.apply(norm)
P["ntok"] = P.nachname.fillna("").apply(norm); P["vtok"] = P.vorname.fillna("").apply(norm)
# Treffer: alle Nachnamen-Tokens von Lobbywatch und mindestens ein Vorname kommen im Registernamen vor
pairs = []
for _, r in reg.iterrows():
    c = P[P.apply(lambda p: p.ntok and p.ntok <= r.tok and len(p.vtok & r.tok) > 0, axis=1)]
    for _, p in c.iterrows():
        pairs.append((r.name_clean, p.id))
n_treffer = len(set(a for a, b in pairs))
print("Namensvarianten im Register", len(reg), "| mit Lobbywatch-Eintrag", n_treffer, f"({n_treffer / len(reg):.0%})")
mp = pd.DataFrame(pairs, columns=["name_clean", "pid"])
mp.to_csv(os.path.join(SP, "lw_match.csv"), index=False)

allpat = re.compile("|".join(f"(?:{p})" for ps in ENT.values() for p in ps), flags=re.I)
# Mandate (Lobbywatch) der Register-Personen mit Bezug zu den Einheiten
Mm = M.merge(mp, left_on="person_id", right_on="pid")
Mm["hit"] = (Mm.anzeige_name.fillna("").str.contains(allpat) | Mm.beschreibung.fillna("").str.contains(allpat)
             | Mm.funktion_im_gremium.fillna("").str.contains(allpat))
print("\n=== Mandate (Lobbywatch) von Register-Personen mit Bezug zu den Einheiten")
print(Mm[Mm.hit][["name_clean", "anzeige_name", "art", "funktion_im_gremium", "beschreibung", "von", "bis", "aktiv"]].to_string(index=False))
Pm = P.merge(mp, left_on="id", right_on="pid")
h = Pm[Pm.beruf.fillna("").str.contains(allpat) | Pm.beschreibung.fillna("").str.contains(allpat)]
print("\n=== Beruf/Beschreibung (Lobbywatch) mit Bezug")
print(h[["name_clean", "beruf", "beschreibung"]].to_string(index=False))
