#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SQL_TSQL_Training - Datenpruefung (v0.1)

Liest die vom Generator erzeugten CSV-Dateien in eine temporaere SQLite-Datenbank
und prueft Zeilenzahlen und Fremdschluessel. Hilft zu erkennen, ob die CSVs
vollstaendig und in sich schluessig sind, bevor sie in SQL Server geladen werden.

Aufruf (im Ordner generator):
    python pruefe_daten.py --profil klein
"""
import argparse
import csv
import json
import os
import sqlite3
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--profil", default="klein")
    ap.add_argument("--ordner", default=None)
    args = ap.parse_args()
    here = os.path.dirname(os.path.abspath(__file__))
    ordner = args.ordner or os.path.join(here, "..", "data", args.profil)
    with open(os.path.join(ordner, "manifest.json"), encoding="utf-8") as fh:
        man = json.load(fh)

    con = sqlite3.connect(":memory:")
    fehler = 0
    for name, t in man["tabellen"].items():
        tn = name.replace(".", "_")
        cols = t["spalten"]
        con.execute("create table %s (%s)" % (tn, ", ".join('"%s"' % c for c in cols)))
        with open(os.path.join(ordner, t["datei"]), newline="", encoding="utf-8") as fh:
            rd = csv.reader(fh)
            header = next(rd)
            if header != cols:
                print("FEHLER Kopfzeile passt nicht:", name)
                fehler += 1
            rows = [[(c if c != "" else None) for c in row] for row in rd]
        con.executemany("insert into %s values (%s)" % (tn, ",".join("?" * len(cols))), rows)
        if len(rows) != t["zeilen"]:
            print("FEHLER Zeilenzahl", name, len(rows), "statt", t["zeilen"])
            fehler += 1

    print("Fremdschluessel-Pruefung (Waisen):")
    for name, t in man["tabellen"].items():
        tn = name.replace(".", "_")
        for (col, parent, pcol) in t["fks"]:
            pn = parent.replace(".", "_")
            q = ('select count(*) from %s c left join %s p on c."%s" = p."%s" '
                 'where c."%s" is not null and p."%s" is null' % (tn, pn, col, pcol, col, pcol))
            n = con.execute(q).fetchone()[0]
            if n:
                print("  FEHLER %s.%s -> %s.%s: %d Waisen" % (name, col, parent, pcol, n))
                fehler += 1
    # eindeutige Schluessel
    eindeutig = [("vertrieb_kunden", "kundennummer"), ("vertrieb_auftraege", "auftragsnummer"),
                 ("logistik_sendungen", "sendungsnummer"), ("finanz_rechnungen", "rechnungsnummer"),
                 ("personal_mitarbeiter", "personalnummer"), ("personal_mitarbeiter", "email"),
                 ("fuhrpark_fahrzeuge", "kennzeichen"), ("lager_artikel", "artikelnummer"),
                 ("logistik_packstuecke", "sscc"), ("stamm_standorte", "kuerzel")]
    for tn, col in eindeutig:
        n = con.execute('select count(*) - count(distinct "%s") from %s' % (col, tn)).fetchone()[0]
        if n:
            print("  FEHLER Duplikate in %s.%s: %d" % (tn, col, n))
            fehler += 1
    print("Fertig. Fehler: %d" % fehler)
    sys.exit(1 if fehler else 0)


if __name__ == "__main__":
    main()
