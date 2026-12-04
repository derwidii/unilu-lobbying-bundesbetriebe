"""Textgrundlage und Zuordnung der Briefe (Anhang A.10, Tabelle 21). Aufruf: python textgrundlage_zuordnung.py [docs_de.parquet]"""
import json
import os
import re
import sys

import numpy as np
import pandas as pd

HIER = os.path.dirname(os.path.abspath(__file__))
DATEN = os.path.normpath(os.path.join(HIER, "..", "..", "final_daten", "3_Vernehmlassungen", "llm_pipeline"))
AUSZUG = sys.argv[1] if len(sys.argv) > 1 else os.path.join(DATEN, "docs_de.parquet")
for pfad in (AUSZUG, os.path.join(DATEN, "faelle.pkl"), os.path.join(DATEN, "ergebnisse.csv")):
    if not os.path.exists(pfad):
        sys.exit(f"Fehlt: {pfad}\nZuerst das Notebook bis und mit Abschnitt 5 ausführen (erstellt docs_de.parquet und faelle.pkl).")

# --- Namenslisten und Hilfsfunktionen aus dem Notebook übernehmen -------------------------------------------
nb = json.load(open(os.path.join(HIER, "Klassifikation_Pro_Contra.ipynb"), encoding="utf8"))
zellen = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
NB = {"re": re, "pd": pd, "np": np}
NB["MIT_VERGLEICHSGRUPPE"] = re.search(r"MIT_VERGLEICHSGRUPPE\s*=\s*(True|False)", zellen[0]).group(1) == "True"
exec(next(z for z in zellen if z.startswith("BUND = {")), NB)        # Abschnitt 1: Akteure, AKTEURE mit rx_stark
exec(next(z for z in zellen if "def briefe(" in z), NB)               # Abschnitt 3: bericht_teilen, briefe, RX_ANREDE
AKTEURE, bericht_teilen, briefe, RX_ANREDE = NB["AKTEURE"], NB["bericht_teilen"], NB["briefe"], NB["RX_ANREDE"]


def zahl(n):
    return f"{n:,}".replace(",", "'")


def zeichen(s):  # Zeichen ohne Leerraum
    return len(re.sub(r"\s", "", s))


# --- Textgrundlage --------------------------------------------------------------------------------------
docs = pd.read_parquet(AUSZUG, columns=["consultation_identifier", "document_type", "document_content_plain"])
docs["t"] = docs.document_content_plain.fillna("")
docs["document_type"] = docs.document_type.astype(str)
FR = docs[docs.document_type == "FINAL_REPORT"]
OP = docs[docs.document_type == "OPINION"]

UNLESBAR = re.compile(r"[Ā-ɏͰ-Ͽ -⁯-�]")  # fehlende Schriftzuordnung im PDF
def seiten_kennzahlen(d):
    seiten = [zeichen(p) for t in d.t for p in t.split("\f")]
    ohne_leer = (re.sub(r"\s", "", p) for t in d.t for p in t.split("\f"))   # Unicode-Leerzeichen nicht mitzählen
    unlesbar = sum(1 for s in ohne_leer if len(s) >= 30 and len(UNLESBAR.findall(s)) / len(s) > 0.3)
    return dict(dokumente=len(d), verfahren=d.consultation_identifier.nunique(), seiten=len(seiten),
                ohne_text=int((d.t.map(zeichen) == 0).sum()), seiten_unter_30=int(sum(s < 30 for s in seiten)),
                unlesbar=unlesbar, median_seiten=float(d.t.str.count("\f").add(1).median()))
k_fr, k_op = seiten_kennzahlen(FR), seiten_kennzahlen(OP)

# Verzeichnis im Ergebnisbericht: über die Überschrift oder über Seiten mit vielen Adressen
teile = [bericht_teilen(t) for t in FR.t]
v = (FR.assign(titel=[bool(x[2]) for x in teile], verz=[bool(x[1].strip()) for x in teile])
       .groupby("consultation_identifier")[["titel", "verz"]].any())

# Zerlegung der Sammeldokumente
n_briefe, ohne_anrede_vorne, seiten_je_brief = 0, 0, []
for t in OP.t:
    starts = [i for i, s in enumerate(t.split("\f")) if RX_ANREDE.search(s[:3000])]
    ohne_anrede_vorne += (not starts or starts[0] != 0)
    bl = briefe(t)
    n_briefe += len(bl)
    seiten_je_brief += [b["seite_bis"] - b["seite_von"] + 1 for b in bl]

# --- Zuordnung und Codierung ----------------------------------------------------------------------------
F = pd.read_pickle(os.path.join(DATEN, "faelle.pkl"))
E = pd.read_csv(os.path.join(DATEN, "ergebnisse.csv"), low_memory=False)

bf = [b for l in F[(F.gruppe == "Bund") & F.llm].briefe for b in l]       # Briefe, die das Modell erhielt
fundort = pd.Series([b["fundort"] for b in bf]).value_counts()
gekuerzt = sum("[... Mitte des Briefs gekürzt ...]" in b["text"] for b in bf)
verworfen = E[E.brief_zuordnung == "falsch"].groupby("gruppe").size()

# Stellungnahmen ohne zugeordneten Brief: kommt der Name im Text der Stellungnahmen überhaupt vor?
st = E[E.teilnahme == "eigene_stellungnahme"].assign(brief=lambda d: d.n_briefe > 0)
op_text = OP.groupby("consultation_identifier").t.apply("\f".join)
def grund(r):
    t = op_text.get(r.consultation_identifier)
    if t is None:
        return "keine Stellungnahmen im Datensatz"
    return "Name nicht in Briefkopf oder Signatur" if AKTEURE[r.akteur]["rx_stark"].search(t) else "Name nirgends im Text"
ohne = st[~st.brief].copy()
ohne["grund"] = ohne.apply(grund, axis=1)

ex = st[(st.absender_typ == "Bundesrat/Verwaltung") & st.abweichung_eigner.notna()]
abw = ex.groupby(["gruppe", "brief"]).abweichung_eigner.agg(["size", "mean"])

# --- Ausgabe --------------------------------------------------------------------------------------------
sb = st[st.gruppe == "Bund"]
g = ohne[ohne.gruppe == "Bund"].grund.value_counts()
zeilen = [
    ("Deutsche Ergebnisberichte", zahl(k_fr["dokumente"]),
     f"zu {zahl(k_fr['verfahren'])} Verfahren, {zahl(k_fr['seiten'])} Seiten; {k_fr['ohne_text']} ohne Text"),
    ("Verfahren mit erkanntem Verzeichnis", zahl(int(v.verz.sum())),
     f"{zahl(int(v.titel.sum()))} über die Überschrift, {int(v.verz.sum() - v.titel.sum())} nur über Seiten mit Adressen"),
    ("Sammeldokumente mit Stellungnahmen", zahl(k_op["dokumente"]),
     f"zu {zahl(k_op['verfahren'])} Verfahren, {zahl(k_op['seiten'])} Seiten; {k_op['ohne_text']} Dokumente ohne Text, "
     f"{zahl(k_op['seiten_unter_30'])} Seiten mit weniger als 30 Zeichen, {k_op['unlesbar']} Seiten mit unlesbaren Zeichenfolgen"),
    ("Einzelbriefe nach Zerlegung", zahl(n_briefe),
     f"im Median {np.median(seiten_je_brief):.0f} Seiten; {ohne_anrede_vorne} Dokumente beginnen mit Seiten ohne Anrede"),
    ("Briefe an das Modell, Bundesbetriebe", zahl(len(bf)),
     f"{fundort.get('Briefkopf', 0)} über den Briefkopf, {fundort.get('Signatur', 0)} über die Signatur zugeordnet; "
     f"{len(bf) - gekuerzt} vollständig, {gekuerzt} in der Mitte gekürzt"),
    ("Vom Modell verworfene Zuordnungen", zahl(int(verworfen.sum())),
     f"{verworfen.get('Bund', 0)} bei Bundesbetrieben, {verworfen.get('Vergleich', 0)} bei der Vergleichsgruppe"),
    ("Stellungnahmen der Bundesbetriebe", zahl(len(sb)),
     f"{int(sb.brief.sum())} mit zugeordnetem Brief, {int((~sb.brief).sum())} allein aus dem Ergebnisbericht codiert"),
    ("davon ohne zugeordneten Brief", zahl(int((~sb.brief).sum())),
     f"{g.get('keine Stellungnahmen im Datensatz', 0)} ohne Stellungnahmen im Datensatz, "
     f"{g.get('Name nirgends im Text', 0)} Name nirgends im Text der Stellungnahmen, "
     f"{g.get('Name nicht in Briefkopf oder Signatur', 0)} Name nicht in Briefkopf oder Signatur"),
    ("Abweichung nach Hauptmass, mit / ohne Brief",
     f"{abw.loc[('Bund', True), 'mean']:.1%} / {abw.loc[('Bund', False), 'mean']:.1%}",
     f"Vorlagen von Bundesrat und Verwaltung, n = {abw.loc[('Bund', True), 'size']} und {abw.loc[('Bund', False), 'size']}"),
]
print("Tabelle 21: Textgrundlage, Zerlegung und Zuordnung der Briefe in Zahlen\n")
for z in zeilen:
    print(f"{z[0]:<45} {z[1]:>15}   {z[2]}")

print("\nWeitere Zahlen im Text von Anhang A.10")
print(f"- Seiten der Sammeldokumente mit weniger als 30 Zeichen: {k_op['seiten_unter_30'] / k_op['seiten']:.1%}")
print(f"- Sammeldokument im Median: {k_op['median_seiten']:.0f} Seiten")
print(f"- Vergleichsgruppe, Abweichung nach Hauptmass mit / ohne Brief: "
      f"{abw.loc[('Vergleich', True), 'mean']:.1%} / {abw.loc[('Vergleich', False), 'mean']:.1%} "
      f"(n = {abw.loc[('Vergleich', True), 'size']} und {abw.loc[('Vergleich', False), 'size']})")
print("- Stellungnahmen ohne Brief nach Grund und Gruppe:")
print(pd.crosstab(ohne.grund, ohne.gruppe, margins=True, margins_name="Total").to_string())
