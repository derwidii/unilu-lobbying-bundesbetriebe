"""Schritt 1: Liest alle Listen der Zutrittsberechtigten zeilenweise aus (Grundlage der Schritte 2–6)."""
import pdfplumber, glob, re, os, sys, json, datetime
import pandas as pd

DATEN = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "final_daten", "2_Zutritte"))
PDF_ORDNER = os.path.join(DATEN, "zutrittslisten")
OUT = os.path.join(DATEN, "ergebnisse")
os.makedirs(OUT, exist_ok=True)

SAL = {"Herr", "Frau", "Monsieur", "Madame", "Signor", "Signora", "Signore", "Mme", "M."}
LABEL_RE = r"^(Interessenvertreter|Persönliche|Gast|Collaborat|Invit|Représentant|Rappresentant|Ospite|Sprachassist)"
FRAC_RE = re.compile(r"^[A-Za-zÀ-ÿ\-]+ ?/ ?[A-Z]{2}$")


def parse_date(fn):
    m = re.search(r"(\d{2})\.(\d{2})\.(\d{2,4})", fn)
    d, mo, y = m.groups()
    y = int(y)
    if y < 100:
        y += 2000
    return datetime.date(y, int(mo), int(d))


def lines_of(page, tol=3):
    ws = page.extract_words(keep_blank_chars=False, use_text_flow=False, x_tolerance=1.5)
    ws.sort(key=lambda w: (round(w["top"]), w["x0"]))
    lines = []
    for w in ws:
        if lines and abs(w["top"] - lines[-1]["top"]) <= tol:
            lines[-1]["words"].append(w)
        else:
            lines.append({"top": w["top"], "words": [w]})
    for l in lines:
        l["words"].sort(key=lambda w: w["x0"])
    return lines


def parse_file(path):
    fn = os.path.basename(path)
    chamber = "NR" if "-nr" in fn else "SR"
    date = parse_date(fn)
    pdf = pdfplumber.open(path)
    width = pdf.pages[0].width
    old = width > 700
    if old:
        b2, b3 = 262, 440
    else:
        hdr = {w["text"]: w["x0"] for w in pdf.pages[1].extract_words()}
        b2 = hdr["Zutrittsberechtigte"] - 6
        b3 = hdr["Funktion"] - 6
    recs = []
    cur_mp = None
    mp_last_top = None
    cur = None
    for pi, page in enumerate(pdf.pages):
        if pi == 0:
            continue
        ws = page.extract_words(x_tolerance=1.5)
        hy = [w["top"] for w in ws if w["text"] in ("Cantone",) and w["top"] < 200]
        cut = max(hy) + 3 if hy else 0
        prev_content_top = None
        for l in lines_of(page):
            if l["top"] <= cut:
                continue
            c1 = " ".join(w["text"] for w in l["words"] if w["x0"] < b2)
            c2 = " ".join(w["text"] for w in l["words"] if b2 <= w["x0"] < b3)
            c3 = " ".join(w["text"] for w in l["words"] if w["x0"] >= b3)
            txt = " ".join([c1, c2, c3]).strip()
            if re.match(r"^\d+ ?/ ?\d+$", txt) and not c2:
                continue
            # MP column
            if c1:
                if old:
                    done = bool(cur_mp) and re.search(r"[^\s,]+/[A-Za-z]{2}$", cur_mp) is not None
                    cur_mp = c1 if (done or not cur_mp) else cur_mp + " " + c1
                else:
                    done = bool(cur_mp) and re.search(r" / [A-Z]{2}$", cur_mp) is not None
                    if FRAC_RE.match(c1) and cur_mp and not done:
                        cur_mp = cur_mp + ", " + c1
                    elif done or not cur_mp:
                        cur_mp = c1
                    else:
                        cur_mp = cur_mp + " " + c1
                mp_last_top = l["top"]
            if c2 or c3:
                gap = None if prev_content_top is None else l["top"] - prev_content_top
                new_person = bool(c2) and (gap is None or gap > 14 or (not old and re.match(LABEL_RE, c3 or "") is not None and gap > 8 and cur is not None and cur["function"]))
                if old and c2 and c2.split()[0] in SAL:
                    new_person = True
                if new_person or cur is None:
                    cur = {"chamber": chamber, "date": date.isoformat(), "file": fn, "mp": cur_mp, "name": c2, "function": c3}
                    recs.append(cur)
                else:
                    if c2:
                        cur["name"] = (cur["name"] + " " + c2).strip()
                    if c3:
                        cur["function"] = (cur["function"] + " " + c3).strip()
                prev_content_top = l["top"]
    # MP wraps may be completed after first record was created -> fix by re-reading mp at end of block
    for r in recs:
        r["mp"] = (r["mp"] or "").strip()
        r["name_clean"] = " ".join(w for w in r["name"].split() if w not in SAL)
    return recs


if __name__ == "__main__":
    files = sorted(glob.glob(os.path.join(PDF_ORDNER, "**", "*.pdf"), recursive=True))
    allr = []
    for f in files:
        r = parse_file(f)
        print(os.path.basename(f), len(r), file=sys.stderr)
        allr.extend(r)
    df = pd.DataFrame(allr)
    df.to_csv(os.path.join(OUT, "zutritt_all.csv"), index=False)
    print(df.shape)
