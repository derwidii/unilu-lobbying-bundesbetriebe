"""Schritt 7: Liest alle Zutrittslisten spaltengenau neu aus und zählt Einträge und Personen (Anhang A.5)."""
import pdfplumber, glob, os, re, sys, json, hashlib
import pandas as pd

DATEN = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "final_daten", "2_Zutritte"))
SP = os.path.join(DATEN, "ergebnisse")
PDF_ORDNER = os.path.join(DATEN, "zutrittslisten")
os.makedirs(SP, exist_ok=True)
N = json.load(open(os.path.join(DATEN, "personen_korrekturen.json"), encoding="utf-8"))  # lokale Datei mit Personennamen, nicht im Repository
SAL = {"Herr", "Frau", "Monsieur", "Madame", "Signor", "Signora", "Signore"}
MODE_LAYOUT_ON_TAGGED = os.environ.get("LAYOUT_TEST") == "1"
LABEL = re.compile(r"^(Interessenvertreter|Persönliche|Gast|Collaborat|Invit|Représentant|Rappresentant|Ospite|Sprachassist)")


def stand_of(p1):
    m = re.search(r"(?:Stand\s*/\s*état\s*/\s*stato:|Stand:)\s*(\d{2}\.\d{2}\.\d{4})", p1)
    return m.group(1)


def join(ws):
    ws = sorted(ws, key=lambda w: (round(w["top"]), w["x0"]))
    return " ".join(w["text"] for w in ws)


def old_list(pdf):
    ent, slots, mp = [], 0, None
    for pg in pdf.pages[1:]:
        ws = pg.extract_words(x_tolerance=1.5)
        rows = sorted([l for l in pg.lines if abs(l["x0"] - 270) < 3 and abs(l["x1"] - 270) < 3
                       and l["bottom"] - l["top"] > 5 and l["top"] >= 140], key=lambda l: l["top"])
        for l in rows:
            slots += 1
            t, b = l["top"] - 1, l["bottom"] + 1
            # Ratsmitglied: steht neben der ersten Zeile, wenige Punkte höher
            c1 = [w for w in ws if w["x0"] < 262 and t - 4 <= w["top"] < b - 2]
            if c1:
                mp = join(c1)
            name = [w for w in ws if 262 <= w["x0"] < 441 and w["top"] >= t and w["bottom"] <= b]
            func = [w for w in ws if w["x0"] >= 441 and w["top"] >= t and w["bottom"] <= b]
            if name:
                nm = [w for w in sorted(name, key=lambda w: (round(w["top"]), w["x0"]))]
                ent.append({"mp": mp, "name_raw": join(nm), "function": join(func) if func else "",
                            "salutation": nm[0]["text"] in SAL})
    return ent, slots


def new_list(pdf):
    ent, mp, tagged = [], None, False
    for pg in pdf.pages[1:]:
        ws = pg.extract_words(x_tolerance=1.5, extra_attrs=["mcid"])
        if any(w["mcid"] is not None for w in ws):
            tagged = True
        hx = {w["text"]: w for w in ws if w["text"] in ("Zutrittsberechtigte", "Funktion", "Cantone") and w["top"] < 140}
        wide = pg.width > 600
        b2 = hx["Zutrittsberechtigte"]["x0"] - 6 if "Zutrittsberechtigte" in hx else (198 if wide else 184)
        b3 = hx["Funktion"]["x0"] - 6 if "Funktion" in hx else (305 if wide else 297)
        cut = hx["Cantone"]["top"] + 3 if "Cantone" in hx else 0
        body = [w for w in ws if w["top"] > cut and not re.match(r"^\d+/\d+$", w["text"])]
        # Seitenzahl unten (z. B. "2/15") ausblenden
        body = [w for w in body if not (w["top"] > pg.height - 60 and w["x0"] > pg.width * 0.4 and re.match(r"^\d+/\d+$", w["text"]))]
        # Zeilengrenzen je Ratsmitglied: horizontale Rahmen in der Ratsmitglied-Spalte
        borders = sorted({round(r["top"], 1) for r in pg.rects if r["height"] < 1 and r["x0"] < b2 - 50 and r["top"] > cut - 5})
        edges = [cut] + [y for y in borders if y > cut + 2] + [pg.height]
        for y0, y1 in zip(edges, edges[1:]):
            row = [w for w in body if y0 - 1 <= w["top"] < y1 - 1]
            if not row:
                continue
            c1 = [w for w in row if w["x0"] < b2]
            if c1:
                mp = join(c1)  # Name + Fraktion/Kanton
            c2 = [w for w in row if b2 <= w["x0"] < b3]
            c3 = [w for w in row if w["x0"] >= b3]
            if tagged:
                groups = {}
                for w in c2:
                    groups.setdefault(w["mcid"], []).append(w)
                persons = sorted(groups.values(), key=lambda g: min(w["top"] for w in g))
                fgroups = {}
                for w in c3:
                    fgroups.setdefault(w["mcid"], []).append(w)
                funcs = sorted(fgroups.values(), key=lambda g: min(w["top"] for w in g))
            else:
                persons = layout_persons(c2, c3)
                funcs = blocks(c3)
            if MODE_LAYOUT_ON_TAGGED and tagged:
                persons = layout_persons(c2, c3)
            starts = [min(w["top"] for w in g) for g in persons]
            for i, g in enumerate(persons):
                lo = starts[i] - 3
                hi = starts[i + 1] - 3 if i + 1 < len(persons) else 1e9
                f = [w for fg in funcs if lo <= min(x["top"] for x in fg) < hi for w in fg]
                ent.append({"mp": mp, "name_raw": join(g), "function": join(f) if f else "", "lines": len({round(w['top']) for w in g})})
    return ent, tagged


def layout_persons(c2, c3, gap=14):
    """Personen ohne Absatzmarkierung: neue Person bei Abstand > gap oder wenn die Funktionsspalte
    auf derselben Höhe mit einer Kategorie beginnt."""
    lines = {}
    for w in c2:
        lines.setdefault(round(w["top"], 1), []).append(w)
    flines = {}
    for w in c3:
        flines.setdefault(round(w["top"], 1), []).append(w)
    def label_at(t):
        for ft, fw in flines.items():
            if abs(ft - t) <= 1.5:
                txt = " ".join(x["text"] for x in sorted(fw, key=lambda x: x["x0"]))
                if LABEL.match(txt):
                    return True
        return False
    out, last = [], None
    for t in sorted(lines):
        if last is None or t - last > gap or label_at(t):
            out.append([])
        out[-1].extend(lines[t]); last = t
    return out


def blocks(ws, gap=14):
    lines = {}
    for w in ws:
        lines.setdefault(round(w["top"], 1), []).append(w)
    out, last = [], None
    for t in sorted(lines):
        if last is None or t - last > gap:
            out.append([])
        out[-1].extend(lines[t]); last = t
    return out


rows, files = [], []
for f in sorted(glob.glob(os.path.join(PDF_ORDNER, "**", "*.pdf"), recursive=True)):
    fn = os.path.basename(f)
    pdf = pdfplumber.open(f)
    p1 = pdf.pages[0].extract_text() or ""
    kammer = "NR" if "Nationalrat" in p1 else "SR"
    old = pdf.pages[0].width > 700
    if old:
        ent, slots = old_list(pdf); tagged = None
    else:
        ent, tagged = new_list(pdf); slots = None
    st = stand_of(p1)
    sha = hashlib.sha256(open(f, "rb").read()).hexdigest()
    files.append({"Datei": fn, "Kammer": kammer, "Stand": st, "Format": "alt" if old else ("neu, getaggt" if tagged else "neu, ungetaggt"),
                  "Seiten": len(pdf.pages), "Erstellt": pdf.metadata.get("CreationDate", ""), "SHA256": sha,
                  "Einträge": len(ent), "Plätze (alt)": slots})
    for e in ent:
        e.update({"Datei": fn, "Kammer": kammer, "Stand": st})
        rows.append(e)
    print(fn, kammer, st, files[-1]["Format"], len(ent), slots, file=sys.stderr)

suf = "_layouttest" if MODE_LAYOUT_ON_TAGGED else ""
pd.DataFrame(files).to_csv(os.path.join(SP, f"v2_files{suf}.csv"), index=False)
pd.DataFrame(rows).to_csv(os.path.join(SP, f"v2_entries{suf}.csv"), index=False)
print(len(files), len(rows))


# --- Bereinigung: doppelte Datei, eine Verklebung, Anreden und Schreibweisen ---------------------------
E = pd.DataFrame(rows); F = pd.DataFrame(files)
dup = F[F.duplicated("SHA256", keep="first")].Datei.tolist()       # NR-Liste vom 08.04.2026 liegt zweimal vor
E = E[~E.Datei.isin(dup)]
V = N["verklebter_name_liste"]
m = (E.Datei == V["datei"]) & (E.name_raw == V["name"])
i = E[m].index[0]; row = E.loc[i].to_dict(); a = dict(row); a["name_raw"] = V["teile"][0]; b = dict(row); b["name_raw"] = V["teile"][1]
E = pd.concat([E.loc[:i - 1], pd.DataFrame([a, b]), E.loc[i + 1:]], ignore_index=True)


def clean(n):
    t = [x for x in str(n).split() if x not in SAL]
    s = " ".join(t); s = re.sub(r"^(\w) (\w)", r"\1\2", s); s = re.sub(r"(\w)- (\w)", r"\1-\2", s); return s.strip()


E["name"] = E.name_raw.map(clean)
# zwölf abweichende Schreibweisen von elf Personen
MERGE = N["schreibweisen_personen"]
for k in MERGE:
    assert k in set(E.name), k
E["person"] = E.name.replace(MERGE)
E["function"] = E.function.fillna("")
E.to_csv(os.path.join(SP, "final_entries.csv"), index=False)
nr, sr = set(E[E.Kammer == "NR"].person), set(E[E.Kammer == "SR"].person)
print("Listen", len(F) - len(dup), "| Einträge", len(E), E.groupby("Kammer").size().to_dict(),
      "| Personen", E.person.nunique(), f"(NR {len(nr)}, SR {len(sr)}, beide {len(nr & sr)})",
      "| Doppelnennungen in derselben Liste", E.duplicated(["Datei", "person"]).sum())
