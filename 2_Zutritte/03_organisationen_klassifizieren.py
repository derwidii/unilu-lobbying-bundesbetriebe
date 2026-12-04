"""Schritt 3: Ordnet jede Organisationsangabe im Register einem Typ und einer Branche zu."""
import pandas as pd, re, os, json

DATEN = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "final_daten", "2_Zutritte"))
SP = os.path.join(DATEN, "ergebnisse")
N = json.load(open(os.path.join(DATEN, "personen_korrekturen.json"), encoding="utf-8"))  # lokale Datei mit Personennamen, nicht im Repository
m = pd.read_csv(os.path.join(SP, "monthly.csv"))
m["org"] = m["org"].fillna("")
m["function"] = m["function"].fillna("")
# PDF-Artefakte bei Namen (abgetrennter Anfangsbuchstabe), Reihenfolge-Varianten
m["name_clean"] = m["name_clean"].str.replace(r"^(\w) (\w)", r"\1\2", regex=True)
m["name_clean"] = m["name_clean"].replace(N["verklebter_name_monat"]).replace(N["schreibweisen_klassifikation"])

# (regex auf Organisationsangabe, Organisation, Typ, Branche)
BB, OEU, PU, AG_, WV, BV, GW, NGO, OH, PA, PG, UK = (
    "Bundesbetrieb (SPK-N)", "Öffentliches Unternehmen (Kanton/Gemeinde)", "Privates Unternehmen", "Agentur/Beratung",
    "Wirtschafts-/Branchenverband", "Berufsverband", "Gewerkschaft/Personalverband", "NGO/Zivilgesellschaft",
    "Öffentliche Hand (Kantone/Städte)", "Partei", "Parlamentarische Gruppe", "unbestimmt")
RULES = [
    (r"Swisscom", "Swisscom", BB, "Telekommunikation"),
    (r"SBB AG", "SBB", BB, "Bahn/ÖV"),
    (r"Schweizerische Post", "Post", BB, "Post/Logistik"),
    (r"SRG SSR", "SRG SSR", BB, "Medien"),
    (r"Liberty Global|^UPC$", "Sunrise/UPC (Liberty Global)", PU, "Telekommunikation"),
    (r"Swiss International Air Lines", "SWISS", PU, "Luftfahrt/Rüstung"),
    (r"Julius Bär", "Bank Julius Bär", PU, "Finanz"),
    (r"^Raiffeisen", "Raiffeisen Schweiz", PU, "Finanz"),
    (r"Groupe Mutuel", "Groupe Mutuel", PU, "Versicherung"),
    (r"Migros", "Migros-Genossenschafts-Bund", PU, "Detailhandel"),
    (r"comparis", "comparis.ch", PU, "Versicherung"),
    (r"^KPMG", "KPMG", PU, "Revision/Treuhand"),
    (r"^Galenica", "Galenica", PU, "Pharma/Heilmittel"),
    (r"Dreamlab", "Dreamlab Technologies", PU, "Telekommunikation"),
    (r"^Baubranche", "Baubranche (lt. Lobbywatch Sika Schweiz)", PU, "Bau"),
    (r"^Axpo", "Axpo", OEU, "Energie"),
    (r"^ewz$", "ewz", OEU, "Energie"),
    (r"Swisspower", "Swisspower", OEU, "Energie"),
    (r"Zürcher Kantonalbank", "Zürcher Kantonalbank", OEU, "Finanz"),
    (r"furrerhugi|Les Tailleurs", "furrerhugi / Les Tailleurs", AG_, ""),
    (r"Farner", "Farner Consulting", AG_, ""),
    (r"dynamics|Dynamic Group", "Dynamics Group", AG_, ""),
    (r"ellips", "ellips public affairs", AG_, ""),
    (r"^BCW$", "BCW", AG_, ""), (r"Hotz Comm", "Hotz Communications", AG_, ""), (r"Köhler, Stüdeli", "Köhler, Stüdeli & Partner", AG_, ""),
    (r"Mr\. Campaigning", "Mr. Campaigning", AG_, ""), (r"Mutter & Partner", "Mutter & Partner", AG_, ""), (r"Perron Campaigns", "Perron Campaigns", AG_, ""),
    (r"politimpuls", "politimpuls", AG_, ""), (r"pluswert", "pluswert", AG_, ""), (r"polsan", "polsan", AG_, ""),
    (r"Swiss Communication Agency", "Swiss Communication Agency", AG_, ""), (*N["agenturen"]["a"], AG_, ""),
    (*N["agenturen"]["b"], AG_, ""), (r"Addfluence", "Addfluence", AG_, ""),
    (r"Kommunikationsplan|Bertakomm", "Kommunikationsplan/Bertakomm", AG_, ""), (r"POLITIKWERKSTATT", "Politikwerkstatt", AG_, ""),
    (r"Dedale", "Dedale Solutions", AG_, ""), (r"^MC&P$", "MC&P", AG_, ""),
    (r"^Politische Berater$", "Farner Consulting", AG_, ""),          # lt. Lobbywatch
    (r"^Politischer Berater$", "ellips public affairs", AG_, ""),      # lt. Lobbywatch
    (*N["agenturen"]["c"], AG_, ""),                                  # lt. Lobbywatch
    (*N["agenturen"]["d"], AG_, ""),                                  # lt. Lobbywatch
    (r"Leiter Kommunikation & Public Affairs / Mitglied der Geschäftsleitung", "Swissmem", WV, "Industrie/Rüstung"),  # lt. Lobbywatch
    (r"Verantwortliche Interne Kommunikation", "Pro Infirmis", NGO, ""),  # lt. Lobbywatch
    # Wirtschafts-/Branchenverbände mit Branche
    (r"economiesuisse", "economiesuisse", WV, "Dachverband"), (r"Arbeitgeberverband", "Schweizerischer Arbeitgeberverband", WV, "Dachverband"),
    (r"Gewerbeverband|sgv-usam", "Schweizerischer Gewerbeverband", WV, "Dachverband"), (r"Centre patronal", "Centre patronal", WV, "Dachverband"),
    (r"Fédération des Entreprises Romandes|^FER$", "FER", WV, "Dachverband"), (r"Handelskammer|CCIF", "Handelskammern", WV, "Dachverband"),
    (r"Swissmem", "Swissmem", WV, "Industrie/Rüstung"), (r"Aerosuisse|PGLR", "Aerosuisse / PG Luft- und Raumfahrt", WV, "Luftfahrt/Rüstung"),
    (r"Bankiervereinigung", "Schweizerische Bankiervereinigung", WV, "Finanz"), (r"Banquiers Privés", "Vereinigung Schweizerischer Privatbanken", WV, "Finanz"),
    (r"Kantonalbanken", "Verband Schweizerischer Kantonalbanken", WV, "Finanz"),
    (r"Versicherungsverband", "Schweizerischer Versicherungsverband SVV", WV, "Versicherung"), (r"santésuisse", "santésuisse", WV, "Versicherung"),
    (r"[Ii]nterpharma", "Interpharma", WV, "Pharma/Heilmittel"), (r"Intergenerika", "Intergenerika", WV, "Pharma/Heilmittel"),
    (r"scienceindustries", "scienceindustries", WV, "Pharma/Heilmittel"), (r"Swiss Medtech", "Swiss Medtech", WV, "Pharma/Heilmittel"),
    (r"PharmaSuisse", "pharmaSuisse", BV, "Pharma/Heilmittel"),
    (r"V[öo]V", "Verband öffentlicher Verkehr", WV, "Bahn/ÖV"), (r"LITRA", "LITRA", WV, "Bahn/ÖV"),
    (r"verladenden Wirtschaft|^Geschäftsführer VAP", "VAP Verband der verladenden Wirtschaft", WV, "Bahn/ÖV"),
    (r"ASTAG", "ASTAG Nutzfahrzeugverband", WV, "Post/Logistik"), (r"auto-schweiz|Auto Schweiz|strasseschweiz|VFAS|Vfas", "Strassen-/Autoverbände", WV, "Strasse"),
    (r"Union des Radios Régionales", "Union des Radios Régionales Romandes", WV, "Medien"), (r"KS/CS Kommunikation Schweiz", "KS/CS Kommunikation Schweiz", WV, "Medien"),
    (r"VSE|AES|Elektrizitätsunternehmen", "VSE Verband Schweizerischer Elektrizitätsunternehmen", WV, "Energie"),
    (r"Gasindustrie", "Verband der Schweizerischen Gasindustrie", WV, "Energie"),
    (r"Swissolar|AEE Suisse|Biomasse|Swiss Small Hydro|Biofluels|wisscleantech|Solar Agentur", "Erneuerbare-/Cleantech-Verbände", WV, "Energie"),
    (r"Tourismus-Verband", "Schweizer Tourismus-Verband", WV, "Tourismus"), (r"hotelleriesuisse", "hotelleriesuisse", WV, "Tourismus"),
    (r"[Gg]astro ?[Ss]uisse", "GastroSuisse", WV, "Tourismus"), (r"Seilbahnen", "Seilbahnen Schweiz", WV, "Tourismus"),
    (r"EXPERTsuisse", "EXPERTsuisse", WV, "Revision/Treuhand"), (r"Treuhand Suisse", "Treuhand Suisse", WV, "Revision/Treuhand"),
    (r"Bauernverband|Bauernband|Prometerre|Bio Suisse|IG Bauern|JardinSuisse|vignerons|Apisuisse|Kleinbauern|Uniterre|Fischzentrum|Jagd Schweiz", "Landwirtschaftsverbände", WV, "Landwirtschaft"),
    (r"Suisseculture|Musikrat|SONART|Sonart|EXPO EVENT", "Kulturverbände", WV, "Kultur"),
    (r"Baumeister|entrepreneurs|suissetec|Suissetec|CEMSUISSE|Cemsuisse|EIT\.swiss", "Bauverbände", WV, "Bau"),
    (r"Retail Federation|Brauerei|Bäcker|Suissenégoce|Spitex privée|Swiss Leading Hospitals|Kibesuisse|Swiss Top Sports|Zoosuisse|HEV|Casafair|Wohnbaugenoss|Bildungskommission ICT|Energie & Umwelt|savoirsuisse", "übrige Branchenverbände", WV, ""),
    (r"^Piratenpartei", "Piratenpartei", "Partei", ""),
    (r"Gehörlosenbund", "Schweizerischer Gehörlosenbund", NGO, ""),
    (r"Junge Mitte|junge Mitte|Mitte Frauen|Junge SVP|junge grüne|SVP |UDC |PLR |SP Frauen|Schweizer Demokraten|députée UDC|FDP", "Parteien", PA, ""),
    (r"Directeur SSE / SBV", "Bauverbände", WV, "Bau"),
    (r"^VBSA$", "VBSA (Abfallverwertung)", WV, ""),
    (r"^Président SER$", "Syndicat des enseignants romands SER", BV, ""),
    (r"AvenirSocial|SF MVB", "Berufsverbände", BV, ""),
    (r"Fonctionnaires de Police", "Berufsverbände", BV, ""),
    # Gewerkschaften einzeln
    (r"Gewerkschaftsbund|Union syndicale|Ökonom SGB|SGB Zentral|Schweizerischer Gewerkschaftsbund", "Schweizerischer Gewerkschaftsbund SGB", GW, ""),
    (r"Travail\.Suisse", "Travail.Suisse", GW, ""), (r"^Unia$", "Unia", GW, ""), (r"transfair", "transfair", GW, "Bundesbetriebe (Personal)"),
    (r"Personalverband des Bundes", "Personalverband des Bundes PVB", GW, "Bundesbetriebe (Personal)"), (r"^SEV ", "SEV Gewerkschaft des Verkehrspersonals", GW, "Bahn/ÖV"),
    (r"VPOD", "VPOD/SSP", GW, ""),
    # Berufsverbände
    (r"Anwaltsverband|freier Berufe|FMH|Médecins|Physioswiss|SBK|Pflegefach|FSP|Dermatolog|Ordine dei Medici|LCH|Polizei|Kaufmännischer Verband|Offiziers|ufficiali", "Berufsverbände", BV, ""),
    # Gewerkschaften
    (r"Gewerkschaft|syndical|Unia|Travail\.Suisse|transfair|Personalverband|VPOD|SGB", "Gewerkschaften/Personalverbände", GW, ""),
    # Öffentliche Hand
    (r"Canton|Cantone|Kanton|Etat de|Consigliere|Regierungsrat|Städteverband", "Kantone/Städte", OH, ""),
    # Parteien / Parl. Gruppen
    (r"Partei|Mitte|SVP|UDC|PLR|SP Frauen|junge grüne|Schweizer Demokraten|FDP", "Parteien", PA, ""),
    (r"Parl\. Gruppe|PG |Groupe interparlementaire", "Parlamentarische Gruppen", PG, ""),
]


def classify(org):
    o = org.strip()
    for rx, name, typ, br in RULES:
        if re.search(rx, o):
            return name, typ, br
    return (o if o and o not in ("--",) else "unbestimmt"), (NGO if o not in ("--", "") else UK), ""


def record(row):
    k = row.kat
    if k == "Interessenvertretung":
        return pd.Series(classify(row.org))
    return pd.Series((k, k, ""))


m[["organisation", "typ", "branche"]] = m.apply(record, axis=1)
# Variante B: verdeckte Public-Affairs-Zugänge der Bundesbetriebe
m["organisation_B"] = m["organisation"]; m["typ_B"] = m["typ"]; m["branche_B"] = m["branche"]
for v in N["verdeckte_zugaenge"]:
    sel = m.name_clean == v["person"]
    if v["nur_kategorie"]:
        sel &= m.kat == v["nur_kategorie"]
    m.loc[sel, ["organisation_B", "typ_B", "branche_B"]] = [v["organisation"], BB, v["branche"]]
m.to_csv(os.path.join(SP, "monthly_classified.csv"), index=False)

if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 300)
    print(m.groupby("typ").agg(badge_monate=("date", "count"), personen=("name_clean", "nunique"), orgs=("organisation", "nunique")).sort_values("badge_monate", ascending=False))
    ngo = m[(m.typ == NGO)].groupby("organisation").size().sort_values(ascending=False)
    print(ngo.head(200).to_string())

# --- Einzelorganisationen für die Rangliste (Gruppenlabels auflösen, Schreibvarianten zusammenführen)
GROUPS = {"Berufsverbände", "übrige Branchenverbände", "Landwirtschaftsverbände", "Erneuerbare-/Cleantech-Verbände", "Kantone/Städte", "Bauverbände",
          "Parteien", "Kulturverbände", "Strassen-/Autoverbände", "Parlamentarische Gruppen", "Gewerkschaften/Personalverbände"}
CANON = [
    (r"^WWF", "WWF Schweiz"), (r"Pro ?[Nn]atura", "Pro Natura"), (r"Energie-? ?[Ss]tiftung", "Schweizerische Energie-Stiftung SES"),
    (r"NEBS", "Neue Europäische Bewegung Schweiz"), (r"ASLOCA", "ASLOCA"), (r"Procap", "Procap"), (r"VCS|Verkehrsclub|Verkehrs-Club", "VCS Verkehrs-Club der Schweiz"),
    (r"Konzernverantwortung|multinationales responsables", "Koalition Konzernverantwortung"), (r"Bauernverband|Bauernband|SBV$", "Schweizer Bauernverband"),
    (r"Swissolar", "Swissolar"), (r"Mieter", "Mieterinnen- und Mieterverband"), (r"Konsumentenschutz", "Stiftung für Konsumentenschutz"),
    (r"Konsumentenforum", "Konsumentenforum"), (r"Jugendsession|Session des jeunes", "Jugendsession"), (r"^Caritas", "Caritas Schweiz"),
    (r"Alpen-Initiative|Initiative des Alpes", "Alpen-Initiative"), (r"SAJV", "SAJV"), (r"alliance F|Alliance F", "alliance F"),
    (r"Landschaftsschutz", "Stiftung Landschaftsschutz Schweiz"), (r"BirdLife", "BirdLife Schweiz"), (r"Gehörlosenbund", "Schweizerischer Gehörlosenbund"),
    (r"Biomasse", "Biomasse Suisse"), (r"swisscleantech|Swisscleantech", "swisscleantech"), (r"EIT\.swiss", "EIT.swiss"), (r"Kaufmännischer Verband", "Kaufmännischer Verband"),
    (r"Pflegefach|SBK", "SBK Pflegefachverband"), (r"suissetec|Suissetec", "suissetec"), (r"CEMSUISSE|Cemsuisse", "cemsuisse"), (r"entrepreneurs|Baumeister|SSE / SBV", "Baumeisterverbände"),
    (r"Junge Mitte|junge Mitte", "Die Junge Mitte"), (r"Mitte Frauen", "Die Mitte Frauen"), (r"Schweiz-Israel", "PG Schweiz-Israel"), (r"Polizei|Police", "Polizeibeamten-Verbände"),
    (r"Musikrat", "Schweizer Musikrat"), (r"SONART|Sonart", "SONART"), (r"Suisseculture", "Suisseculture"), (r"Canton de Vaud|Etat de Vaud", "Kanton Waadt"),
    (r"Ticino", "Kanton Tessin"), (r"auto-schweiz|Auto Schweiz", "auto-schweiz"), (r"VFAS|Vfas", "VFAS"), (r"Kleinbauern", "Kleinbauern-Vereinigung"),
    (r"Inclusion Handicap", "Inclusion Handicap"), (r"AGILE|Agile\.", "AGILE.CH"), (r"SF MVB", "SF MVB"), (r"CIVIVA", "CIVIVA"), (r"Digitale Gesellschaft", "Digitale Gesellschaft"),
    (r"Spitex Schweiz", "Spitex Schweiz"), (r"Swiss Olympic", "Swiss Olympic"), (r"Organisation des [Ss]uisses de l'étranger", "Auslandschweizer-Organisation"),
]
def single(org, grp):
    o = re.sub(r"^(Direktor(in)?|Directeur|Directrice|Geschäftsführer(in)?|Geschäftsleiter(in)?|Präsident(in)?|Présidente?|Presidente|Leiter(in)? (Politik|Politic Affairs|Wirtschaftspolitik)|Co-Geschäftsleiterin|Co-Geschäftsführerin|Generalsekretär(in)?|Wissenschaftlicher Mitarbeiter|stv\. Geschäftsführer|GF|Co-Präsidentin|Kampagnenleiterin|Zentralsekretär(in)?)\s+(de la |du |der |des |bei )?", "", str(org)).strip(" ,")
    for rx, c in CANON:
        if re.search(rx, o):
            return c
    return o if grp in GROUPS or grp == o else grp
m["org_einzel"] = [single(o, g) if t not in ("Gast", "Persönliche/r Mitarbeiter/in", "leer") else t for o, g, t in zip(m.org, m.organisation, m.typ)]
m.to_csv(os.path.join(SP, "monthly_classified.csv"), index=False)
