"""Suchmuster für die 26 Untersuchungseinheiten (ENT) und für indirekte Kanäle über Verbände (IND)."""

ENT = {
    "SBB": [r"\bSBB\b", r"\bCFF\b", r"\bFFS\b", r"Bundesbahn", r"Chemins de fer f[ée]d[ée]raux", r"Ferrovie federali"],
    "RUAG": [r"\bRUAG\b", r"Beyond Gravity", r"R[üu]stungsunternehmen"],
    "Skyguide": [r"skyguide", r"Flugsicherung", r"navigation a[ée]rienne"],
    "Suva": [r"\bSuva\b", r"Unfallversicherungsanstalt", r"CNA\b", r"INSAI"],
    "SRG SSR": [r"\bSRG\b", r"\bSSR\b", r"\bSRF\b", r"\bRTS\b", r"\bRSI\b", r"\bRTR\b", r"swissinfo", r"Schweizer Radio", r"Radio und Fernsehen", r"Radiotelevisi", r"tvsvizzera", r"\bCORSI\b", r"\bRTSR\b", r"Teletext", r"Fernsehgesellschaft", r"radiodiffusion"],
    "Swisscom": [r"Swisscom", r"Teleclub", r"blue Entertainment", r"cablex", r"\bFastweb\b"],
    "Post": [r"\bPost\b", r"\bPost CH", r"La Poste", r"La Posta", r"PostFinance", r"Postfinance", r"PostAuto", r"Postauto", r"CarPostal", r"AutoPostale", r"PostLogistics", r"Postnetz", r"Schweizerische Post", r"Post AG"],
    "Swissmedic": [r"Swissmedic", r"Heilmittelinstitut"],
    "SNM": [r"Nationalmuseum", r"Landesmuseum", r"Mus[ée]e national", r"Museo nazionale", r"Prangins", r"Forum Schweizer Geschichte", r"\bSNM\b"],
    "IGE": [r"Geistiges Eigentum", r"Geistige[sn]? Eigentum", r"propri[ée]t[ée] intellectuelle", r"propriet[àa] intellettuale", r"\bIGE\b", r"\bIPI\b"],
    "SIR": [r"Rechtsvergleichung", r"droit compar[ée]", r"\bISDC\b", r"\bSIR\b"],
    "RAB": [r"Revisionsaufsicht", r"surveillance de la r[ée]vision", r"\bRAB\b", r"\bASR\b"],
    "METAS": [r"\bMETAS\b", r"Metrologie", r"m[ée]trologie"],
    "FINMA": [r"FINMA", r"Finanzmarktaufsicht", r"surveillance des march[ée]s financiers"],
    "ETH-Bereich": [r"\bETH\b", r"\bETHZ\b", r"ETH Z[üu]rich", r"\bEPFL\b", r"\bEPF\b", r"ETH-Rat", r"ETH-Bereich", r"Conseil des EPF", r"Domaine des EPF", r"Paul Scherrer", r"\bPSI\b", r"\bWSL\b", r"\bEmpa\b", r"\bEawag\b", r"Polytechni", r"Technische Hochschule", r"Forschungsanstalt f[üu]r Wald", r"Materialpr[üu]fungs", r"Wasserversorgung, Abwasser"],
    "PUBLICA": [r"PUBLICA", r"Pensionskasse des Bundes", r"Caisse f[ée]d[ée]rale de pensions"],
    "EHB": [r"\bEHB\b", r"Hochschulinstitut f[üu]r Berufsbildung", r"Hochschule f[üu]r Berufsbildung", r"\bIFFP\b", r"\bHEFP\b", r"\bIUFFP\b", r"SFUVET", r"Eidg\.? ?Hochschul"],
    "SERV": [r"\bSERV\b", r"Exportrisiko", r"\bASRE\b", r"risques? à l.exportation"],
    "ENSI": [r"\bENSI\b", r"Nuklearsicherheit", r"\bIFSN\b", r"s[ée]curit[ée] nucl[ée]aire"],
    "Pro Helvetia": [r"Pro Helvetia"],
    "Innosuisse": [r"Innosuisse", r"\bKTI\b", r"Innovationsagentur", r"Innovationsf[öo]rderung"],
    "compenswiss": [r"compenswiss", r"Ausgleichsfonds", r"AHV-Fonds", r"Fonds de compensation", r"\bAHV/IV/EO"],
    "Schweiz Tourismus": [r"Schweiz Tourismus", r"Suisse Tourisme", r"Svizzera Turismo", r"Switzerland Tourism", r"MySwitzerland"],
    "SGH": [r"Hotelkredit", r"cr[ée]dit h[ôo]telier", r"\bSGH\b"],
    "Identitas": [r"Identitas", r"Tierverkehrsdatenbank", r"\bTVD\b"],
    "SNB (nicht in SPK-N-Aufzählung)": [r"Nationalbank", r"\bSNB\b", r"Banque nationale", r"\bBNS\b", r"Banca nazionale"],
}

# Indirect: staff unions and associations in which these entities are core members
IND = {
    "Personalverbände (SBB/Post/Swisscom/SRG/Bund)": [r"\bSEV\b", r"syndicom", r"transfair", r"\bSSM\b", r"Syndikat Medienschaffender", r"\bPVB\b", r"Personalverband des Bundes", r"garaNto", r"\bVPOD\b", r"\bVSLF\b", r"Lokomotivf[üu]hrer", r"\bKVöV\b", r"Kader.*[öo]ffentlichen Verkehr", r"aerocontrol", r"skycontrol"],
    "Branchenverbände mit Bundesbetrieben als Kernmitglied": [r"\bV[öo]V\b", r"Verband [öo]ffentlicher Verkehr", r"\bUTP\b", r"\bLITRA\b", r"\basut\b", r"Swiss Telecommunication", r"Swissmem", r"\bASIP\b", r"Pensionskassenverband", r"swissuniversities", r"\bswico\b", r"Verband Schweizer Medien", r"Schweizer Tourismus-Verband", r"\bSTV\b", r"Infrastruktur Strasse", r"Swiss Space", r"\bSKO\b", r"Schweizerischer Versicherungsverband", r"\bSVV\b", r"\bPublic Affairs\b"],
    "Begriffe Bundesbetrieb/bundesnah": [r"bundesnah", r"Bundesbetrieb", r"Bundesunternehm", r"service public", r"Service public", r"Grundversorgung"],
}
