"""Schritt 4: Vergleicht die Organisationstypen und die Unternehmen mit eigenem Badge (Tabelle 6)."""
import pandas as pd, os
DATEN = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "final_daten", "2_Zutritte"))
SP = os.path.join(DATEN, "ergebnisse")
m = pd.read_csv(os.path.join(SP, "monthly_classified.csv"))
m["branche"] = m["branche"].fillna(""); m["branche_B"] = m["branche_B"].fillna("")
NM = {c: m[m.chamber == c].ym.nunique() for c in ["NR", "SR"]}
BB, PU, OEU, AG_, WV = "Bundesbetrieb (SPK-N)", "Privates Unternehmen", "Öffentliches Unternehmen (Kanton/Gemeinde)", "Agentur/Beratung", "Wirtschafts-/Branchenverband"


def avg_conc(d):
    return sum(len(d[d.chamber == c]) / NM[c] for c in NM)


# 1) Typen, Variante A (nur offen deklariert) und B (inkl. verdeckte PA-Zugänge)
rows = []
for var, col in [("A", "typ"), ("B", "typ_B")]:
    tot = len(m)
    for t, d in m.groupby(col):
        rows.append({"Variante": var, "Typ": t, "Badge-Monate": len(d), "Anteil %": round(100 * len(d) / tot, 1),
                     "Personen": d.name_clean.nunique(), "Organisationen": (d["organisation_B"] if (var == "B" and t == BB) else d["org_einzel"]).nunique() if t not in ("Gast", "Persönliche/r Mitarbeiter/in", "leer") else None,
                     "Ø gleichzeitige Badges": round(avg_conc(d), 1)})
TYP = pd.DataFrame(rows).sort_values(["Variante", "Badge-Monate"], ascending=[True, False])

# 2) Unternehmen mit eigenem Badge (Variante A und B)
U = []
for var, oc, tc, bc in [("A", "organisation", "typ", "branche"), ("B", "organisation_B", "typ_B", "branche_B")]:
    d = m[m[tc].isin([BB, PU, OEU])]
    for (o, t, b), x in d.groupby([oc, tc, bc]):
        U.append({"Variante": var, "Unternehmen": o, "Typ": t, "Branche": b, "Personen": x.name_clean.nunique(),
                  "Badge-Monate": len(x), "Ø gleichzeitige Badges": round(avg_conc(x), 2),
                  "erster Monat": x.ym.min(), "letzter Monat": x.ym.max(),
                  "Personen (Namen)": "; ".join(sorted(x.name_clean.unique()))})
UNT = pd.DataFrame(U).sort_values(["Variante", "Badge-Monate"], ascending=[True, False])
UNT["Rang"] = UNT.groupby("Variante")["Badge-Monate"].rank(ascending=False, method="min").astype(int)

# 3) Branchenvergleich: Bundesbetriebe der Branche vs private Unternehmen vs Branchenverbände
SEK = [
    ("Telekommunikation", "Swisscom", "Telekommunikation"),
    ("Bahn/ÖV", "SBB", "Bahn/ÖV"),
    ("Post/Logistik", "Post", "Post/Logistik"),
    ("Medien", "SRG SSR", "Medien"),
    ("Versicherung/Sozialversicherung", "Suva, compenswiss, PUBLICA", "Versicherung"),
    ("Finanz/Finanzmarkt", "SNB*, FINMA, SERV", "Finanz"),
    ("Luftfahrt/Rüstung/Industrie", "RUAG, Skyguide", "Luftfahrt/Rüstung|Industrie/Rüstung"),
    ("Pharma/Heilmittel", "Swissmedic", "Pharma/Heilmittel"),
    ("Energie/Nuklear", "ENSI", "Energie"),
    ("Tourismus/Hotellerie", "Schweiz Tourismus, SGH", "Tourismus"),
    ("Kultur", "Pro Helvetia, SNM", "Kultur"),
    ("Revision/Treuhand", "RAB", "Revision/Treuhand"),
    ("Landwirtschaft", "Identitas", "Landwirtschaft"),
    ("Bildung/Forschung/Innovation", "ETH-Bereich, EHB, Innosuisse", "Bildung/Forschung"),
    ("Recht/Metrologie/IP", "IGE, METAS, SIR", "Recht/IP"),
]
S = []
for name, bbs, rx in SEK:
    def bm(var_t, var_b, types):
        d = m[m[var_t].isin(types) & m[var_b].str.contains(f"^(?:{rx})$", regex=True)]
        return len(d), round(avg_conc(d), 2), "; ".join(sorted(d[("organisation" if var_t == "typ" else "organisation_B")].unique()))
    a = bm("typ", "branche", [BB]); b = bm("typ_B", "branche_B", [BB])
    p = bm("typ", "branche", [PU]); o = bm("typ", "branche", [OEU]); v = bm("typ", "branche", [WV, "Berufsverband"])
    S.append({"Branche": name, "Bundesbetriebe (SPK-N)": bbs,
              "BB Badge-Monate (offen)": a[0], "BB Ø Badges (offen)": a[1],
              "BB Badge-Monate (inkl. verdeckt)": b[0],
              "Private Unternehmen Badge-Monate": p[0], "Private Unternehmen Ø Badges": p[1], "Private Unternehmen": p[2],
              "Kant./komm. Unternehmen Badge-Monate": o[0], "Kant./komm. Unternehmen": o[2],
              "Branchen-/Berufsverbände Badge-Monate": v[0], "Verbände Ø Badges": v[1], "Verbände": v[2]})
SEKT = pd.DataFrame(S)

# 4) Zeitreihe: gleichzeitige Badges pro Monat (NR+SR)
Z = []
for ym, d in m.groupby("ym"):
    Z.append({"Monat": ym, "Bundesbetriebe offen": (d.typ == BB).sum(), "Bundesbetriebe inkl. verdeckt": (d.typ_B == BB).sum(),
              "Private Unternehmen": (d.typ == PU).sum(), "Kant./komm. Unternehmen": (d.typ == OEU).sum(),
              "Agenturen": (d.typ == AG_).sum(), "Wirtschafts-/Branchenverbände": (d.typ == WV).sum(),
              "Räte in Liste": "+".join(sorted(d.chamber.unique()))})
ZR = pd.DataFrame(Z)

# 5) Rangliste aller Organisationen (Interessenvertretung, Variante A)
iv = m[~m.typ.isin(["Gast", "Persönliche/r Mitarbeiter/in", "leer", "unbestimmt"])]
RANK = iv.groupby(["org_einzel", "typ"]).agg(Badge_Monate=("date", "count"), Personen=("name_clean", "nunique")).reset_index().sort_values("Badge_Monate", ascending=False)
RANK["Rang"] = RANK.Badge_Monate.rank(ascending=False, method="min").astype(int)
RANK = RANK.rename(columns={"org_einzel": "Organisation", "typ": "Typ", "Badge_Monate": "Badge-Monate"})

for n, df_ in [("TYP", TYP), ("UNT", UNT), ("SEKT", SEKT), ("ZR", ZR), ("RANK", RANK)]:
    df_.to_csv(os.path.join(SP, f"cmp_{n}.csv"), index=False)

if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 60); pd.set_option("display.max_rows", 200)
    print("Monate", NM)
    print(TYP.to_string(index=False))
    print(UNT.drop(columns=["Personen (Namen)"]).to_string(index=False))
    print(SEKT.drop(columns=["Private Unternehmen", "Kant./komm. Unternehmen", "Verbände"]).to_string(index=False))
    print(RANK.head(40).to_string(index=False))
    print(RANK[RANK.Typ.isin([BB])].to_string(index=False))
