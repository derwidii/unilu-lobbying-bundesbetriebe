"""Melderegister der EFK: Zuwendungen von Bundesbetrieben im Vergleich mit privaten Unternehmen (Kapitel 3.1, Anhang A.6)."""

import re
import urllib.request
from pathlib import Path

import pandas as pd

# Stand der Arbeit: wöchentliche Aktualisierung vom 31.10.2026 (Commit c1ebb4c), abgerufen am 2.11.2026.
# Für den aktuellen Stand "c1ebb4ced1a5a24f233d22a1bfb8f53e40f3aa95" durch "HEAD" ersetzen und rohdaten/ leeren.
BASE = "https://raw.githubusercontent.com/lgnbhl/swiss-political-financing/c1ebb4ced1a5a24f233d22a1bfb8f53e40f3aa95/data/de/exports/"
DATEN = Path(__file__).resolve().parents[2] / "final_daten" / "1_Melderegister"
if not DATEN.parent.is_dir():  # nur das Repository vorhanden: Ordner daten/ im Repository
    DATEN = Path(__file__).resolve().parents[1] / "daten" / "1_Melderegister"
ROH = DATEN / "rohdaten"
OUT = DATEN / "ergebnisse" / "Melderegister_Vergleich_Firmen.xlsx"
OUT.parent.mkdir(parents=True, exist_ok=True)

# Bundesbetriebe (26 Untersuchungseinheiten); bei der SRG spenden die
# Regionalgesellschaften (Traegerschaften), nicht die SRG SSR selbst.
BUNDESBETRIEB = {
    r"\bSRG\b|\bSSR\b|Radio- und Fernsehgenossenschaft Zürich Schaffhausen": "SRG (Regionalgesellschaften)",
    r"Swisscom": "Swisscom",
}

# Mehrheitlich oeffentliche Unternehmen von Kantonen und Gemeinden (Perimeter "weit")
OEFFENTLICH = {
    r"^BKW": "BKW",
    r"^Axpo": "Axpo",
    r"^Alpiq": "Alpiq",
    r"^EKZ": "EKZ",
    r"^Romande Energie": "Romande Energie",
    r"^Groupe E": "Groupe E",
    r"^Service Industriels de Genève": "SIG Genève",
    r"^Repower": "Repower",
    r"^St\. Gallisch-Appenzellische Kraftwerke": "SAK",
    r"^FMV SA": "FMV",
    r"^Swisspower": "Swisspower",
    r"^Grand Dixence": "Grande Dixence",
    r"^Ville de Lausanne": "Ville de Lausanne",
    r"^Energiedienst Holding|^enalpin": "Energiedienst/enalpin (EnBW)",
}

# Private Unternehmen ohne Rechtsformzusatz im Namen. Flughafen Zuerich: boersenkotiert,
# Kanton und Stadt Zuerich halten zusammen keine Mehrheit.
PRIVAT_EXTRA = [
    r"^AXA Versicherungen$", r"^EBL \(Genossenschaft Elektra Baselland\)", r"^Raiffeisen",
    r"^N[eé]stl[eé] S\.A", r"^Swiss Re", r"^Helvetia", r"^Credit Suisse", r"^Philip Morris",
    r"^Zürich Versicherung", r"^Schweizerische Mobiliar", r"^Bucher Industries", r"^Groupe Mutuel",
    r"^PAMAG", r"^SwissLife", r"^Union Bancaire Privée", r"^Flughafen Zürich",
]

# Vereinheitlichung von Schreibvarianten derselben Firma
FIRMA_KANON = {
    r"^UBS": "UBS",
    r"Julius B(ae|ä|a)r": "Julius Bär",
    r"^Z(ü|ue)rich Versicherung": "Zurich Versicherung",
    r"^Swiss International Air Lines|^SWISS INTERNATIONAL AIR LINES": "Swiss International Air Lines",
    r"^Schindler|^SCHINDLER": "Schindler",
    r"Mobiliar": "Mobiliar",
    r"^AXA|^Axa": "AXA",
    r"^Swiss Re": "Swiss Re",
    r"^Holcim": "Holcim",
    r"Roche": "Roche",
    r"^Novartis": "Novartis",
    r"^Swiss ?Life": "Swiss Life",
    r"^N[eé]stl[eé]": "Nestlé",
    r"^Raiffeisen": "Raiffeisen",
    r"^Helvetia": "Helvetia",
    r"^Credit Suisse": "Credit Suisse",
    r"^PAMAG": "PAMAG",
    r"^Baloise": "Baloise",
    r"^SIX|^Six Group": "SIX",
    r"^Aneba|^ANEBA": "Aneba",
    r"^Bucher Indust": "Bucher Industries",
    r"^Hesta|^HESTA": "Hesta",
    r"^Philip Morris": "Philip Morris",
    r"^Planzer": "Planzer",
    r"^Sulzer": "Sulzer",
    r"^ARTEMIS": "Artemis",
}

# Schreibvarianten desselben Gebers, die sonst Mehrfachmeldungen verdecken (vor der Bereinigung angewandt).
# Die Suche nach Zuwendungen mit gleichem Termin, Akteur, Betrag und Datum, aber anderem Gebernamen ergab nur diesen Fall.
GEBER_VARIANTEN = {
    "CGI Chambre genevoise imobilière": "Chambre genevoise immobilière",
}

RECHTSFORM = re.compile(r"\b(?:AG|SA|Ltd|LTD|GmbH|Sàrl|Sarl|Sàr|KLG|Holding|Inc)\b|\bS\.A\b|Limited|& Co|& Cie")
PARTEI = re.compile(
    r"Volkspartei|\bSVP\b|\bFDP\b|Parti Libéral|\bPLR\b|Sozialdemokratische Partei|^SP\b|"
    r"\bGRÜNE\b|^Grüne|Junge Grüne|Grünliberale|[Dd]ie Mitte|\bGLP\b|\bEVP\b|\bEDU\b|\bUDC\b|\bPS\b|"
    r"Union Démocratique du Centre|Parti socialiste|Partito Socialista|Parti d[ée]mocrate|"
    r"[Ii]l Centro|Le Centre|Les Vert|Mouvement Citoyens Genevois|BastA!|sozialliberale Mitte"
)
STIFTUNG = re.compile(r"Stiftung|Foundation|Fondation|Fondazione|Fonds\b|Kulturfonds")
ZUSATZ = re.compile(r"\s*\((?:Unterstützungsbeitrag|Wahlen|Unterstützung)[^)]*\)\s*$")
BEREICH = {"votes": "Abstimmungen", "elections": "Wahlen", "party": "Parteien"}

# Namen, Abkuerzungen und Sprachvarianten der 26 Einheiten fuer die Kontrollsuche
SUCHE_26 = re.compile(
    r"\bSBB\b|\bCFF\b|\bFFS\b|\bPost\b|La Poste|\bPosta\b|RUAG|Skyguide|\bSuva\b|\bSRG\b|\bSSR\b|Swisscom|"
    r"Swissmedic|Nationalmuseum|Geistiges Eigentum|\bIGE\b|Rechtsvergleichung|Revisionsaufsicht|\bRAB\b|"
    r"METAS|Metrologie|FINMA|\bETH\b|EPFL|Paul Scherrer|\bWSL\b|Empa|Eawag|PUBLICA|\bEHB\b|Berufsbildung|"
    r"\bSERV\b|Exportrisiko|\bENSI\b|Nuklearsicherheit|Pro Helvetia|Innosuisse|compenswiss|Ausgleichsfonds|"
    r"Schweiz Tourismus|Hotelkredit|\bSGH\b|Identitas|Nationalbank|\bSNB\b|"
    r"Radio- und Fernsehgenossenschaft|\bRFZ\b|CORSI"
)


def lies(datei):
    pfad = ROH / datei
    if not pfad.exists():                      # erster Lauf: Rohdaten von GitHub sichern
        ROH.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(BASE + datei, pfad)
    return pd.read_csv(pfad, sep=";", dtype=str, encoding="utf-8-sig")


def letzte_offenlegung(decl):
    """Python-Pendant zu latest_disclosure() in R/disclosures.R."""
    cols = ["actor", "campaign_for", "candidate_party", "candidate_canton"]
    key = decl["financing_id"] + "\x1f" + decl[cols].fillna("").agg("\x1f".join, axis=1)
    budget = decl["with_budget"].eq("TRUE")
    hat_final = (~budget).groupby(key).transform("any")
    return (~budget).where(hat_final, True)


def treffer(name, muster):
    for pat, label in muster.items():
        if re.search(pat, name, flags=re.I):
            return label
    return None


def einordnen(row):
    """Gruppe und vereinheitlichter Name einer Spenderin/eines Spenders."""
    name = row["donor_company"]
    if not isinstance(name, str) or not name.strip():
        return pd.Series({"gruppe": "Natürliche Personen", "spender": "(Privatperson)"})
    name = ZUSATZ.sub("", name.strip())
    if label := treffer(name, BUNDESBETRIEB):
        return pd.Series({"gruppe": "Bundesbetriebe", "spender": label})
    if label := treffer(name, OEFFENTLICH):
        return pd.Series({"gruppe": "Kantonale/kommunale Staatsunternehmen", "spender": label})
    if RECHTSFORM.search(name) or any(re.search(p, name) for p in PRIVAT_EXTRA):
        return pd.Series({"gruppe": "Private Unternehmen", "spender": treffer(name, FIRMA_KANON) or name})
    if PARTEI.search(name):
        return pd.Series({"gruppe": "Parteien", "spender": name})
    if STIFTUNG.search(name):
        return pd.Series({"gruppe": "Stiftungen und Fonds", "spender": name})
    return pd.Series({"gruppe": "Verbände, Vereine, NGOs", "spender": name})


def main():
    contr = lies("contributions.csv")
    contr["donor_company"] = contr["donor_company"].replace(GEBER_VARIANTEN)
    decl = lies("declarations.csv")
    decl["letzte"] = letzte_offenlegung(decl)
    c = contr.merge(decl[["declaration_id", "letzte"]], on="declaration_id", how="left")
    c["chf"] = c["value_chf"].astype(float)
    c["bereich"] = c["category"].map(BEREICH)
    schritte = [("Rohdaten", c)]
    c = c[c["letzte"]].copy()
    schritte.append(("nach letzter Offenlegung", c))

    # dieselbe Spende fuer mehrere Vorlagen am selben Abstimmungstag nur einmal zaehlen
    spender_roh = c["donor_company"].fillna(c["donor_last_name"].fillna("") + " " + c["donor_first_name"].fillna(""))
    c["_k"] = c["event_date"] + "|" + c["actor"].fillna("") + "|" + spender_roh + "|" + c["value_chf"] + "|" + c["donation_date"].fillna("")
    mehrfach = (c["category"] == "votes") & c.duplicated("_k") & ~c.duplicated(["_k", "financing_id"])
    c = c[~mehrfach].drop(columns="_k")
    schritte.append(("nach Mehrfachmeldungen", c))

    bereinigung = pd.concat(
        [s.groupby("bereich").agg(zuwendungen=("chf", "size"), chf=("chf", "sum")).assign(schritt=n)
         for n, s in schritte]).reset_index()

    c = pd.concat([c, c.apply(einordnen, axis=1)], axis=1)

    gruppen = (
        c.groupby(["bereich", "gruppe"])
        .agg(spender=("spender", "nunique"), spenden=("chf", "size"), chf=("chf", "sum"))
        .reset_index()
    )
    gruppen.loc[gruppen["gruppe"] == "Natürliche Personen", "spender"] = None
    gruppen["anteil"] = gruppen["chf"] / gruppen.groupby("bereich")["chf"].transform("sum")
    gruppen = gruppen.sort_values(["bereich", "chf"], ascending=[True, False])

    firmen_gruppen = ["Bundesbetriebe", "Kantonale/kommunale Staatsunternehmen", "Private Unternehmen"]
    firmen = (
        c[c["gruppe"].isin(firmen_gruppen)]
        .groupby(["gruppe", "spender", "bereich"])
        .agg(spenden=("chf", "size"), chf=("chf", "sum"),
             anlaesse=("event_label", lambda s: " | ".join(sorted(set(s)))))
        .reset_index()
        .sort_values(["bereich", "gruppe", "chf"], ascending=[True, True, False])
    )

    pro_firma = (
        firmen.groupby(["bereich", "gruppe"])
        .agg(firmen=("spender", "size"), chf=("chf", "sum"),
             median_pro_firma=("chf", "median"), max_pro_firma=("chf", "max"))
        .reset_index()
    )

    # Zuwendungen nach Vorlage, mit Anteil der Unternehmen
    ab = c[c["bereich"] == "Abstimmungen"]
    vorlagen = ab.pivot_table(index=["event_date", "event_label"], columns="gruppe", values="chf",
                              aggfunc="sum", fill_value=0)
    vorlagen.insert(0, "zuwendungen", ab.groupby(["event_date", "event_label"]).size())
    vorlagen.insert(1, "total_chf", vorlagen[[g for g in vorlagen.columns if g != "zuwendungen"]].sum(axis=1))
    vorlagen = vorlagen.reset_index()
    vorlagen["_d"] = pd.to_datetime(vorlagen["event_date"], format="%d.%m.%Y")
    vorlagen = vorlagen.sort_values(["_d", "event_label"]).drop(columns="_d")

    # Empfaengerparteien der privaten Unternehmen
    pa = c[(c["bereich"] == "Parteien") & (c["gruppe"] == "Private Unternehmen")]
    parteien_firmen = (pa.groupby(["spender", "actor"]).agg(zuwendungen=("chf", "size"), chf=("chf", "sum"))
                       .reset_index().sort_values(["spender", "chf"], ascending=[True, False]))

    # Bundesbetriebe und Unternehmen als Kampagnenakteure (eigene Kampagnen)
    akt = decl[decl["letzte"] & (decl["category"] == "votes")]
    akteure = akt[akt["actor"].fillna("").str.contains(SUCHE_26) | akt["actor"].fillna("").str.contains(RECHTSFORM)][
        ["event_label", "actor", "with_budget", "total_income_chf", "monetary_donations_chf", "monetary_own_funds_chf"]]

    # Kontrolle: Suche nach allen 26 Einheiten unter Gebern und Akteuren (alle Bereiche, ungefiltert)
    suche = pd.concat([
        contr.loc[contr["donor_company"].fillna("").str.contains(SUCHE_26), ["category", "donor_company"]]
        .rename(columns={"donor_company": "name"}).assign(rolle="Geber"),
        decl.loc[decl["actor"].fillna("").str.contains(SUCHE_26), ["category", "actor"]]
        .rename(columns={"actor": "name"}).assign(rolle="Akteur"),
    ]).value_counts().rename("zeilen").reset_index()

    detail = c[["bereich", "event_label", "actor", "campaign_for", "gruppe", "spender",
                "donor_company", "donor_company_domicile", "donation_type", "chf",
                "donation_date", "declaration_id", "contribution_id"]]

    with pd.ExcelWriter(OUT) as xl:
        gruppen.to_excel(xl, sheet_name="Gruppen", index=False)
        pro_firma.to_excel(xl, sheet_name="Firmen_Vergleich", index=False)
        firmen.to_excel(xl, sheet_name="Firmen_einzeln", index=False)
        vorlagen.to_excel(xl, sheet_name="Vorlagen", index=False)
        parteien_firmen.to_excel(xl, sheet_name="Parteien_Firmen", index=False)
        akteure.to_excel(xl, sheet_name="Akteure", index=False)
        suche.to_excel(xl, sheet_name="Suche_26_Einheiten", index=False)
        bereinigung.to_excel(xl, sheet_name="Bereinigung", index=False)
        detail.to_excel(xl, sheet_name="Alle_Spenden", index=False)

    pd.set_option("display.width", 200)
    print(bereinigung.to_string(index=False))
    print()
    print(gruppen.to_string(index=False))
    print()
    print(pro_firma.to_string(index=False))
    print()
    print(suche.to_string(index=False))
    print()
    print(akteure.to_string(index=False))
    print(f"\nGeschrieben: {OUT}")


if __name__ == "__main__":
    main()
