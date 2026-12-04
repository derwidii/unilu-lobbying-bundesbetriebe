"""Schritt 5: Sucht die 26 Untersuchungseinheiten in Namen und Funktionsangaben des Registers."""
import pandas as pd, re, os
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 120); pd.set_option("display.max_rows", 2000)
DATEN = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "final_daten", "2_Zutritte"))
SP = os.path.join(DATEN, "ergebnisse")
df = pd.read_csv(os.path.join(SP, "zutritt_all.csv"))
df["function"] = df["function"].fillna("")
df["mp_name"] = df["mp"].str.replace(r",\s*\S+ ?/ ?[A-Za-z]{2}$", "", regex=True).str.strip()
df["blob"] = df["function"]

from einheiten import ENT, IND

def hits(patterns, s):
    return [p for p in patterns if re.search(p, s, flags=re.I if p.lower() != p and False else 0) or re.search(p, s, flags=re.I)]


rows = []
for ent, pats in {**ENT, **IND}.items():
    rx = re.compile("|".join(f"(?:{p})" for p in pats), flags=re.I)
    m = df[df["blob"].str.contains(rx) | df["name"].fillna("").str.contains(rx)]
    for _, r in m.iterrows():
        mt = rx.findall(r["blob"])
        rows.append({"entity": ent, **r.to_dict()})
H = pd.DataFrame(rows)
H.to_csv(os.path.join(SP, "hits_raw.csv"), index=False)
# collapse per entity/person/mp/function
g = (H.groupby(["entity", "chamber", "name_clean", "mp_name", "function"])
       .agg(first=("date", "min"), last=("date", "max"), n=("date", "nunique")).reset_index()
       .sort_values(["entity", "name_clean", "first"]))
g.to_csv(os.path.join(SP, "hits_grouped.csv"), index=False)
print(g.to_string())
