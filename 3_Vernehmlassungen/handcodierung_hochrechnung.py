"""Einfluss der Handcodierung auf das Hauptmass und Hochrechnung mit den Stichproben (Kapitel 3.4.6, Anhang A.14)."""
import os
import re

import numpy as np
import pandas as pd

DATEN = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "final_daten", "3_Vernehmlassungen"))
if not os.path.isdir(DATEN):
    DATEN = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "daten", "3_Vernehmlassungen"))
P = os.path.join(DATEN, "llm_pipeline")
E = pd.read_csv(os.path.join(P, "ergebnisse.csv"))

VERBAENDE = ["economiesuisse", "SGV", "Arbeitgeberverband", "Bauernverband", "Bankiervereinigung",
             "SGB", "KV Schweiz", "Travail.Suisse"]
KONKURRENTEN = ["Sunrise", "Salt", "BLS"]
STUFE = {"zustimmung": 0, "zustimmung_mit_aenderungen": 1, "grundlegende_vorbehalte": 2, "ablehnung": 3}
KRIT = {"a": "a_kernelement", "b": "b_kerngeschaeft", "c": "c_mehr_als_vorlage", "d": "d_keines"}


def haupt(pos, krit):
    t = set(krit.split("; ")) - {""} if isinstance(krit, str) else set()
    if pos == "grundlegende_vorbehalte" and t and t <= {"b_kerngeschaeft", "d_keines"}:
        return "zustimmung_mit_aenderungen"
    return pos


def gruppe(d):
    return np.where(d.gruppe == "Bund", "Bundesbetriebe",
                    np.where(d.akteur.isin(VERBAENDE), "Verbände", np.where(d.akteur.isin(KONKURRENTEN), "Konkurrenten", "")))


def kriterien_hand():
    teile = []
    for datei, blatt in [("handcodes_kriterien.xlsx", "Kriterien"), ("validierung_stichprobe2.xlsx", "Stichprobe"),
                         ("validierung_stichprobe3.xlsx", "Stichprobe")]:
        k = pd.read_excel(os.path.join(P, datei), sheet_name=blatt)
        teile.append(k.loc[k.hand_kriterien.notna() & (k.hand_kriterien.astype(str).str.strip() != ""), ["fall_id", "hand_kriterien"]])
    k = pd.concat(teile).drop_duplicates("fall_id", keep="last")
    k["hand_kriterien"] = k.hand_kriterien.astype(str).map(lambda s: "; ".join(KRIT[x] for x in re.findall(r"[abcd]", s.lower())))
    return k


def abweichungen(h):
    h = h.merge(E[["fall_id", "position_llm", "kriterien_llm"]], on="fall_id").merge(kriterien_hand(), on="fall_id", how="left")
    h = h[h.hand_teilnahme.notna() & (h.hand_teilnahme.astype(str).str.strip() != "")]
    h["hand_position"] = np.where(h.hand_teilnahme == "eigene_stellungnahme", h.hand_position, "nicht_anwendbar")
    p = h[h.hand_position.map(STUFE).notna() & h.position_llm.map(STUFE).notna()]
    hand = sum(STUFE[haupt(a, b)] >= 2 for a, b in zip(p.hand_position, p.hand_kriterien))
    modell = sum(STUFE[haupt(a, b)] >= 2 for a, b in zip(p.position_llm, p.kriterien_llm))
    return hand, modell


# 1 Anteil handcodierter Stellungnahmen mit Gesamthaltung (Basis von Tabelle 9)
ex = E[(E.teilnahme == "eigene_stellungnahme") & (E.absender_typ == "Bundesrat/Verwaltung") & E.abweichung_eigner.notna()].copy()
ex["g"] = gruppe(ex)
print("Handcodiert:")
for g in ["Bundesbetriebe", "Verbände", "Konkurrenten"]:
    d = ex[ex.g == g]
    print(f"  {g:<15} {(d.code_quelle == 'Hand').sum():>3} von {len(d):>5} ({(d.code_quelle == 'Hand').mean():.0%})")

# 2 Hauptmass mit Handcodierung und allein mit den Codes des Modells
m = E[(E.teilnahme_llm == "eigene_stellungnahme") & (E.absender_typ == "Bundesrat/Verwaltung")].copy()
m["st"] = [STUFE.get(haupt(p, k)) for p, k in zip(m.position_llm, m.kriterien_llm)]
m = m[m.st.notna()]
m["g"] = gruppe(m)
anteil_modell = {}
print("\nAbweichung nach dem Hauptmass:")
for g in ["Bundesbetriebe", "Verbände"]:
    mit, ohne = ex[ex.g == g].abweichung_eigner.mean(), (m[m.g == g].st >= 2).mean()
    anteil_modell[g] = ohne
    print(f"  {g:<15} mit Handcodierung {mit:.1%} (n={(ex.g == g).sum()}), nur Modell {ohne:.1%} (n={(m.g == g).sum()})")

# 3 Abweichungen in den Stichproben: Handcodierung gegen Modell
s1 = pd.read_excel(os.path.join(P, "validierung_stichprobe.xlsx"), sheet_name="Stichprobe").set_index("fall_id")
rev = pd.read_excel(os.path.join(P, "handcodes_revision_strenger.xlsx"), sheet_name="Revision").set_index("fall_id")
s1.update(rev[["hand_teilnahme", "hand_position"]])
s1 = s1.reset_index()[["fall_id", "hand_teilnahme", "hand_position"]]
s2 = pd.read_excel(os.path.join(P, "validierung_stichprobe2.xlsx"), sheet_name="Stichprobe")[["fall_id", "hand_teilnahme", "hand_position"]]
s3 = pd.read_excel(os.path.join(P, "validierung_stichprobe3.xlsx"), sheet_name="Stichprobe")[["fall_id", "hand_teilnahme", "hand_position"]]
bund = set(E.fall_id[E.gruppe == "Bund"])
S = {
    "Stichprobe 1 (Bundesbetriebe)": abweichungen(s1),
    "Stichprobe 2 (Bundesbetriebe)": abweichungen(s2[s2.fall_id.isin(bund)]),
    "Stichprobe 2 (Vergleichsgruppe)": abweichungen(s2[~s2.fall_id.isin(bund)]),
    "Stichprobe 3 (Dachverbände)": abweichungen(s3),
}
print("\nAbweichungen in den Stichproben (Hand / Modell):")
for k, (h, mo) in S.items():
    print(f"  {k:<33} {h:>3} / {mo:>3}")

# 4 Hochrechnung der Modellcodes mit dem Verhältnis Hand zu Modell
def hoch(g, teile):
    h = sum(S[t][0] for t in teile)
    mo = sum(S[t][1] for t in teile)
    print(f"  {g:<15} {anteil_modell[g]:.1%} x {h}/{mo} = {anteil_modell[g] * h / mo:.1%}   ({' + '.join(teile)})")

print("\nHochrechnung:")
hoch("Bundesbetriebe", ["Stichprobe 1 (Bundesbetriebe)", "Stichprobe 2 (Bundesbetriebe)"])
hoch("Verbände", ["Stichprobe 2 (Vergleichsgruppe)", "Stichprobe 3 (Dachverbände)"])
hoch("Bundesbetriebe", ["Stichprobe 2 (Bundesbetriebe)"])
