#!/usr/bin/env python3
"""Baut sql_tsql_pruefer.html aus der Aufgabenquelle.

Die Sollergebnisse werden aus den CSV-Dateien des Generators berechnet
(SQLite im Arbeitsspeicher) und nur als Hashes in die HTML-Datei geschrieben.
Die Musterloesungen werden base64-kodiert eingebettet. Das ist kein Schutz
gegen Neugierige, nur dagegen, dass man sie beim Ueberfliegen des Quelltexts sieht.

Aufruf:  python build_pruefer.py --profil klein
"""
import argparse, base64, glob, hashlib, json, os, re, sqlite3, sys
from decimal import Decimal, ROUND_HALF_UP

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aufgaben_quelle import alle, STUFEN

VERSION = "0.4"
DEC = 2


def norm_cell(raw, dec=DEC):
    """Muss exakt zur Funktion normCell im HTML passen."""
    if raw is None:
        return "NULL"
    if isinstance(raw, float):
        if raw != raw:
            return "NULL"
        raw = repr(raw)
    s = str(raw).strip()
    if s == "" or s.upper() == "NULL":
        return "NULL"
    if s.lower() == "true":
        return "1"
    if s.lower() == "false":
        return "0"
    if re.fullmatch(r"-?\d+,\d+", s):
        s = s.replace(",", ".")
    if re.fullmatch(r"-?\d+(\.\d+)?", s):
        d = Decimal(s).quantize(Decimal(1).scaleb(-dec), rounding=ROUND_HALF_UP)
        out = format(d, "f")
        if "." in out:
            out = out.rstrip("0").rstrip(".")
        if out in ("-0", ""):
            out = "0"
        return out
    m = re.fullmatch(r"(\d{4}-\d{2}-\d{2}) (\d{2}:\d{2}:\d{2})(\.\d+)?", s)
    if m:
        return m.group(1) + " " + m.group(2)
    return s


# Umlaute: Die Quelltexte sind in ASCII geschrieben. Hier werden die Fliesstexte
# (nicht Code, nicht Bezeichner) in richtiges Deutsch umgesetzt.
UML = {
 "auftraege": "aufträge", "auftraegen": "aufträgen", "loesung": "lösung", "loesungen": "lösungen",
 "musterloesung": "musterlösung", "musterloesungen": "musterlösungen", "geloest": "gelöst",
 "fuehre": "führe", "fuehrt": "führt", "fuege": "füge", "waehle": "wähle", "waehlen": "wählen",
 "ueber": "über", "ueberhaupt": "überhaupt", "ueberlege": "überlege", "tatsaechliche": "tatsächliche",
 "tatsaechlichen": "tatsächlichen", "hoechsten": "höchsten", "zaehle": "zähle", "zaehlst": "zählst",
 "gehoert": "gehört", "laeuft": "läuft", "behaelt": "behält", "fuer": "für", "muessen": "müssen",
 "duerfen": "dürfen", "anfuehrungszeichen": "anführungszeichen", "ausdruecken": "ausdrücken",
 "schliesst": "schließt", "ausserdem": "außerdem", "heisst": "heißt", "heissen": "heißen",
 "bruttobetraege": "bruttobeträge", "betraege": "beträge", "vollstaendig": "vollständig",
 "pruefe": "prüfe", "pruefen": "prüfen", "pruefer": "prüfer", "geprueft": "geprüft", "mitgeprueft": "mitgeprüft",
 "zuruecksetzen": "zurücksetzen", "einfuegen": "einfügen", "eintraege": "einträge", "verspaetete": "verspätete",
 "verspaetet": "verspätet", "zusaetzlich": "zusätzlich", "groesser": "größer", "weiss": "weiß",
 "ausschliesslich": "ausschließlich", "loeschen": "löschen", "fuehrt": "führt", "ueberlege": "überlege",
 "ergebnisraster": "ergebnisraster", "traeger": "träger", "koennen": "können", "moechtest": "möchtest",
 "naechste": "nächste", "waehrend": "während", "gruppiere": "gruppiere", "erfuellt": "erfüllt",
 "zaehlt": "zählt", "gezaehlt": "gezählt", "verfuegung": "verfügung", "auszudruecken": "auszudrücken", "eingefuegt": "eingefügt", "haengt": "hängt", "ueberein": "überein", "verhaelt": "verhält", "zaehlen": "zählen", "ersetzt": "ersetzt", "tabellen": "tabellen",
}
_WORD = re.compile(r"(?<![\w.`])([A-Za-z]+)(?![\w`]|\.\w)")

def umlaute(text, schuetze_code=True):
    """Setzt Umlaute in Fliesstext ein; Text in Backticks bleibt unveraendert."""
    parts = text.split("`") if schuetze_code else [text]
    for i in range(0, len(parts), 2):
        def rep(m):
            w = m.group(1)
            r = UML.get(w.lower())
            if r is None:
                return w
            return r[0].upper() + r[1:] if w[0].isupper() else r
        parts[i] = _WORD.sub(rep, parts[i])
    return "`".join(parts)


def h16(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:16]


def _ddl_typen(root):
    """Liest Spaltentypen aus den DDL-Dateien (db/02-08), damit CSVs typrichtig geladen werden."""
    typen = {}
    for f in sorted(glob.glob(os.path.join(root, "db", "0[2-8]_*.sql"))):
        txt = open(f, encoding="utf-8").read()
        for m in re.finditer(r"create table (\w+)\.(\w+)\s*\((.*?)\n\);", txt, re.S | re.I):
            cols = {}
            for line in m.group(3).split("\n"):
                line = re.sub(r"--.*", "", line).strip()
                mm = re.match(r"(\w+)\s+(int|bigint|smallint|tinyint|bit|decimal|varchar|nvarchar|char|date|datetime2)\b", line, re.I)
                if mm and not line.lower().startswith("constraint"):
                    cols[mm.group(1)] = mm.group(2).lower()
            typen[f"{m.group(1)}_{m.group(2)}"] = cols
    return typen


def lade(profil_dir, root):
    typen = _ddl_typen(root)
    con = sqlite3.connect(":memory:")
    # SQL Server arbeitet mit Unicode-Gross-/Kleinschreibung, SQLite nur mit ASCII
    con.create_function("lower", 1, lambda x: None if x is None else x.lower(), deterministic=True)
    con.create_function("upper", 1, lambda x: None if x is None else x.upper(), deterministic=True)
    for f in sorted(glob.glob(os.path.join(profil_dir, "*.csv"))):
        n = os.path.basename(f)[:-4]
        d = pd.read_csv(f, dtype=str, keep_default_na=False, na_values=[""], encoding="utf-8")
        for c in d.columns:
            t = typen.get(n, {}).get(c)
            if t in ("int", "bigint", "smallint", "tinyint", "bit"):
                d[c] = pd.to_numeric(d[c]).astype("Int64")
            elif t == "decimal":
                d[c] = pd.to_numeric(d[c])
        d.to_sql(n, con, index=False)
    return con


def baue_task(con, a):
    kopf = dict(
        id=a["id"], stufe=a["stufe"], thema=umlaute(a.get("thema", "")), titel=umlaute(a["titel"]),
        text=umlaute(a["text"]), tabellen=a["tabellen"], spalten=a["spalten"], ordered=a.get("ordered", False),
        dec=DEC, kind=a.get("kind", "tabelle"),
        hints=[h if "select" in h.lower() else umlaute(h) for h in a["hints"]],
        sol=base64.b64encode(json.dumps([{"label": umlaute(l), "code": c} for l, c in a["loesungen"]], ensure_ascii=False).encode("utf-8")).decode("ascii"),
    )
    if kopf["kind"] == "zahl":
        kopf.update(zahl_min=a["zahl_min"], zahl_max=a["zahl_max"], rowhashes=[], colhashes={})
        return kopf, []
    ref = a["ref"]
    df = ref(con) if callable(ref) else pd.read_sql(ref, con)
    if [c.lower() for c in df.columns] != [c.lower() for c in a["spalten"]]:
        raise SystemExit(f"{a['id']}: Spalten {list(df.columns)} passen nicht zu {a['spalten']}")
    rows = [[norm_cell(None if pd.isna(v) else v) for v in r] for r in df.itertuples(index=False, name=None)]
    key = lambda r: "\x1f".join(r)
    kopf["rowhashes"] = [h16(a["id"] + "|" + key(r)) for r in rows]
    colhashes = {}
    for j, c in enumerate(a["spalten"]):
        vals = "\x1f".join(sorted(r[j] for r in rows))
        colhashes[c] = h16(a["id"] + "|c|" + c + "|" + vals)
    kopf["colhashes"] = colhashes
    return kopf, rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--profil", default="klein")
    ap.add_argument("--dump", help="Ordner, in den Sollergebnisse als JSON fuer Tests geschrieben werden")
    args = ap.parse_args()
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    con = lade(os.path.join(root, "data", args.profil), root)
    tasks, dump = [], {}
    for a in alle():
        if len(a["hints"]) != 3 or not a["loesungen"]:
            raise SystemExit(a["id"] + ": 3 Hinweise und mind. eine Loesung noetig")
        t, rows = baue_task(con, a)
        tasks.append(t)
        dump[a["id"]] = {"spalten": a["spalten"], "rows": rows, "ordered": a["ordered"]}
        print(f"{a['id']}  {len(rows):4d} Zeilen  {a['titel']}")
    tpl = umlaute(open(os.path.join(root, "tools", "template.html"), encoding="utf-8").read(), schuetze_code=False)
    out = (tpl.replace("__VERSION__", VERSION)
              .replace("__TASKS_JSON__", json.dumps(tasks, ensure_ascii=False))
              .replace("__STUFEN_JSON__", json.dumps({str(k): v for k, v in STUFEN.items()}, ensure_ascii=False)))
    path = os.path.join(root, "sql_tsql_pruefer.html")
    open(path, "w", encoding="utf-8").write(out)
    print("geschrieben:", path, f"({len(out)//1024} KB)")
    if args.dump:
        os.makedirs(args.dump, exist_ok=True)
        json.dump(dump, open(os.path.join(args.dump, "soll.json"), "w", encoding="utf-8"), ensure_ascii=False)


if __name__ == "__main__":
    main()
