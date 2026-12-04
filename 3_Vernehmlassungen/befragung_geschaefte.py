"""Abweichung bei den Geschäften, die die Betriebe in der Befragung als ihre wichtigsten nennen (Kapitel 3.3.5 und 3.3.6)."""
import os
import pandas as pd

DATEN = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "final_daten", "3_Vernehmlassungen"))
if not os.path.isdir(DATEN):  # nur das Repository vorhanden: Ordner daten/ im Repository
    DATEN = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "daten", "3_Vernehmlassungen"))
E = pd.read_csv(os.path.join(DATEN, "llm_pipeline", "ergebnisse.csv"))

# Stellungnahmen mit Gesamthaltung zu Vorlagen von Bundesrat und Verwaltung (Basis von Tabelle 9 und 10)
B = E[(E.gruppe == "Bund") & E.abweichung_eigner.notna()].copy()

RPV = r"regionalen Personenverkehr|Personenbeförderungsgesetz"
# In der Befragung genannte Geschäfte (Frage 9), als Suchmuster im Titel der Vorlage
GESCHAEFTE = {
    "Post": RPV + r"|Postgesetz|Postorganisation",                      # Postgesetzgebung, RPV (PostAuto)
    "SBB": RPV + r"|Gütertransport|Schweiz–EU",                         # RPV-Reform, Gütertransportgesetz, Paket Schweiz-EU
    "Swisscom": r"Fernmeldegesetz|Fernmeldedienste|Breitband|Kartellgesetz",  # FMG, Glasfaser/Breitband, Kartellrecht
}
AUSSCHLUSS = r"Überwachung"  # BÜPF-Erlasse gehören nicht zu den genannten Dossiers

idx = []
for akteur, muster in GESCHAEFTE.items():
    s = B[(B.akteur == akteur) & B.titel.str.contains(muster, case=False) & ~B.titel.str.contains(AUSSCHLUSS, case=False)]
    idx += list(s.index)
    print(f"{akteur}: {len(s)} Stellungnahmen zu genannten Geschäften, davon {int(s.abweichung_eigner.sum())} mit Abweichung")
    for _, r in s.sort_values("jahr").iterrows():
        print(f"   {r.jahr}  {r.position_haupt:<28} {r.titel[:100]}")

drei = B[B.akteur.isin(GESCHAEFTE)]
gen, rest = drei[drei.index.isin(idx)], drei[~drei.index.isin(idx)]
print(f"\nGenannte Geschäfte: {int(gen.abweichung_eigner.sum())} von {len(gen)} weichen ab ({gen.abweichung_eigner.mean():.0%})")
print(f"Übrige Vorlagen:    {int(rest.abweichung_eigner.sum())} von {len(rest)} weichen ab ({rest.abweichung_eigner.mean():.0%})")

# Regionaler Personenverkehr und UVEK-Befund
rpv = B[B.titel.str.contains(RPV, case=False)]
print(f"\nRPV-Vorlagen: {rpv.consultation_identifier.nunique()} Vorlagen, {len(rpv)} Stellungnahmen "
      f"({', '.join(sorted(rpv.akteur.unique()))}), davon {int(rpv.abweichung_eigner.sum())} mit Abweichung; "
      f"Positionen: {rpv.position_haupt.value_counts().to_dict()}")
uvek = B[B.eigner_dep == "UVEK"]
eigen, fremd = uvek[uvek.eigner_eroeffnet == True], uvek[uvek.eigner_eroeffnet == False]
ohne = eigen[~eigen.titel.str.contains(RPV, case=False)]
print(f"UVEK-Betriebe, Vorlagen des UVEK: {eigen.abweichung_eigner.mean():.1%} (n={len(eigen)}); "
      f"ohne RPV: {ohne.abweichung_eigner.mean():.1%} (n={len(ohne)}); andere Departemente: {fremd.abweichung_eigner.mean():.1%} (n={len(fremd)})")

# Kleinere Einheiten: Teilnahme an Vorlagen zu ihren genannten Geschäften
KLEIN = {
    "Swissmedic": r"Heilmittel|Medizinprodukt",
    "SGH": r"Beherbergung",
    "RUAG": r"Rüstungsunternehmen",
}
print()
for akteur, muster in KLEIN.items():
    s = E[(E.akteur == akteur) & E.titel.str.contains(muster, case=False)]
    print(f"{akteur}: {len(s)} Vorlagen, Teilnahme: {s.teilnahme.value_counts().to_dict()}")
    for _, r in s.sort_values("jahr").iterrows():
        print(f"   {r.jahr}  {r.teilnahme:<22} {r.titel[:100]}")
