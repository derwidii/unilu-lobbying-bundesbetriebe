# Code zur Masterarbeit "Öffentliches Eigentum, private Interessen?"

Eine politökonomische Analyse des Lobbyings von 26 Bundesbetrieben (Masterarbeit, Universität Luzern, 2026).

Der Code erzeugt die Zahlen und Tabellen der drei empirischen Teile in Kapitel 3. Jeder Ordner steht für einen Teil der Arbeit.

| Ordner | Inhalt | In der Arbeit |
|---|---|---|
| `1_Melderegister` | Zuwendungen an Abstimmungskampagnen: Bundesbetriebe im Vergleich mit privaten Unternehmen | Kap. 3.1, Tabellen 4–5 und 15–19, Abbildung 1 |
| `2_Zutritte` | Zugang zum Bundeshaus: Zutrittsregister und ehemalige Ratsmitglieder | Kap. 3.2, Tabellen 6 und 14, Abbildung 2 |
| `3_Vernehmlassungen` | Positionen in Vernehmlassungen: Fallbildung, Codierung mit Claude, Validierung, Auswertung | Kap. 3.3, Tabellen 7–10 und 21, Abbildung 3, Anhang A.3–A.4 und A.10 |

## 1 Melderegister

`Melderegister_Vergleich_Firmen.py` lädt das Register der Politikfinanzierung der EFK in der Aufbereitung von [swiss-political-financing](https://github.com/lgnbhl/swiss-political-financing), zählt pro Akteur nur die letzte Offenlegung, entfernt Mehrfachmeldungen derselben Spende und ordnet die Geber sieben Gruppen zu. Ausgabe: `Melderegister_Vergleich_Firmen.xlsx`. Das Skript lädt die Daten in der Fassung, die am 2. November 2026 ausgewertet wurde (Aktualisierung vom 31. Oktober 2026, Commit `c1ebb4c`), und reproduziert damit die Tabellen der Arbeit genau.

## 2 Zutritte

Die Skripte laufen in der Reihenfolge ihrer Nummern. Zwischenergebnisse liegen in `final_daten/2_Zutritte/ergebnisse/`.

| Schritt | Skript | Ergebnis |
|---|---|---|
| 1 | `01_zutrittslisten_auslesen.py` | alle Einträge der 121 PDF-Listen |
| 2 | `02_monatsstand_bilden.py` | ein Stichtag pro Rat und Monat, Funktion aufgeteilt |
| 3 | `03_organisationen_klassifizieren.py` | Typ und Branche jeder Organisationsangabe |
| 4 | `04_vergleich_organisationstypen.py` | Unternehmen mit eigenem Badge (6 Bundesbetriebe, 18 übrige) |
| 5 | `05_bundesbetriebe_suchen.py` | Treffer zu den 26 Einheiten (Suchmuster in `einheiten.py`) |
| 6 | `06_lobbywatch_abgleich.py` | Abgleich mit Lobbywatch, Hinweise auf verdeckte Zugänge |
| 7 | `07_zutrittslisten_neu_auslesen.py` | spaltengenaue Zählung: 120 Listen, 23'124 Einträge, 682 Personen |
| 8 | `08_zugang_pro_stellen.py` | Zugang pro 100'000 Vollzeitstellen (Tabelle 6) |

Von Hand erfolgten die Prüfung der Suchtreffer, die Recherche der heutigen Rollen der 234 ehemaligen Ratsmitglieder und die Zahl der Vollzeitstellen; sie gehen als Daten in Schritt 8 ein.

## 3 Vernehmlassungen

- `Klassifikation_Pro_Contra.ipynb`: die ganze Pipeline. Bildet aus dem Demokratis-Datensatz die Fälle 2016–2025, codiert sie mit Claude Sonnet 5.5 über die Message Batches API nach dem Codebuch (Anhang A.3/A.4), führt Handcodes und Modellcodes zusammen und validiert sie an den drei blind codierten Stichproben (Cohen's κ).
- `auswertung_kennzahlen.py`: Kennzahlen für Kapitel 3.3 aus `ergebnisse.csv` (Abweichung nach Gruppe, Paarvergleiche, Robustheit).
- `befragung_geschaefte.py`: Abweichung bei den Geschäften, die Post, SBB und Swisscom in der Befragung als ihre wichtigsten nennen (Zuordnung über die Titel der Vorlagen), regionaler Personenverkehr und UVEK-Befund, Teilnahme von Swissmedic, SGH und RUAG an ihren Geschäften (Kapitel 3.3.5 und 3.3.6).
- `handcodierung_hochrechnung.py`: Anteil handcodierter Stellungnahmen, Hauptmass mit und ohne Handcodierung und Hochrechnung der Modellcodes mit den drei Stichproben (Kapitel 3.4.6, Anhang A.14).
- `textgrundlage_zuordnung.py`: Textgrundlage, Zerlegung der Sammeldokumente und Zuordnung der Briefe (Anhang A.10, Tabelle 21). Zählt Seiten ohne Textebene, Einzelbriefe und zugeordnete Briefe und vergleicht die Abweichung von Stellungnahmen mit und ohne zugeordneten Brief. Übernimmt Namenslisten und Zerlegungsregeln direkt aus dem Notebook. Braucht `docs_de.parquet` und `faelle.pkl`, die volle Brieftexte enthalten und deshalb nicht im Repository liegen; das Notebook erstellt beide aus dem Demokratis-Export (Abschnitte 4 und 5). Liegt `docs_de.parquet` nicht in `final_daten/3_Vernehmlassungen/llm_pipeline/`, wird der Pfad als Argument übergeben.

Für die Codierung braucht es einen Anthropic-API-Key (Umgebungsvariable `ANTHROPIC_API_KEY`, sonst fragt das Notebook danach). Die bereits codierten Fälle liegen im Cache (`llm_pipeline/llm_cache/`, im Repository unter `daten/3_Vernehmlassungen/`); ohne Key laufen alle übrigen Schritte. Das Notebook liest aus `final_daten/3_Vernehmlassungen/`: Wer es nachrechnen will, legt dort den Demokratis-Export und den Ordner `llm_pipeline/` aus `daten/3_Vernehmlassungen/` ab.

## Daten

Im Repository liegen nur Daten ohne Personenbezug, im Ordner `daten/`:

| Datei | Inhalt |
|---|---|
| `daten/1_Melderegister/Melderegister_Vergleich_Firmen.xlsx` | bereinigte Zuwendungen mit Gebergruppe und alle Auswertungen zu Kapitel 3.1 und Anhang A.6 |
| `daten/3_Vernehmlassungen/llm_pipeline/ergebnisse.csv` | alle 2'870 codierten Fälle, Handcodes eingerechnet; Grundlage von Kapitel 3.3 |
| `daten/3_Vernehmlassungen/llm_pipeline/llm_cache/` | Antwort des Sprachmodells je Fall (dritter Lauf) |
| `daten/3_Vernehmlassungen/llm_pipeline/validierung_stichprobe*.xlsx`, `stichprobe*_schichten_….csv` | die drei blind von Hand codierten Stichproben und ihre Schichtung |
| `daten/3_Vernehmlassungen/llm_pipeline/handcodes_*.xlsx`, `abweichungsfaelle_handpruefung.xlsx` | weitere Handcodes |
| `daten/3_Vernehmlassungen/verfahrenstypen.csv` | Vernehmlassung oder Anhörung je Verfahren |

Personendaten sind entfernt. Im Melderegister erscheinen Spenden von Privatpersonen nur als "(Privatperson)", und bei den Wahlen ist der Kampagnenakteur entfernt, weil er oft eine kandidierende Person ist. In den Freitexten der Vernehmlassungsdaten (Begründung, Belegzitat, Kernforderungen, Notizen) sind Namen von Personen durch "[Name entfernt]" ersetzt. Namen von Ratsmitgliedern als Teil offizieller Geschäftstitel, etwa "Motion X" oder "Minderheit X", bleiben wie in den Titeln der Vorlagen stehen.

Nicht im Repository sind:

- die Rohdaten des Melderegisters; das Skript lädt sie selbst von swiss-political-financing (Commit `c1ebb4c`),
- die Vernehmlassungen des Bundes (`consultation-documents.parquet`, 2.2 GB), öffentlich bei [Demokratis](https://demokratis.ch),
- alle Daten zu Kapitel 3.2, weil sie Personendaten enthalten: die Listen der Zutrittsberechtigten und der zutrittsberechtigten ehemaligen Ratsmitglieder (Parlamentsdienste, angefordert nach Öffentlichkeitsgesetz), die recherchierten Rollen der ehemaligen Ratsmitglieder, `Zugang_pro_Stellen.xlsx`, der Lobbywatch-Abgleich und die Korrekturen von Schreibweisen und Einzelfällen mit Personennamen (`personen_korrekturen.json`),
- die Antworten der Befragung und der übrige E-Mail-Verkehr.

Die Skripte lesen ihre Daten aus einem Ordner `final_daten` neben dem Repository. Fehlt dieser Ordner, nehmen `Melderegister_Vergleich_Firmen.py`, `auswertung_kennzahlen.py`, `befragung_geschaefte.py` und `handcodierung_hochrechnung.py` den Ordner `daten/` im Repository; damit lassen sich die Zahlen zu Kapitel 3.1 und 3.3 ohne weitere Daten nachrechnen. Ergebnisse schreiben die Skripte in `ergebnisse/`, heruntergeladene Rohdaten in `rohdaten/`; beide Ordner sind von Git ausgenommen. Das Notebook und die Skripte zu Kapitel 3.2 brauchen den vollständigen Ordner:

```
final_code/          dieser Ordner (Code)
final_daten/
  1_Melderegister/   rohdaten/ (wird beim ersten Lauf von GitHub geladen), ergebnisse/
  2_Zutritte/        zutrittslisten/, Zugang_pro_Stellen.xlsx, personen_korrekturen.json, lobbywatch/, ergebnisse/
  3_Vernehmlassungen/  consultation-documents.parquet, verfahrenstypen.csv, llm_pipeline/
```

| Daten (lokal) | Quelle |
|---|---|
| Listen der Zutrittsberechtigten 12/2021–09/2026 (PDF) | Parlamentsdienste, angefordert nach Öffentlichkeitsgesetz |
| `Zugang_pro_Stellen.xlsx` | Vollzeitstellen der Bundesbetriebe und Rollen der ehemaligen Ratsmitglieder (eigene Erhebung) |
| `personen_korrekturen.json` | Schreibweisen, verklebte Namen und Einzelfälle mit Personennamen für die Schritte 2, 3 und 7 (eigene Erhebung) |
| `lobbywatch/*.json` | wird von Schritt 6 über die Schnittstelle von [Lobbywatch](https://lobbywatch.ch) geladen |
| `consultation-documents.parquet` | Vernehmlassungen des Bundes, [Demokratis](https://demokratis.ch) |
| `llm_pipeline/` | Handcodes, Validierungsstichproben, Codier-Cache und Ergebnisse |

Der Lobbywatch-Abgleich in der Arbeit beruht auf dem Abruf vom 16. November 2026 (666 von 719 Namensvarianten zugeordnet, 93 Prozent). Ein späterer Abruf kann leicht abweichen, weil die Datenbank laufend ergänzt wird.

## Ausführen

Python 3.11. Die Pakete stehen in `requirements.txt`:

```bash
pip install -r requirements.txt
```

Die Skripte werden aus ihrem eigenen Ordner gestartet, zum Beispiel:

```bash
cd 2_Zutritte && python 01_zutrittslisten_auslesen.py
```

## Hinweis zur Entstehung

Der Code wurde mit Claude Code (Anthropic) programmiert, wie in der Erklärung zur Verwendung von KI in der Arbeit angegeben.
