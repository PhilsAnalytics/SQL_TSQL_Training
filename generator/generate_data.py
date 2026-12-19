#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SQL_TSQL_Training - Datengenerator (v0.1, Stufe 1)

Erzeugt reproduzierbare CSV-Dateien fuer die Datenbank "speditionsdb".
Nur Python-Standardbibliothek. Gleicher Seed + gleiche Profile = gleiche Daten.

Aufruf (im Ordner generator):
    python generate_data.py --profil klein

Alle Zufallswerte stammen aus random.Random(seed).random() - nichts anderes.
Alle Geldbetraege werden intern in Cent (ganze Zahlen) gerechnet.
Alle Personen, Firmen und Adressen sind frei erfunden.
"""
import argparse
import bisect
import csv
import datetime as dt
import json
import math
import os
import random
import sys

GENERATOR_VERSION = "0.1"
SEED = 20261219
START = dt.date(2024, 1, 2)      # erster Versandtag
END = dt.date(2026, 12, 18)      # "heute" im Datensatz

PROFILE = {
    "klein": dict(kunden=1500, sendungen_pro_tag=55, artikel=600, lieferanten=60,
                  fahrer_je_depot=7, lager_je_depot=5, dispo_je_depot=3,
                  vertrieb=12, buchhaltung=6, fuhrpark=3, it=3,
                  fahrzeuge_je_depot=4, stopps_je_tour=14),
    # Noch nicht verifiziert - wird in einer spaeteren Stufe getestet.
    "standard": dict(kunden=20000, sendungen_pro_tag=1700, artikel=3000, lieferanten=250,
                     fahrer_je_depot=20, lager_je_depot=40, dispo_je_depot=12,
                     vertrieb=60, buchhaltung=20, fuhrpark=8, it=10,
                     fahrzeuge_je_depot=16, stopps_je_tour=28),
}


# --------------------------------------------------------------------------
# Zufall (nur random() wird benutzt, damit Python-Versionen keine Rolle spielen)
# --------------------------------------------------------------------------
class Rng:
    def __init__(self, seed):
        self._r = random.Random(seed)

    def f(self):
        return self._r.random()

    def i(self, a, b):
        return a + int(self._r.random() * (b - a + 1))

    def pick(self, seq):
        return seq[int(self._r.random() * len(seq))]

    def chance(self, p):
        return self._r.random() < p

    def wpick(self, cum):
        x = self._r.random() * cum[-1]
        return bisect.bisect_right(cum, x)

    def gauss(self, mu, sd):
        s = sum(self._r.random() for _ in range(12)) - 6.0
        return mu + sd * s

    def shuffle(self, lst):
        for k in range(len(lst) - 1, 0, -1):
            j = int(self._r.random() * (k + 1))
            lst[k], lst[j] = lst[j], lst[k]


def cumulative(weights):
    out, s = [], 0.0
    for w in weights:
        s += w
        out.append(s)
    return out


def cents(c):
    return "%d.%02d" % divmod(c, 100)


# --------------------------------------------------------------------------
# Tabellen-Spezifikation (Spaltenreihenfolge = Reihenfolge im CREATE TABLE)
# --------------------------------------------------------------------------
SPECS = {
    "stamm.laender": dict(cols=["land_id", "name"], pk=None, money=None, fks=[]),
    "stamm.plz_gebiete": dict(cols=["plz", "ort", "bundesland", "region"], pk=None, money=None, fks=[]),
    "stamm.standorte": dict(cols=["standort_id", "kuerzel", "name", "typ", "strasse", "plz", "ort", "eroeffnet_am", "aktiv"],
                            pk="standort_id", money=None, fks=[("plz", "stamm.plz_gebiete", "plz")]),
    "stamm.kalender": dict(cols=["datum", "jahr", "quartal", "monat", "monatsname", "kalenderwoche", "wochentag_nr",
                                 "wochentag", "ist_wochenende", "ist_feiertag", "feiertag_name"],
                           pk=None, money=None, fks=[]),
    "personal.abteilungen": dict(cols=["abteilung_id", "name", "kostenstelle"], pk="abteilung_id", money=None, fks=[]),
    "personal.mitarbeiter": dict(cols=["mitarbeiter_id", "personalnummer", "vorname", "nachname", "abteilung_id",
                                       "vorgesetzter_id", "standort_id", "rolle", "eintrittsdatum", "austrittsdatum",
                                       "geburtsdatum", "email", "gehalt_brutto", "aktiv"],
                                 pk="mitarbeiter_id", money="gehalt_brutto",
                                 fks=[("abteilung_id", "personal.abteilungen", "abteilung_id"),
                                      ("vorgesetzter_id", "personal.mitarbeiter", "mitarbeiter_id"),
                                      ("standort_id", "stamm.standorte", "standort_id")]),
    "fuhrpark.fahrzeugtypen": dict(cols=["fahrzeugtyp_id", "bezeichnung", "nutzlast_kg", "zulaessiges_gesamtgewicht_kg",
                                         "ladevolumen_m3", "kuehlung", "verbrauch_l_100km"],
                                   pk="fahrzeugtyp_id", money=None, fks=[]),
    "fuhrpark.fahrzeuge": dict(cols=["fahrzeug_id", "kennzeichen", "fahrzeugtyp_id", "standort_id", "baujahr",
                                     "erstzulassung", "km_stand", "status", "anschaffungspreis", "letzte_hu"],
                               pk="fahrzeug_id", money="anschaffungspreis",
                               fks=[("fahrzeugtyp_id", "fuhrpark.fahrzeugtypen", "fahrzeugtyp_id"),
                                    ("standort_id", "stamm.standorte", "standort_id")]),
    "lager.artikelkategorien": dict(cols=["kategorie_id", "parent_id", "name"], pk="kategorie_id", money=None,
                                    fks=[("parent_id", "lager.artikelkategorien", "kategorie_id")]),
    "lager.lieferanten": dict(cols=["lieferant_id", "firma", "ort", "land_id", "zahlungsziel_tage", "aktiv"],
                              pk="lieferant_id", money=None, fks=[("land_id", "stamm.laender", "land_id")]),
    "lager.artikel": dict(cols=["artikel_id", "artikelnummer", "bezeichnung", "beschreibung", "kategorie_id",
                                "lieferant_id", "gewicht_kg", "laenge_cm", "breite_cm", "hoehe_cm", "ek_preis",
                                "vk_preis", "mwst_satz", "gefahrgut", "angelegt_am", "auslaufartikel"],
                          pk="artikel_id", money="vk_preis",
                          fks=[("kategorie_id", "lager.artikelkategorien", "kategorie_id"),
                               ("lieferant_id", "lager.lieferanten", "lieferant_id")]),
    "vertrieb.branchen": dict(cols=["branche_id", "bezeichnung"], pk="branche_id", money=None, fks=[]),
    "vertrieb.kundengruppen": dict(cols=["kundengruppe_id", "bezeichnung", "rabatt_prozent"], pk="kundengruppe_id",
                                   money=None, fks=[]),
    "vertrieb.kunden": dict(cols=["kunde_id", "kundennummer", "firma", "branche_id", "kundengruppe_id",
                                  "ansprechpartner", "email", "telefon", "ust_id", "angelegt_am", "status",
                                  "zahlungsziel_tage", "kreditlimit", "betreuer_id", "bemerkung"],
                            pk="kunde_id", money="kreditlimit",
                            fks=[("branche_id", "vertrieb.branchen", "branche_id"),
                                 ("kundengruppe_id", "vertrieb.kundengruppen", "kundengruppe_id"),
                                 ("betreuer_id", "personal.mitarbeiter", "mitarbeiter_id")]),
    "vertrieb.kundenadressen": dict(cols=["adresse_id", "kunde_id", "adresstyp", "strasse", "plz", "ort", "land_id",
                                          "ist_standard"],
                                    pk="adresse_id", money=None,
                                    fks=[("kunde_id", "vertrieb.kunden", "kunde_id"),
                                         ("land_id", "stamm.laender", "land_id")]),
    "vertrieb.auftraege": dict(cols=["auftrag_id", "auftragsnummer", "kunde_id", "lieferadresse_id", "auftragsdatum",
                                     "wunschtermin", "status", "kanal", "erfasst_von", "bemerkung"],
                               pk="auftrag_id", money=None,
                               fks=[("kunde_id", "vertrieb.kunden", "kunde_id"),
                                    ("lieferadresse_id", "vertrieb.kundenadressen", "adresse_id"),
                                    ("erfasst_von", "personal.mitarbeiter", "mitarbeiter_id")]),
    "vertrieb.auftragspositionen": dict(cols=["auftrag_id", "positionsnr", "artikel_id", "menge", "einzelpreis",
                                              "rabatt_prozent"],
                                        pk="auftrag_id", money="einzelpreis",
                                        fks=[("auftrag_id", "vertrieb.auftraege", "auftrag_id"),
                                             ("artikel_id", "lager.artikel", "artikel_id")]),
    "logistik.frachttarife": dict(cols=["tarif_id", "zone", "gewicht_von_kg", "gewicht_bis_kg", "preis",
                                        "gueltig_ab", "gueltig_bis"],
                                  pk="tarif_id", money="preis", fks=[]),
    "logistik.touren": dict(cols=["tour_id", "tourennummer", "standort_id", "fahrer_id", "fahrzeug_id", "datum",
                                  "abfahrt", "rueckkehr", "km_gefahren", "status"],
                            pk="tour_id", money=None,
                            fks=[("standort_id", "stamm.standorte", "standort_id"),
                                 ("fahrer_id", "personal.mitarbeiter", "mitarbeiter_id"),
                                 ("fahrzeug_id", "fuhrpark.fahrzeuge", "fahrzeug_id")]),
    "logistik.sendungen": dict(cols=["sendung_id", "sendungsnummer", "auftrag_id", "abgangs_standort_id",
                                     "lieferadresse_id", "tour_id", "versanddatum", "soll_lieferdatum",
                                     "ist_lieferdatum", "status", "prioritaet", "gewicht_kg", "volumen_m3",
                                     "anzahl_packstuecke", "frachtkosten", "zuschlag_betrag", "nachnahme_betrag",
                                     "versicherungswert", "waehrung", "lieferart", "incoterm", "gefahrgut",
                                     "referenz_kunde", "lieferhinweis", "tracking_json", "empfaenger_name",
                                     "zustellnachweis_ref", "sachbearbeiter_id", "quelle", "angelegt_am",
                                     "geaendert_am"],
                               pk="sendung_id", money="frachtkosten",
                               fks=[("auftrag_id", "vertrieb.auftraege", "auftrag_id"),
                                    ("abgangs_standort_id", "stamm.standorte", "standort_id"),
                                    ("lieferadresse_id", "vertrieb.kundenadressen", "adresse_id"),
                                    ("tour_id", "logistik.touren", "tour_id"),
                                    ("sachbearbeiter_id", "personal.mitarbeiter", "mitarbeiter_id")]),
    "logistik.packstuecke": dict(cols=["packstueck_id", "sendung_id", "laufnummer", "packstueckart", "gewicht_kg",
                                       "laenge_cm", "breite_cm", "hoehe_cm", "sscc"],
                                 pk="packstueck_id", money="gewicht_kg",
                                 fks=[("sendung_id", "logistik.sendungen", "sendung_id")]),
    "logistik.sendungsereignisse": dict(cols=["ereignis_id", "sendung_id", "zeitpunkt", "ereignistyp", "standort_id",
                                              "mitarbeiter_id", "bemerkung"],
                                        pk="ereignis_id", money=None,
                                        fks=[("sendung_id", "logistik.sendungen", "sendung_id"),
                                             ("standort_id", "stamm.standorte", "standort_id"),
                                             ("mitarbeiter_id", "personal.mitarbeiter", "mitarbeiter_id")]),
    "finanz.rechnungen": dict(cols=["rechnung_id", "rechnungsnummer", "auftrag_id", "kunde_id", "rechnungsdatum",
                                    "faellig_am", "netto", "mwst", "brutto", "status", "mahnstufe"],
                              pk="rechnung_id", money="brutto",
                              fks=[("auftrag_id", "vertrieb.auftraege", "auftrag_id"),
                                   ("kunde_id", "vertrieb.kunden", "kunde_id")]),
    "finanz.zahlungen": dict(cols=["zahlung_id", "rechnung_id", "zahldatum", "betrag", "zahlart", "referenz"],
                             pk="zahlung_id", money="betrag",
                             fks=[("rechnung_id", "finanz.rechnungen", "rechnung_id")]),
}

# Ladereihenfolge (Eltern vor Kindern)
LOAD_ORDER = [
    "stamm.laender", "stamm.plz_gebiete", "stamm.standorte", "stamm.kalender",
    "personal.abteilungen", "personal.mitarbeiter",
    "fuhrpark.fahrzeugtypen", "fuhrpark.fahrzeuge",
    "lager.artikelkategorien", "lager.lieferanten", "lager.artikel",
    "vertrieb.branchen", "vertrieb.kundengruppen", "vertrieb.kunden", "vertrieb.kundenadressen",
    "vertrieb.auftraege", "vertrieb.auftragspositionen",
    "logistik.frachttarife", "logistik.touren", "logistik.sendungen", "logistik.packstuecke",
    "logistik.sendungsereignisse",
    "finanz.rechnungen", "finanz.zahlungen",
]
IDENTITY = {t for t, s in SPECS.items() if s["pk"] in (
    "standort_id", "abteilung_id", "mitarbeiter_id", "fahrzeugtyp_id", "fahrzeug_id", "kategorie_id",
    "lieferant_id", "artikel_id", "branche_id", "kundengruppe_id", "kunde_id", "adresse_id", "auftrag_id",
    "tarif_id", "tour_id", "sendung_id", "packstueck_id", "ereignis_id", "rechnung_id", "zahlung_id")}
IDENTITY.discard("vertrieb.auftragspositionen")  # auftrag_id ist dort kein Identity


def conv(v):
    if v is None:
        return ""
    if isinstance(v, bool):
        return "1" if v else "0"
    if isinstance(v, dt.datetime):
        return v.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(v, dt.date):
        return v.isoformat()
    return str(v)


class TableOut:
    def __init__(self, outdir, name):
        self.name = name
        self.spec = SPECS[name]
        self.path = os.path.join(outdir, name.replace(".", "_") + ".csv")
        self.fh = open(self.path, "w", newline="", encoding="utf-8")
        self.w = csv.writer(self.fh)
        self.w.writerow(self.spec["cols"])
        self.n = 0
        self.sum_pk = 0
        self.sum_money = 0
        self._pk = self.spec["cols"].index(self.spec["pk"]) if self.spec["pk"] else None
        self._mo = None

    def write(self, row, money_cents=0):
        assert len(row) == len(self.spec["cols"]), (self.name, len(row), len(self.spec["cols"]))
        self.w.writerow([conv(v) for v in row])
        self.n += 1
        if self._pk is not None:
            self.sum_pk += row[self._pk]
        self.sum_money += money_cents

    def close(self):
        self.fh.close()


# --------------------------------------------------------------------------
# Stammdaten-Listen
# --------------------------------------------------------------------------
VORNAMEN = ["Anna", "Lukas", "Maria", "Jan", "Sabine", "Thomas", "Julia", "Michael", "Katrin", "Stefan", "Nicole",
            "Andreas", "Petra", "Markus", "Claudia", "Daniel", "Heike", "Christian", "Sandra", "Frank", "Birgit",
            "Tobias", "Monika", "Jens", "Susanne", "Matthias", "Katharina", "Oliver", "Anja", "Sven", "Melanie",
            "Dirk", "Franziska", "Patrick", "Silke", "Marco", "Jana", "Uwe", "Nadine", "Kai", "Lena", "Jörg",
            "Ines", "Ralf", "Tanja", "Björn", "Carina", "Timo", "Ulrike", "Henrik"]
NACHNAMEN = ["Müller", "Schmidt", "Schneider", "Fischer", "Weber", "Meyer", "Wagner", "Becker", "Schulz", "Hoffmann",
             "Schäfer", "Koch", "Bauer", "Richter", "Klein", "Wolf", "Schröder", "Neumann", "Schwarz", "Zimmermann",
             "Braun", "Krüger", "Hofmann", "Hartmann", "Lange", "Schmitt", "Werner", "Schmitz", "Krause", "Meier",
             "Lehmann", "Schmid", "Schulze", "Maier", "Köhler", "Herrmann", "König", "Walter", "Mayer", "Huber",
             "Kaiser", "Fuchs", "Peters", "Lang", "Scholz", "Möller", "Weiß", "Jung", "Hahn", "Schubert",
             "Vogel", "Friedrich", "Keller", "Günther", "Frank", "Berger", "Winkler", "Roth", "Beck", "Lorenz",
             "Brinkmann", "Westermann", "Tiemann", "Heitmann", "Niehaus", "Kruse", "Bohnenkamp", "Averbeck"]
STRASSEN = ["Hauptstraße", "Bahnhofstraße", "Gartenstraße", "Schulstraße", "Industriestraße", "Dorfstraße",
            "Bergstraße", "Kirchstraße", "Lindenstraße", "Ringstraße", "Waldstraße", "Mühlenweg", "Am Markt",
            "Hafenstraße", "Gewerbestraße", "Poststraße", "Feldstraße", "Wiesenweg", "Berliner Straße",
            "Rosenstraße", "Birkenweg", "Am Güterbahnhof", "Werkstraße", "Marktstraße", "Brückenstraße",
            "Neue Straße", "Zum Gewerbepark", "Osnabrücker Straße", "Bremer Straße", "Kölner Straße"]

# (Ort, erste PLZ, Bundesland, Anzahl PLZ-Eintraege)  - PLZ-Folgen sind synthetisch
STAEDTE = [
    ("Hamburg", "20095", "Hamburg", 10), ("Bremen", "28195", "Bremen", 6), ("Hannover", "30159", "Niedersachsen", 7),
    ("Braunschweig", "38100", "Niedersachsen", 4), ("Osnabrück", "49074", "Niedersachsen", 6),
    ("Oldenburg", "26121", "Niedersachsen", 4), ("Göttingen", "37073", "Niedersachsen", 3),
    ("Lingen (Ems)", "49808", "Niedersachsen", 2), ("Melle", "49324", "Niedersachsen", 2),
    ("Emden", "26721", "Niedersachsen", 2), ("Bremerhaven", "27568", "Bremen", 3),
    ("Kiel", "24103", "Schleswig-Holstein", 4), ("Lübeck", "23552", "Schleswig-Holstein", 4),
    ("Rostock", "18055", "Mecklenburg-Vorpommern", 4), ("Schwerin", "19053", "Mecklenburg-Vorpommern", 2),
    ("Berlin", "10115", "Berlin", 12), ("Potsdam", "14467", "Brandenburg", 3), ("Cottbus", "03042", "Brandenburg", 2),
    ("Magdeburg", "39104", "Sachsen-Anhalt", 4), ("Halle (Saale)", "06108", "Sachsen-Anhalt", 4),
    ("Leipzig", "04109", "Sachsen", 7), ("Dresden", "01067", "Sachsen", 7), ("Chemnitz", "09111", "Sachsen", 4),
    ("Erfurt", "99084", "Thüringen", 4), ("Jena", "07743", "Thüringen", 2),
    ("Münster", "48143", "Nordrhein-Westfalen", 5), ("Dortmund", "44135", "Nordrhein-Westfalen", 7),
    ("Essen", "45127", "Nordrhein-Westfalen", 6), ("Duisburg", "47051", "Nordrhein-Westfalen", 4),
    ("Düsseldorf", "40213", "Nordrhein-Westfalen", 7), ("Köln", "50667", "Nordrhein-Westfalen", 9),
    ("Bonn", "53111", "Nordrhein-Westfalen", 4), ("Wuppertal", "42103", "Nordrhein-Westfalen", 4),
    ("Bochum", "44787", "Nordrhein-Westfalen", 4), ("Bielefeld", "33602", "Nordrhein-Westfalen", 5),
    ("Paderborn", "33098", "Nordrhein-Westfalen", 3), ("Gütersloh", "33330", "Nordrhein-Westfalen", 2),
    ("Rheine", "48431", "Nordrhein-Westfalen", 2), ("Lengerich", "49525", "Nordrhein-Westfalen", 2),
    ("Aachen", "52062", "Nordrhein-Westfalen", 4), ("Mönchengladbach", "41061", "Nordrhein-Westfalen", 3),
    ("Frankfurt am Main", "60311", "Hessen", 9), ("Wiesbaden", "65183", "Hessen", 4), ("Kassel", "34117", "Hessen", 3),
    ("Darmstadt", "64283", "Hessen", 3), ("Mainz", "55116", "Rheinland-Pfalz", 4),
    ("Koblenz", "56068", "Rheinland-Pfalz", 2), ("Trier", "54290", "Rheinland-Pfalz", 2),
    ("Saarbrücken", "66111", "Saarland", 3), ("Stuttgart", "70173", "Baden-Württemberg", 8),
    ("Karlsruhe", "76133", "Baden-Württemberg", 5), ("Mannheim", "68159", "Baden-Württemberg", 5),
    ("Freiburg im Breisgau", "79098", "Baden-Württemberg", 4), ("Ulm", "89073", "Baden-Württemberg", 3),
    ("Heilbronn", "74072", "Baden-Württemberg", 2), ("München", "80331", "Bayern", 10),
    ("Nürnberg", "90402", "Bayern", 6), ("Augsburg", "86150", "Bayern", 4), ("Regensburg", "93047", "Bayern", 3),
    ("Würzburg", "97070", "Bayern", 3), ("Ingolstadt", "85049", "Bayern", 2),
]
REGION = {"Hamburg": "nord", "Bremen": "nord", "Niedersachsen": "nord", "Schleswig-Holstein": "nord",
          "Mecklenburg-Vorpommern": "nord", "Nordrhein-Westfalen": "west", "Rheinland-Pfalz": "west",
          "Saarland": "west", "Hessen": "west", "Berlin": "ost", "Brandenburg": "ost", "Sachsen": "ost",
          "Sachsen-Anhalt": "ost", "Thüringen": "ost", "Bayern": "sued", "Baden-Württemberg": "sued"}
# Einzugsgebiet: Bundesland -> Standort-Index (0-basiert in STANDORTE)
DEPOT_VON_LAND = {"Hamburg": 1, "Schleswig-Holstein": 1, "Mecklenburg-Vorpommern": 1,
                  "Niedersachsen": 0, "Bremen": 0,
                  "Nordrhein-Westfalen": 2, "Rheinland-Pfalz": 2, "Saarland": 2,
                  "Hessen": 3,
                  "Berlin": 4, "Brandenburg": 4, "Sachsen": 4, "Sachsen-Anhalt": 4, "Thüringen": 4,
                  "Bayern": 5, "Baden-Württemberg": 5}
AUSLAND = [("NL", "Enschede", "7511"), ("NL", "Venlo", "5911"), ("AT", "Salzburg", "5020"), ("AT", "Wien", "1010"),
           ("DK", "Padborg", "6330"), ("PL", "Poznań", "61-001"), ("BE", "Eupen", "4700"), ("CZ", "Praha", "110 00")]
LAENDER = [("DE", "Deutschland"), ("AT", "Österreich"), ("NL", "Niederlande"), ("BE", "Belgien"), ("DK", "Dänemark"),
           ("PL", "Polen"), ("CZ", "Tschechien"), ("FR", "Frankreich"), ("CH", "Schweiz"), ("IT", "Italien")]

# kuerzel, name, typ, strasse, plz, ort
STANDORTE = [
    ("OSN", "Zentrale Osnabrück", "Zentrale", "Hannoversche Straße 112", "49074", "Osnabrück", dt.date(2009, 3, 1)),
    ("HAM", "Depot Hamburg", "Depot", "Hafenrandstraße 40", "20095", "Hamburg", dt.date(2013, 6, 1)),
    ("KOE", "Depot Köln", "Depot", "Industrieweg 8", "50667", "Köln", dt.date(2014, 9, 1)),
    ("FRA", "Depot Frankfurt", "Depot", "Am Güterbahnhof 21", "60311", "Frankfurt am Main", dt.date(2016, 4, 1)),
    ("LEJ", "Umschlaglager Leipzig", "Umschlaglager", "Logistikallee 5", "04109", "Leipzig", dt.date(2018, 1, 15)),
    ("STR", "Depot Stuttgart", "Depot", "Gewerbestraße 17", "70173", "Stuttgart", dt.date(2019, 10, 1)),
]
# Entfernungsstufe zwischen Abgangsdepot (Zeile) und Zieldepot (Spalte): 1 = gleiches Gebiet ... 4 = sehr weit
ZONE = [[1, 2, 2, 3, 3, 4],
        [2, 1, 3, 3, 3, 4],
        [2, 3, 1, 2, 3, 3],
        [3, 3, 2, 1, 2, 2],
        [3, 3, 3, 2, 1, 3],
        [4, 4, 3, 2, 3, 1]]

ABTEILUNGEN = [("Geschäftsleitung", "1000"), ("Disposition", "2000"), ("Fahrdienst", "2100"), ("Lager", "2200"),
               ("Vertrieb", "3000"), ("Buchhaltung", "4000"), ("Fuhrparkmanagement", "2300"), ("IT", "5000")]

FAHRZEUGTYPEN = [  # bezeichnung, nutzlast, gesamtgewicht, ladevolumen, kuehlung, verbrauch
    ("Transporter 3,5 t", 1100, 3500, 14.0, False, 11.5),
    ("LKW 7,5 t", 2800, 7500, 32.0, False, 17.5),
    ("LKW 12 t", 6500, 12000, 45.0, False, 21.0),
    ("Kühl-LKW 7,5 t", 2400, 7500, 26.0, True, 19.5),
]

BRANCHEN = [  # Bezeichnung, Wortstaemme fuer Firmennamen
    ("Einzelhandel", ["Fachmarkt", "Kaufhaus", "Handels", "Markt"]),
    ("Großhandel", ["Großhandel", "Handelshaus", "Vertrieb", "Import-Export"]),
    ("Baugewerbe", ["Bau", "Hochbau", "Tiefbau", "Baustoffe"]),
    ("Gastronomie", ["Gasthaus", "Catering", "Hotel", "Restaurant"]),
    ("Handwerk", ["Elektrotechnik", "Sanitär", "Schreinerei", "Malerbetrieb"]),
    ("Industrie", ["Maschinenbau", "Metallbau", "Kunststofftechnik", "Fertigung"]),
    ("Gesundheitswesen", ["Praxis", "Pflegedienst", "Apotheke", "Medizintechnik"]),
    ("Bildung", ["Akademie", "Schulzentrum", "Bildungswerk", "Institut"]),
    ("Öffentliche Verwaltung", ["Stadtwerke", "Kreisverwaltung", "Bauhof", "Zweckverband"]),
    ("Landwirtschaft", ["Hof", "Agrar", "Landhandel", "Gartenbau"]),
    ("IT und Telekommunikation", ["Systemhaus", "Netzwerk", "Software", "Datentechnik"]),
    ("Dienstleistungen", ["Service", "Gebäudedienste", "Reinigung", "Sicherheitsdienst"]),
]
BRANCHEN_GEWICHT = [14, 12, 10, 6, 12, 12, 6, 4, 4, 6, 6, 8]
RECHTSFORMEN = ["GmbH", "GmbH", "GmbH", "GmbH & Co. KG", "GmbH & Co. KG", "KG", "e.K.", "AG", "UG (haftungsbeschränkt)", "OHG"]
KUNDENGRUPPEN = [("Standard", 0.0), ("Silber", 3.0), ("Gold", 5.0), ("Platin", 8.0), ("Händler", 12.0)]
KUNDENGRUPPEN_GEWICHT = [55, 20, 12, 5, 8]

MARKEN = ["Nordtec", "Kronwerk", "Baltic", "Rheinform", "Hansefix", "Alpenstolz", "Weserline", "Elbwerk", "Lindner",
          "Brandt", "Steinbach", "Vogelsang", "Haller", "Dortec", "Kaiserkraft", "Eichwald"]
VARIANTEN = ["Basic", "Pro", "Plus", "Premium", "Compact", "XL", "Set", "Standard", "Eco", "Profi", "Light", "Maxi"]

# Kategorie -> Unterkategorie -> (Grundname, Gewicht g von, bis, VK Cent von, bis, MwSt, Gefahrgut)
KATEGORIEN = {
    "Büroausstattung": {
        "Schreibtische": ("Schreibtisch", 20000, 45000, 14900, 52900, 19, False),
        "Bürostühle": ("Bürostuhl", 12000, 20000, 8900, 44900, 19, False),
        "Aktenschränke": ("Aktenschrank", 30000, 70000, 11900, 39900, 19, False),
        "Schreibwaren": ("Ordner-Set", 300, 12000, 200, 3900, 19, False),
        "Whiteboards": ("Whiteboard", 4000, 18000, 2900, 24900, 19, False)},
    "Werkzeug und Maschinen": {
        "Handwerkzeug": ("Werkzeugsatz", 300, 4000, 600, 8900, 19, False),
        "Akkuwerkzeug": ("Akkuschrauber", 1500, 6000, 5900, 34900, 19, True),
        "Elektrowerkzeug": ("Winkelschleifer", 2000, 12000, 4900, 49900, 19, False),
        "Werkstattausrüstung": ("Werkbank", 15000, 85000, 12900, 129000, 19, False),
        "Befestigungstechnik": ("Schraubensortiment", 500, 10000, 300, 7900, 19, False)},
    "Verpackung": {
        "Kartons": ("Versandkarton-Bündel", 2000, 18000, 600, 5900, 19, False),
        "Paletten": ("EPAL-Palette", 22000, 28000, 900, 2400, 19, False),
        "Folien und Klebeband": ("Stretchfolie", 1000, 15000, 400, 6900, 19, False),
        "Füllmaterial": ("Luftpolsterfolie", 1000, 8000, 800, 4900, 19, False),
        "Etiketten": ("Etikettenrolle", 300, 3000, 500, 3900, 19, False)},
    "Haushaltswaren": {
        "Küchenhelfer": ("Küchenset", 200, 5000, 400, 7900, 19, False),
        "Reinigungsmittel": ("Reiniger-Kanister", 1000, 12000, 300, 4900, 19, True),
        "Geschirr": ("Geschirrset", 2000, 15000, 1200, 12900, 19, False),
        "Textilien": ("Handtuchset", 500, 8000, 600, 9900, 19, False),
        "Aufbewahrung": ("Aufbewahrungsbox", 500, 9000, 500, 5900, 19, False)},
    "Elektronik": {
        "Netzwerktechnik": ("Switch", 200, 4000, 1200, 39900, 19, False),
        "Monitore": ("Monitor", 3000, 12000, 9900, 69900, 19, False),
        "Zubehör": ("Kabel-Set", 100, 2000, 500, 7900, 19, False),
        "Leuchten": ("LED-Leuchte", 300, 6000, 800, 18900, 19, False),
        "Akkus und Batterien": ("Akku-Pack", 100, 3000, 500, 9900, 19, True)},
    "Gartenbedarf": {
        "Gartengeräte": ("Gartenschere", 1000, 9000, 900, 12900, 19, False),
        "Erde und Dünger": ("Blumenerde", 5000, 25000, 400, 3900, 19, False),
        "Pflanzgefäße": ("Pflanzkübel", 1000, 20000, 500, 12900, 19, False),
        "Bewässerung": ("Gartenschlauch", 300, 8000, 500, 14900, 19, False),
        "Grillzubehör": ("Grillrost", 500, 25000, 800, 29900, 19, False)},
    "Sanitär und Heizung": {
        "Armaturen": ("Mischbatterie", 500, 6000, 1900, 29900, 19, False),
        "Rohre und Fittings": ("Fitting-Set", 100, 15000, 100, 8900, 19, False),
        "Heizkörper": ("Heizkörper", 6000, 45000, 5900, 44900, 19, False),
        "Dichtstoffe": ("Silikon-Kartusche", 300, 4000, 400, 2900, 19, True)},
    "Lebensmittel (Trockenware)": {
        "Kaffee und Tee": ("Kaffee-Bohnen", 250, 5000, 400, 5900, 7, False),
        "Süßwaren": ("Keks-Sortiment", 200, 6000, 200, 3900, 7, False),
        "Konserven": ("Konservenkarton", 400, 12000, 100, 4900, 7, False),
        "Getränke": ("Getränkekiste", 6000, 14000, 500, 2900, 19, False),
        "Backzutaten": ("Mehl-Sack", 1000, 25000, 200, 3900, 7, False)},
}
BESCHREIBUNG_TEILE = [
    "Robuste Ausführung für den gewerblichen Einsatz.", "Lieferung im Originalkarton.",
    "Geeignet für den täglichen Gebrauch in Betrieb und Büro.", "Mit 24 Monaten Herstellergarantie.",
    "Sofort ab Lager lieferbar.", "Verpackungseinheit laut Artikelstamm beachten.",
    "Hergestellt nach geltenden Normen.", "Platzsparend lagerbar und stapelbar.",
    "Auch als Mehrfachgebinde erhältlich.", "Pflegeleicht und langlebig.",
    "Nicht für den Außeneinsatz bei Frost geeignet.", "Zubehör separat bestellbar."]
HINWEISE = [
    "Anlieferung nur Mo-Fr 7-15 Uhr.", "Bitte vorher telefonisch anmelden.", "Hintereingang benutzen.",
    "Rampe 3, Ladebordwand erforderlich.", "Ware bitte im Wareneingang abgeben.", "Nicht vor 8 Uhr anliefern.",
    "Pforte besetzt bis 16 Uhr.", "Schranke vorhanden, Code beim Empfang erfragen.", "Mittagspause 12-13 Uhr.",
    "Palette muss ebenerdig abgestellt werden.", "Hofeinfahrt zwischen den Gebäuden.", "Ansprechpartner Lager.",
    "Sperrige Ware, zwei Personen erforderlich.", "Lieferung an Nachbarn nicht erlaubt.",
    "Kunde wünscht Zustellfenster am Vormittag."]
FEHLGRUENDE = ["Empfänger nicht angetroffen", "Annahme verweigert", "Adresse unvollständig", "Ladestelle gesperrt",
               "Anlieferzeit überschritten"]
KANAELE = ["edi", "portal", "telefon", "mail"]
LIEFERARTEN = [("Standard", 2, 1.0), ("Express", 1, 1.6), ("Same-Day", 0, 2.4)]
VERPACKUNGSARTEN = ["Karton", "Palette", "Gitterbox"]

TARIF_STUFEN = [(0, 10, 890), (10, 30, 1450), (30, 100, 2900), (100, 300, 6200), (300, 1000, 13900),
                (1000, 3000, 31000), (3000, 99999, 69000)]
ZONEN_FAKTOR = [1.0, 1.25, 1.55, 1.9]
TARIF_VERSIONEN = [(dt.date(2024, 1, 1), dt.date(2025, 3, 31), 1.0),
                   (dt.date(2025, 4, 1), dt.date(2025, 12, 31), 1.035),
                   (dt.date(2026, 1, 1), dt.date(9999, 12, 31), 1.0764)]
PREISINDEX = {2024: 1.0, 2025: 1.03, 2026: 1.055}


def easter(y):
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = ((h + l - 7 * m + 114) % 31) + 1
    return dt.date(y, month, day)


def feiertage(y):
    e = easter(y)
    td = dt.timedelta
    return {dt.date(y, 1, 1): "Neujahr", e - td(days=2): "Karfreitag", e + td(days=1): "Ostermontag",
            dt.date(y, 5, 1): "Tag der Arbeit", e + td(days=39): "Christi Himmelfahrt",
            e + td(days=50): "Pfingstmontag", dt.date(y, 10, 3): "Tag der Deutschen Einheit",
            dt.date(y, 12, 25): "1. Weihnachtstag", dt.date(y, 12, 26): "2. Weihnachtstag"}


MONATE = ["", "Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober",
          "November", "Dezember"]
WOCHENTAGE = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]
UMLAUT = {ord("ä"): "ae", ord("ö"): "oe", ord("ü"): "ue", ord("ß"): "ss", ord("Ä"): "ae", ord("Ö"): "oe",
          ord("Ü"): "ue", ord(" "): "", ord("&"): "", ord("."): "", ord(","): "", ord("("): "", ord(")"): ""}


def slug(s):
    return s.translate(UMLAUT).lower()


# --------------------------------------------------------------------------
# Hauptprogramm
# --------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="Datengenerator fuer SQL_TSQL_Training")
    ap.add_argument("--profil", choices=sorted(PROFILE), default="klein")
    ap.add_argument("--ausgabe", default=None, help="Zielordner (Standard: ../data/<profil>)")
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args()

    P = PROFILE[args.profil]
    here = os.path.dirname(os.path.abspath(__file__))
    outdir = args.ausgabe or os.path.join(here, "..", "data", args.profil)
    outdir = os.path.abspath(outdir)
    os.makedirs(outdir, exist_ok=True)

    r = Rng(args.seed)
    out = {t: TableOut(outdir, t) for t in LOAD_ORDER}

    # ---- Kalender, Werktage ------------------------------------------------
    hol = {}
    for y in range(2023, 2029):
        hol.update(feiertage(y))
    d = dt.date(2023, 1, 1)
    workdays = []
    while d <= dt.date(2027, 12, 31):
        wd = d.weekday()
        feier = hol.get(d)
        out["stamm.kalender"].write([d, d.year, (d.month - 1) // 3 + 1, d.month, MONATE[d.month],
                                     d.isocalendar()[1], wd + 1, WOCHENTAGE[wd], wd >= 5, feier is not None, feier])
        if wd < 5 and feier is None:
            workdays.append(d)
        d += dt.timedelta(days=1)
    wd_index = {x: i for i, x in enumerate(workdays)}

    def wd_on_or_after(day):
        return workdays[bisect.bisect_left(workdays, day)]

    def wd_add(day, n):
        i = bisect.bisect_left(workdays, day)
        return workdays[i + n]

    # ---- Laender, PLZ, Standorte --------------------------------------------
    for row in LAENDER:
        out["stamm.laender"].write(list(row))
    plz_set = set()
    staedte = []   # (ort, [plz...], bundesland, gewicht)
    for ort, base, land, n in STAEDTE:
        plzs = []
        for k in range(n):
            p = "%05d" % (int(base) + k)
            plzs.append(p)
            plz_set.add(p)
            out["stamm.plz_gebiete"].write([p, ort, land, REGION[land]])
        staedte.append((ort, plzs, land, n))
    stadt_cum = cumulative([s[3] for s in staedte])
    for i, (kz, name, typ, strasse, plz, ort, eroeffnet) in enumerate(STANDORTE, start=1):
        out["stamm.standorte"].write([i, kz, name, typ, strasse, plz, ort, eroeffnet, True])
    n_depots = len(STANDORTE)

    # ---- Abteilungen, Mitarbeiter ---------------------------------------------
    for i, (nm, ks) in enumerate(ABTEILUNGEN, start=1):
        out["personal.abteilungen"].write([i, nm, ks])
    ABT = {nm: i for i, (nm, _) in enumerate(ABTEILUNGEN, start=1)}
    mitarbeiter = []   # dict-Liste
    used_pnr = set()

    def neuer_ma(abt, rolle, depot, vorg, gehalt_c, eintritt=None, austritt_p=0.06):
        mid = len(mitarbeiter) + 1
        vn = r.pick(VORNAMEN)
        nn = r.pick(NACHNAMEN)
        if eintritt is None:
            if r.chance(0.8):
                eintritt = dt.date(2005, 1, 1) + dt.timedelta(days=r.i(0, (dt.date(2023, 12, 31) - dt.date(2005, 1, 1)).days))
            else:
                eintritt = START + dt.timedelta(days=r.i(0, (END - START).days - 60))
        austritt = None
        if r.chance(austritt_p):
            lo = max(eintritt + dt.timedelta(days=120), START + dt.timedelta(days=60))
            if lo < END - dt.timedelta(days=30):
                austritt = lo + dt.timedelta(days=r.i(0, (END - dt.timedelta(days=30) - lo).days))
        geb = dt.date(1962, 1, 1) + dt.timedelta(days=r.i(0, (dt.date(2004, 1, 1) - dt.date(1962, 1, 1)).days))
        m = dict(id=mid, abt=abt, rolle=rolle, depot=depot, eintritt=eintritt, austritt=austritt, vorg=vorg)
        mitarbeiter.append(m)
        email = "%s.%s%d@nordwest-logistik.example" % (slug(vn), slug(nn), mid)
        gehalt = int(gehalt_c * (0.9 + 0.25 * r.f()) / 100) * 100
        out["personal.mitarbeiter"].write(
            [mid, "P%04d" % (1000 + mid), vn, nn, ABT[abt], vorg, depot + 1 if depot is not None else None, rolle,
             eintritt, austritt, geb, email, cents(gehalt), austritt is None or austritt > END], money_cents=gehalt)
        return m

    gf = neuer_ma("Geschäftsleitung", "Geschäftsführer", 0, None, 1250000, dt.date(2009, 3, 1), 0)
    leiter = {}
    for nm, gh in [("Disposition", 620000), ("Fahrdienst", 600000), ("Lager", 560000), ("Vertrieb", 640000),
                   ("Buchhaltung", 600000), ("Fuhrparkmanagement", 580000), ("IT", 660000)]:
        leiter[nm] = neuer_ma(nm, "Abteilungsleitung", 0, gf["id"], gh, None, 0)
    teamleiter = {}   # (abteilung, depot) -> ma
    staff = {"fahrer": {}, "lager": {}, "dispo": {}, "vertrieb": [], "alle_sachb": []}
    for dep in range(n_depots):
        for abt, rolle, gh in [("Disposition", "Teamleitung Disposition", 470000),
                               ("Fahrdienst", "Teamleitung Fahrdienst", 460000),
                               ("Lager", "Teamleitung Lager", 440000)]:
            teamleiter[(abt, dep)] = neuer_ma(abt, rolle, dep, leiter[abt]["id"], gh, None, 0.02)
    for dep in range(n_depots):
        staff["fahrer"][dep] = [neuer_ma("Fahrdienst", "Kraftfahrer", dep, teamleiter[("Fahrdienst", dep)]["id"], 310000)
                                for _ in range(P["fahrer_je_depot"])]
        staff["lager"][dep] = [neuer_ma("Lager", "Lagerist", dep, teamleiter[("Lager", dep)]["id"], 290000)
                               for _ in range(P["lager_je_depot"])]
        staff["dispo"][dep] = [neuer_ma("Disposition", "Disponent", dep, teamleiter[("Disposition", dep)]["id"], 340000)
                               for _ in range(P["dispo_je_depot"])]
    for _ in range(P["vertrieb"]):
        dep = r.pick([0, 0, 0, 1, 2, 3, 5])
        staff["vertrieb"].append(neuer_ma("Vertrieb", "Vertriebsmitarbeiter", dep, leiter["Vertrieb"]["id"], 380000))
    for _ in range(P["buchhaltung"]):
        neuer_ma("Buchhaltung", "Buchhalter", 0, leiter["Buchhaltung"]["id"], 360000)
    for _ in range(P["fuhrpark"]):
        neuer_ma("Fuhrparkmanagement", "Fuhrparkdisponent", 0, leiter["Fuhrparkmanagement"]["id"], 350000)
    for _ in range(P["it"]):
        neuer_ma("IT", "Systemadministrator", 0, leiter["IT"]["id"], 450000)
    for dep in range(n_depots):
        staff["alle_sachb"] += staff["dispo"][dep]
    staff["alle_sachb"] += staff["vertrieb"]

    # ---- Fahrzeuge -------------------------------------------------------------
    for i, (bez, nl, gg, lv, kuehl, vb) in enumerate(FAHRZEUGTYPEN, start=1):
        out["fuhrpark.fahrzeugtypen"].write([i, bez, nl, gg, "%.1f" % lv, kuehl, "%.1f" % vb])
    fahrzeuge = {dep: [] for dep in range(n_depots)}
    kennz_pre = ["OS", "HH", "K", "F", "L", "S"]
    used_kz = set()
    fid = 0
    for dep in range(n_depots):
        for k in range(P["fahrzeuge_je_depot"]):
            fid += 1
            tp = r.wpick(cumulative([45, 35, 12, 8]))
            while True:
                kz = "%s-%s%s %d" % (kennz_pre[dep], chr(65 + r.i(0, 25)), chr(65 + r.i(0, 25)), r.i(1, 9999))
                if kz not in used_kz:
                    used_kz.add(kz)
                    break
            baujahr = r.i(2010, 2025)
            ez = dt.date(baujahr, r.i(1, 12), r.i(1, 28))
            st = "aktiv"
            x = r.f()
            if x < 0.07:
                st = "ausgemustert"
            elif x < 0.12:
                st = "werkstatt"
            preis = int(FAHRZEUGTYPEN[tp][1] * (60 + r.i(0, 25))) * 100
            hu = dt.date(2025, 1, 1) + dt.timedelta(days=r.i(0, 700)) if st != "ausgemustert" else None
            km = r.i(20000, 650000)
            out["fuhrpark.fahrzeuge"].write([fid, kz, tp + 1, dep + 1, baujahr, ez, km, st, cents(preis), hu],
                                            money_cents=preis)
            fahrzeuge[dep].append(dict(id=fid, nutz=FAHRZEUGTYPEN[tp][1] * 1000, status=st))

    # ---- Lieferanten, Artikel --------------------------------------------------
    kat_id = {}
    kid = 0
    for top, subs in KATEGORIEN.items():
        kid += 1
        kat_id[top] = kid
        out["lager.artikelkategorien"].write([kid, None, top])
    sub_info = []   # (sub_kid, top, subname, spec)
    for top, subs in KATEGORIEN.items():
        for sub, spec in subs.items():
            kid += 1
            kat_id[(top, sub)] = kid
            out["lager.artikelkategorien"].write([kid, kat_id[top], sub])
            sub_info.append((kid, top, sub, spec))
    land_codes = [l[0] for l in LAENDER]
    for lid in range(1, P["lieferanten"] + 1):
        ort = r.pick(staedte)[0]
        land = "DE" if r.chance(0.88) else r.pick(["AT", "NL", "PL", "CZ", "FR", "IT"])
        firma = "%s %s %s" % (r.pick(NACHNAMEN), r.pick(["Großhandel", "Handelshaus", "Vertrieb", "Werke", "Industriebedarf"]),
                              r.pick(["GmbH", "GmbH", "AG", "GmbH & Co. KG"]))
        out["lager.lieferanten"].write([lid, firma, ort, land, r.pick([14, 30, 30, 45, 60]), r.chance(0.95)])
    artikel = []
    for aid in range(1, P["artikel"] + 1):
        sk, top, sub, (grund, g0, g1, p0, p1, mwst, gef) = r.pick(sub_info)
        marke = r.pick(MARKEN)
        var = r.pick(VARIANTEN)
        nr = r.i(100, 990)
        bez = "%s %s %s %d" % (marke, grund, var, nr)
        beschr = " ".join(r.pick(BESCHREIBUNG_TEILE) for _ in range(r.i(2, 4)))
        g = int(g0 + (g1 - g0) * (r.f() ** 1.4))
        g = max(50, g // 10 * 10)
        vk = int(p0 + (p1 - p0) * (r.f() ** 1.6))
        vk = max(vk // 10 * 10 + 9, 99) if vk > 500 else max(vk, 99)
        ek = int(vk * (0.55 + 0.25 * r.f()))
        kante = (g / 1000.0) ** 0.4 * (8 + 8 * r.f())
        le = max(5, min(200, int(kante * 1.6)))
        br = max(4, min(150, int(kante * 1.1)))
        ho = max(2, min(120, int(kante * (0.4 + 0.8 * r.f()))))
        angelegt = dt.date(2015, 1, 1) + dt.timedelta(days=r.i(0, 3000))
        ausl = r.chance(0.04)
        lieferant = r.i(1, P["lieferanten"])
        out["lager.artikel"].write(
            [aid, "A%07d" % (1000000 + aid), bez, beschr, sk, lieferant, "%d.%03d" % divmod(g, 1000), le, br, ho,
             cents(ek), cents(vk), "%d.0" % mwst, gef, angelegt, ausl], money_cents=vk)
        artikel.append(dict(id=aid, g=g, vk=vk, mwst=mwst, gef=gef, vol_cm3=le * br * ho))
    art_cum = cumulative([1.0 / ((k + 1) ** 0.9) for k in range(len(artikel))])
    perm = list(range(len(artikel)))
    r.shuffle(perm)

    # ---- Branchen, Kundengruppen, Kunden, Adressen --------------------------------
    for i, (nm, _) in enumerate(BRANCHEN, start=1):
        out["vertrieb.branchen"].write([i, nm])
    for i, (nm, rab) in enumerate(KUNDENGRUPPEN, start=1):
        out["vertrieb.kundengruppen"].write([i, nm, "%.1f" % rab])
    branch_cum = cumulative(BRANCHEN_GEWICHT)
    gruppe_cum = cumulative(KUNDENGRUPPEN_GEWICHT)
    ADR_ID = [0]
    adressen = {}     # kunde_id -> list(dict)
    adr_by_id = {}
    kunden = []

    def ort_variante(ort):
        x = r.f()
        if x < 0.012:
            return ort.lower()
        if x < 0.022:
            return ort.upper()
        if x < 0.034:
            return ort + " "
        if x < 0.042:
            return ort.replace("ü", "ue").replace("ö", "oe").replace("ä", "ae")
        return ort

    def neue_adresse(kid_, typ, std, kopie=None):
        ADR_ID[0] += 1
        if kopie is not None:
            land, ort, plz, bl, strasse = kopie["land"], kopie["ort"], kopie["plz"], kopie["bl"], kopie["strasse"]
        else:
            if r.chance(0.03):
                land, ort, plz = r.pick(AUSLAND)
                bl = None
            else:
                st = staedte[r.wpick(stadt_cum)]
                ort = st[0]
                bl = st[2]
                land = "DE"
                if r.chance(0.015):
                    while True:
                        plz = "%05d" % (int(st[1][0]) + 60 + r.i(0, 30))
                        if plz not in plz_set:
                            break
                else:
                    plz = r.pick(st[1])
            strasse = "%s %d" % (r.pick(STRASSEN), r.i(1, 140))
        a = dict(id=ADR_ID[0], kunde=kid_, plz=plz, land=land, bl=bl, ort=ort, strasse=strasse)
        out["vertrieb.kundenadressen"].write([ADR_ID[0], kid_, typ, strasse, plz, ort_variante(ort), land, std])
        adr_by_id[ADR_ID[0]] = a
        return a

    def firmenname(bidx):
        nach = r.pick(NACHNAMEN)
        wort = r.pick(BRANCHEN[bidx][1])
        form = r.pick(RECHTSFORMEN)
        p = r.i(0, 3)
        if p == 0:
            return "%s %s %s" % (nach, wort, form)
        if p == 1:
            return "%s %s %s" % (wort, nach, form)
        if p == 2:
            return "%s & %s %s" % (nach, r.pick(NACHNAMEN), form)
        return "%s %s %s" % (r.pick(["Nord", "Süd", "West", "Ost", "Euro", "Union"]), wort, form)

    n_basis = P["kunden"]
    used_firmen = set()
    for kid_ in range(1, n_basis + 1):
        b = r.wpick(branch_cum)
        grp = r.wpick(gruppe_cum)
        firma = firmenname(b)
        while firma.upper() in used_firmen:
            firma = firmenname(b)
        used_firmen.add(firma.upper())
        vn, nn = r.pick(VORNAMEN), r.pick(NACHNAMEN)
        if r.chance(0.72):
            angelegt = dt.date(2012, 1, 1) + dt.timedelta(days=r.i(0, (dt.date(2023, 12, 31) - dt.date(2012, 1, 1)).days))
        else:
            angelegt = START + dt.timedelta(days=r.i(0, (END - START).days - 30))
        ende = None
        status = "aktiv"
        x = r.f()
        if x < 0.09:
            lo = max(angelegt + dt.timedelta(days=180), START)
            if lo < END:
                ende = lo + dt.timedelta(days=r.i(0, (END - lo).days))
                status = "inaktiv" if ende < END - dt.timedelta(days=60) else "aktiv"
        elif x < 0.125:
            lo = max(angelegt + dt.timedelta(days=90), START)
            if lo < END:
                ende = lo + dt.timedelta(days=r.i(0, (END - lo).days))
                status = "gesperrt"
        email = None if r.chance(0.12) else "%s@%s.example" % (slug(vn + "." + nn), slug(firma.split(" ")[0]))
        tel = None if r.chance(0.18) else "0%d %d" % (r.i(201, 9999), r.i(100000, 9999999))
        ust = None if r.chance(0.25) else "DE%09d" % r.i(100000000, 999999999)
        zz = r.pick([14, 14, 30, 30, 30, 45, 60])
        limit = [1000000, 2500000, 5000000, 10000000, 3000000][grp] if r.chance(0.97) else 0
        betreuer = r.pick(staff["vertrieb"])["id"]
        bem = None
        if r.chance(0.06):
            bem = r.pick(["Zahlungsverhalten beobachten.", "Großkunde, bevorzugt behandeln.",
                          "Rechnung nur per E-Mail.", "Lieferungen immer mit Voravis.",
                          "Altkunde, Konditionen 2019 vereinbart."])
        mf = r.pick([1, 1, 1, 2, 2, 3, 5, 8])
        w = 1.0 / ((r.f() + 0.015) ** 0.75)
        k = dict(id=kid_, angelegt=angelegt, ende=ende, mf=mf, w=w, firma=firma, anspr="%s %s" % (vn, nn), b=b)
        out["vertrieb.kunden"].write([kid_, "K%06d" % (100000 + kid_), firma, b + 1, grp + 1, "%s %s" % (vn, nn),
                                      email, tel, ust, angelegt, status, zz, cents(limit), betreuer, bem],
                                     money_cents=limit)
        kunden.append(k)
        k["zz"] = zz
        k["grp"] = grp
        a1 = neue_adresse(kid_, "rechnung", True)
        k["adr1"] = a1
        liste = [a1]
        extra = r.wpick(cumulative([45, 30, 15, 7, 3]))
        for j in range(extra + 1 if extra > 0 else 0):
            liste.append(neue_adresse(kid_, "liefer", j == 0))
        if extra == 0:
            # Rechnungsadresse ist zugleich Lieferadresse
            a1["ist_liefer"] = True
        adressen[kid_] = liste
        k["liefer"] = [a for a in liste if a is not a1] or [a1]
        k["depot"] = DEPOT_VON_LAND.get(k["liefer"][0]["bl"], 0) if k["liefer"][0]["bl"] else 0

    # Dubletten (Datenfalle): gleiche Firma in leicht anderer Schreibweise, neue Kundennummer, spaeter angelegt
    n_dup = int(n_basis * 0.022)
    for j in range(n_dup):
        orig = kunden[r.i(0, n_basis - 1)]
        kid_ = len(kunden) + 1
        b = orig["b"]
        fb = orig["firma"]
        varianten = [fb.upper(), fb.replace("GmbH", "GMBH"), fb + " ", fb.replace(" & ", " und "), fb.replace("GmbH & Co. KG", "GmbH")]
        firma = r.pick(varianten)
        if firma == fb:
            firma = fb.upper()
        angelegt = START + dt.timedelta(days=r.i(0, (END - START).days - 30))
        angelegt = max(angelegt, orig["angelegt"] + dt.timedelta(days=30))
        if angelegt > END - dt.timedelta(days=30):
            angelegt = END - dt.timedelta(days=30)
        email = "%s@%s.example" % (slug(orig["anspr"].replace(" ", ".")), slug(fb.split(" ")[0]))
        grp = 0
        k = dict(id=kid_, angelegt=angelegt, ende=None, mf=1, w=0.25, zz=14, grp=grp, firma=firma, anspr=orig["anspr"], b=b)
        out["vertrieb.kunden"].write([kid_, "K%06d" % (100000 + kid_), firma, b + 1, grp + 1, orig["anspr"],
                                      email, None, None, angelegt, "aktiv", 14, cents(1000000),
                                      r.pick(staff["vertrieb"])["id"], "Mögliche Dublette prüfen." if r.chance(0.2) else None],
                                     money_cents=1000000)
        kunden.append(k)
        a1 = neue_adresse(kid_, "rechnung", True, kopie=orig["adr1"])
        k["adr1"] = a1
        adressen[kid_] = [a1]
        k["liefer"] = [a1]
        k["depot"] = DEPOT_VON_LAND.get(a1["bl"], 0) if a1["bl"] else 0
    kunden_cum = cumulative([k["w"] for k in kunden])

    # ---- Frachttarife -------------------------------------------------------------
    tid = 0
    for (von, bis, vers) in TARIF_VERSIONEN:
        for zone in range(1, 5):
            for (g0, g1, base) in TARIF_STUFEN:
                tid += 1
                preis = int(round(base * ZONEN_FAKTOR[zone - 1] * vers / 10.0)) * 10
                out["logistik.frachttarife"].write([tid, zone, "%d.00" % g0, "%d.00" % g1, cents(preis), von, bis],
                                                   money_cents=preis)

    tarif_tab = {}
    tid = 0
    for vi, (von, bis, vers) in enumerate(TARIF_VERSIONEN):
        for zone in range(1, 5):
            for si, (g0, g1, base) in enumerate(TARIF_STUFEN):
                tarif_tab[(vi, zone, si)] = int(round(base * ZONEN_FAKTOR[zone - 1] * vers / 10.0)) * 10

    def tarif(zone, gewicht_kg, tag):
        vi = 0
        for k, (von, bis, _) in enumerate(TARIF_VERSIONEN):
            if von <= tag <= bis:
                vi = k
        for si, (g0, g1, _) in enumerate(TARIF_STUFEN):
            if g0 <= gewicht_kg < g1:
                return tarif_tab[(vi, zone, si)]
        return tarif_tab[(vi, zone, len(TARIF_STUFEN) - 1)]

    # ---- Hauptschleife ---------------------------------------------------------------
    cnt = dict(auftrag=0, sendung=0, packst=0, event=0, tour=0, rechnung=0, zahlung=0)
    buffer = {}          # (depot, datum) -> [sendung-dict]
    now_end = dt.datetime.combine(END, dt.time(18, 0))

    def dtm(day, minutes):
        return dt.datetime.combine(day, dt.time(0, 0)) + dt.timedelta(minutes=minutes)

    def verfuegbar(dep, tag):
        veh = [v for v in fahrzeuge[dep] if v["status"] != "ausgemustert" and not r.chance(0.04)]
        drv = [m for m in staff["fahrer"][dep]
               if m["eintritt"] <= tag and (m["austritt"] is None or m["austritt"] > tag) and not r.chance(0.06)]
        r.shuffle(veh)
        r.shuffle(drv)
        return veh, drv

    def verzug(tag):
        winter = tag.month in (12, 1, 2)
        p0 = 0.80 if winter else 0.86
        x = r.f()
        if x < p0:
            return 0
        if x < p0 + 0.08:
            return 1
        if x < p0 + 0.11:
            return 2
        if x < p0 + 0.125:
            return 3
        return r.i(4, 7)

    def lagerma(dep):
        pool = staff["lager"][dep]
        return r.pick(pool)["id"]

    def verarbeite_tag(tag):
        for dep in range(n_depots):
            items = buffer.pop((dep, tag), [])
            if not items:
                continue
            items.sort(key=lambda s: (s["plz"], s["id"]))
            veh, drv = verfuegbar(dep, tag)
            tours = []
            tour = None
            used_v = 0
            used_d = 0
            for s in items:
                s["tour"] = None
                if r.chance(0.006):
                    continue
                if (tour is None or len(tour["s"]) >= P["stopps_je_tour"]
                        or tour["load"] + s["g"] > tour["nutz"]):
                    if used_v >= len(veh) or used_d >= len(drv):
                        tour = None
                        continue
                    # Fahrzeug mit ausreichender Nutzlast suchen
                    ok = None
                    for q in range(used_v, len(veh)):
                        if veh[q]["nutz"] >= s["g"]:
                            ok = q
                            break
                    if ok is None:
                        tour = None
                        continue
                    veh[used_v], veh[ok] = veh[ok], veh[used_v]
                    cnt["tour"] += 1
                    tour = dict(id=cnt["tour"], dep=dep, veh=veh[used_v], drv=drv[used_d], s=[], load=0,
                                nutz=veh[used_v]["nutz"], abf=dtm(tag, 390 + r.i(0, 90)))
                    used_v += 1
                    used_d += 1
                    tours.append(tour)
                tour["s"].append(s)
                tour["load"] += s["g"]
                s["tour"] = tour
            # Zeiten und Touren schreiben
            for t in tours:
                zeit = t["abf"] + dt.timedelta(minutes=r.i(20, 45))
                for s in t["s"]:
                    zeit += dt.timedelta(minutes=r.i(12, 35))
                    s["stopp_zeit"] = zeit
                n = len(t["s"])
                ruck = zeit + dt.timedelta(minutes=r.i(30, 100))
                km = 25.0 + 3.2 * n + r.i(0, 400) / 10.0
                if tag > END:
                    out["logistik.touren"].write(
                        [t["id"], "T%s-%s%02d" % (tag.strftime("%y%m%d"), STANDORTE[dep][0], 1 + sum(1 for x in tours if x["id"] <= t["id"])),
                         dep + 1, t["drv"]["id"], t["veh"]["id"], tag, t["abf"], None, None, "geplant"])
                else:
                    out["logistik.touren"].write(
                        [t["id"], "T%s-%s%02d" % (tag.strftime("%y%m%d"), STANDORTE[dep][0], 1 + sum(1 for x in tours if x["id"] <= t["id"])),
                         dep + 1, t["drv"]["id"], t["veh"]["id"], tag, t["abf"], ruck, "%.1f" % km, "abgeschlossen"])
            for s in items:
                schreibe_sendung(s, tag)

    def schreibe_sendung(s, tag):
        dep = s["depot"]
        tour = s["tour"]
        ev = []   # (zeit, typ, standort_id, mitarbeiter, bemerkung)
        ev.append((s["t_angelegt"], "angelegt", dep + 1, s["sachb"] if s["quelle"] in ("telefon", "mail") else None, None))
        ev.append((s["t_kommiss"], "kommissioniert", dep + 1, lagerma(dep), None))
        ev.append((s["t_verladen"], "verladen", dep + 1, lagerma(dep), None))
        if r.chance(0.005):
            ev.append((s["t_verladen"] + dt.timedelta(minutes=r.i(1, 3)), "verladen", dep + 1, lagerma(dep), None))
        if s["umschlag"]:
            ev.append((dtm(s["versand"] + dt.timedelta(days=1), 240 + r.i(0, 120)), "umschlag", 5, None, None))
        empf = None
        nachweis = None
        for (adat, ok, grund) in s["versuche"]:
            if adat > END:
                continue
            if not ok:
                ev.append((dtm(adat, 600 + r.i(0, 360)), "zustellversuch_fehlgeschlagen", None, None, grund))
        fahrer = tour["drv"]["id"] if tour else None
        if tour and tag <= END:
            ev.append((tour["abf"], "zustellung_gestartet", dep + 1, fahrer, None))
        if s["outcome"] == "zugestellt" and s["final"] <= END:
            zt = s["stopp_zeit"] if tour else dtm(s["final"], 540 + r.i(0, 420))
            if r.chance(0.3):
                empf = "%s. %s" % (r.pick(VORNAMEN)[0], r.pick(NACHNAMEN))
            nachweis = "ZN-%s-%06d" % (s["final"].strftime("%y%m%d"), s["id"]) if r.chance(0.85) else None
            ev.append((zt, "zugestellt", None, fahrer, ("Empfangen: %s" % empf) if empf else None))
            if r.chance(0.005):
                ev.append((zt + dt.timedelta(minutes=r.i(1, 4)), "zugestellt", None, fahrer, None))
        elif s["outcome"] == "retour" and s["final"] <= END:
            ev.append((dtm(s["final"], 900 + r.i(0, 120)), "retour_eingeleitet", dep + 1, None, "Rücksendung an Absender"))
        elif s["outcome"] == "verloren" and s["verloren_am"] <= END:
            ev.append((dtm(s["verloren_am"], 600 + r.i(0, 300)), "verloren_gemeldet", dep + 1, None, "Sendung nicht auffindbar"))
        ev.sort(key=lambda e: e[0])
        # Ereignisse schreiben
        for (zt, typ, stid, ma, bem) in ev:
            cnt["event"] += 1
            out["logistik.sendungsereignisse"].write([cnt["event"], s["id"], zt, typ, stid, ma, bem])
        last = ev[-1][0]
        stationen = [{"typ": e[1], "ts": e[0].strftime("%Y-%m-%dT%H:%M:%S")} for e in ev]
        tj = json.dumps({"sendung": s["nr"], "version": 1, "gewicht_kg": s["g"] / 1000.0,
                         "stationen": stationen, "hinweise": s["hinweise"]},
                        ensure_ascii=False, separators=(",", ":"))
        ist = s["final"] if (s["outcome"] == "zugestellt" and s["final"] <= END) else None
        if ist is not None and r.chance(0.003):
            ist = dt.date(1900, 1, 1)     # Platzhalterdatum (Datenfalle)
        gew_kg = s["gewicht_ausgabe"]
        out["logistik.sendungen"].write(
            [s["id"], s["nr"], s["auftrag_id"], dep + 1, s["adresse_id"], tour["id"] if tour else None, s["versand"],
             s["soll"], ist, s["status"], s["prio"], gew_kg, s["vol"], s["n_pack"], cents(s["fracht"]),
             cents(s["zuschlag"]), cents(s["nachnahme"]) if s["nachnahme"] else None, cents(s["warenwert"]), "EUR",
             s["lieferart"], s["incoterm"], s["gef"], s["referenz"], s["lieferhinweis"], tj, empf, nachweis,
             s["sachb"], s["quelle"], s["t_angelegt"], last], money_cents=s["fracht"])

    def erzeuge_tag(v, n_orders, nur_offen=False):
        for _ in range(n_orders):
            # Kunde waehlen (Rejection Sampling)
            k = None
            for _try in range(60):
                c = kunden[r.wpick(kunden_cum)]
                if c["angelegt"] <= v and (c["ende"] is None or c["ende"] >= v):
                    k = c
                    break
            if k is None:
                continue
            adr = r.pick(k["liefer"]) if len(k["liefer"]) > 1 and r.chance(0.4) else k["liefer"][0]
            lag = r.wpick(cumulative([40, 40, 15, 5]))
            adat = v - dt.timedelta(days=lag)
            if nur_offen:
                adat = END - dt.timedelta(days=r.i(0, 1))
            kanal = r.pick(KANAELE)
            sachb = r.pick(staff["alle_sachb"])["id"]
            cnt["auftrag"] += 1
            aid = cnt["auftrag"]
            storno = (not nur_offen) and r.chance(0.04)
            # Positionen
            npos = r.wpick(cumulative([45, 28, 15, 8, 3, 1])) + 1
            chosen = []
            guard = 0
            while len(chosen) < npos and guard < 20:
                guard += 1
                a = artikel[perm[r.wpick(art_cum)]]
                if all(a["id"] != c["a"]["id"] for c in chosen):
                    g = a["g"]
                    opts = [1, 1, 1, 2, 2, 3, 4] if g > 20000 else [1, 1, 2, 2, 3, 4, 5, 6, 8] if g > 5000 else \
                        [1, 2, 2, 3, 4, 5, 6, 10, 12, 20] if g > 1000 else [1, 2, 3, 5, 6, 10, 12, 20, 24, 50, 100]
                    m = r.pick(opts) * (1 if r.chance(0.5) else k["mf"])
                    chosen.append(dict(a=a, m=m))
            # Gesamtgewicht begrenzen (max. 2.500 kg je Auftrag)
            while sum(c["m"] * c["a"]["g"] for c in chosen) > 2500000:
                for c in chosen:
                    c["m"] = max(1, c["m"] // 2)
                if all(c["m"] == 1 for c in chosen):
                    break
            rab_basis = int(KUNDENGRUPPEN[k["grp"]][1] * 10)
            lines = []
            for pn, c in enumerate(chosen, start=1):
                a = c["a"]
                preis = int(a["vk"] * PREISINDEX.get(v.year, 1.055)) // 10 * 10 + 9 if a["vk"] > 500 else a["vk"]
                rab = rab_basis + (50 if r.chance(0.07) else 0)
                net = (preis * c["m"] * (1000 - rab) + 500) // 1000
                lines.append(dict(pn=pn, a=a, m=c["m"], preis=preis, rab=rab, net=net))
                out["vertrieb.auftragspositionen"].write([aid, pn, a["id"], c["m"], cents(preis), "%.1f" % (rab / 10.0)],
                                                         money_cents=preis)
            wunsch = (v + dt.timedelta(days=r.i(1, 5))) if r.chance(0.6) else None
            erf = sachb if kanal in ("telefon", "mail") else None
            bem = r.pick(["Bitte Teillieferung vermeiden.", "Dringend.", "Lieferschein beilegen.",
                          "Ware bitte neutral verpacken.", "Rückfrage zu Artikel erfolgt."]) if r.chance(0.08) else None
            status_auf = None
            if storno:
                status_auf = "storniert"
            elif nur_offen:
                status_auf = "offen" if r.chance(0.7) else "in_bearbeitung"
            lieferung = []
            if not storno and not nur_offen:
                # ggf. in zwei Sendungen teilen
                groups = [lines]
                if len(lines) >= 2 and r.chance(0.06):
                    cut = r.i(1, len(lines) - 1)
                    groups = [lines[:cut], lines[cut:]]
                for grp_lines in groups:
                    lieferung.append(erzeuge_sendung(v, aid, k, adr, adat, lag, grp_lines, sachb, kanal))
            if status_auf is None:
                offen = [x for x in lieferung if x["outcome_final"] is False]
                status_auf = "versendet" if offen else "abgeschlossen"
            out["vertrieb.auftraege"].write(
                [aid, "A%d-%07d" % (adat.year, aid), k["id"], adr["id"], adat, wunsch, status_auf, kanal, erf, bem])
            # Rechnung
            if lieferung and all(x["outcome_final"] for x in lieferung):
                letzte = max(x["final"] for x in lieferung if x["final"])
                rd = letzte + dt.timedelta(days=r.i(0, 2))
                if rd <= END:
                    schreibe_rechnung(aid, k, lines, lieferung, rd)

    def erzeuge_sendung(v, aid, k, adr, adat, lag, lines, sachb, kanal):
        cnt["sendung"] += 1
        sid = cnt["sendung"]
        g_total = sum(l["m"] * l["a"]["g"] for l in lines)
        g_total = max(10, (g_total + 5) // 10 * 10)
        vol_cm3 = sum(l["m"] * l["a"]["vol_cm3"] for l in lines)
        vol_l = int(vol_cm3 * 1.15 / 1000)
        warenwert = sum(l["net"] for l in lines)
        gef = any(l["a"]["gef"] for l in lines)
        # Abgangsdepot
        zieldepot = DEPOT_VON_LAND.get(adr["bl"], 0) if adr["bl"] else 0
        dep = zieldepot if r.chance(0.85) else r.i(0, n_depots - 1)
        zone = ZONE[dep][zieldepot]
        x = r.f()
        la = LIEFERARTEN[0] if x < 0.78 else LIEFERARTEN[1] if x < 0.95 else LIEFERARTEN[2]
        soll = wd_add(v, la[1])
        # Ergebnis der Zustellung festlegen
        planned = wd_add(soll, verzug(v))
        y = r.f()
        outcome = "verloren" if y < 0.003 else "retour" if y < 0.025 else "zugestellt"
        versuche = []
        verloren_am = None
        if outcome == "zugestellt":
            if r.chance(0.04):
                versuche = [(planned, False, r.pick(FEHLGRUENDE)), (wd_add(planned, 1), True, None)]
            else:
                versuche = [(planned, True, None)]
        elif outcome == "retour":
            versuche = [(planned, False, r.pick(FEHLGRUENDE)), (wd_add(planned, 1), False, r.pick(FEHLGRUENDE))]
        else:
            versuche = [(planned, False, None)]
            verloren_am = wd_add(planned, 2)
        final = versuche[-1][0]
        if outcome == "verloren":
            final = planned
        # abgeschlossen bis END?
        if outcome == "verloren":
            abgeschlossen = verloren_am <= END
            if not abgeschlossen:
                outcome_vis = "offen"
            else:
                outcome_vis = "verloren"
        else:
            abgeschlossen = final <= END
            outcome_vis = outcome if abgeschlossen else "offen"
        if outcome_vis == "zugestellt":
            status = "zugestellt"
            if r.chance(0.01):
                status = r.pick(["Zugestellt", "ZUGESTELLT", "zugestellt "])
        elif outcome_vis == "retour":
            status = "retour"
        elif outcome_vis == "verloren":
            status = "verloren"
        else:
            if any((not ok) and ad <= END for (ad, ok, _) in versuche):
                status = "zustellversuch_fehlgeschlagen"
            elif v == END:
                status = "versendet"
            else:
                status = "unterwegs"
        # Schluessel fuer die Tourenplanung
        pending = [ad for (ad, ok, _) in versuche if ad > END]
        if outcome == "verloren":
            key = planned
        elif abgeschlossen:
            key = final
        else:
            key = pending[0] if pending else final
        # Zeitpunkte
        if la[1] == 0:
            # Same-Day: Auftrag geht frueh ein und wird vor der ersten Tour verladen
            if lag == 0:
                t_ang = dtm(v, 240 + r.i(0, 60))
                t_kom = t_ang + dt.timedelta(minutes=r.i(40, 60))
            else:
                t_ang = dtm(adat, 960 + r.i(0, 300))
                t_kom = dtm(v, 270 + r.i(0, 45))
            t_ver = t_kom + dt.timedelta(minutes=r.i(20, 40))
        else:
            if lag == 0:
                t_ang = dtm(v, 390 + r.i(0, 240))
                t_kom = t_ang + dt.timedelta(minutes=r.i(60, 180))
            else:
                t_ang = dtm(adat, 420 + r.i(0, 600))
                t_kom = dtm(v, 420 + r.i(0, 300))
            t_ver = t_kom + dt.timedelta(minutes=r.i(45, 150))
        # Frachtkosten
        g_kg = g_total / 1000.0
        base = tarif(zone, g_kg, v)
        fracht = int(round(base * la[2]))
        zuschlag = int(round(base * 0.06)) + (1500 if gef else 0)
        nachnahme = warenwert * 119 // 100 if r.chance(0.03) else None
        # Gewichtsausgabe (inkl. Datenfalle)
        gew_aus = "%d.%02d" % divmod(g_total // 10, 100)
        z = r.f()
        if z < 0.0015:
            gew_aus = "0.00"
        elif z < 0.0025:
            gew_aus = "-%d.%02d" % divmod(g_total // 10, 100)
        # Packstuecke
        n_pack = max(1, min(40, int(round(g_kg / (12 + 18 * r.f())))))
        gewichte = zerlege(g_total // 10, n_pack)
        for pn, gw in enumerate(gewichte, start=1):
            cnt["packst"] += 1
            art = "Palette" if gw > 8000 else "Gitterbox" if gw > 3500 and r.chance(0.2) else "Karton"
            if art == "Karton":
                le, br, ho = r.i(25, 70), r.i(20, 50), r.i(10, 50)
            else:
                le, br, ho = 120, 80, r.i(60, 160)
            out["logistik.packstuecke"].write(
                [cnt["packst"], sid, pn, art, "%d.%02d" % divmod(gw, 100), le, br, ho,
                 "340123%012d" % cnt["packst"]], money_cents=gw)
        prio = 1 if la[0] != "Standard" else (2 if r.chance(0.3) else 3)
        hinweis = None
        hw = []
        if r.chance(0.3):
            hw = [r.pick(HINWEISE) for _ in range(r.i(1, 3))]
            hinweis = " ".join(hw)
        s = dict(id=sid, nr="SN%010d" % (10000000 + sid), auftrag_id=aid, depot=dep, adresse_id=adr["id"],
                 plz=adr["plz"], versand=v, soll=soll, status=status, prio=prio, g=g_total,
                 gewicht_ausgabe=gew_aus, vol="%d.%03d" % divmod(vol_l, 1000), n_pack=n_pack, fracht=fracht,
                 zuschlag=zuschlag, nachnahme=nachnahme, warenwert=warenwert, lieferart=la[0],
                 incoterm=None if adr["land"] == "DE" else r.pick(["DAP", "DDP", "EXW"]), gef=gef,
                 referenz=("PO-%d" % r.i(100000, 999999)) if r.chance(0.7) else None, lieferhinweis=hinweis,
                 hinweise=hw, sachb=sachb, quelle=kanal if kanal != "mail" else "edi" if r.chance(0.5) else "mail",
                 t_angelegt=t_ang, t_kommiss=t_kom, t_verladen=t_ver, umschlag=(la[1] > 0 and dep != zieldepot and r.chance(0.6)),
                 versuche=versuche, outcome=outcome_vis if outcome_vis != "offen" else outcome, final=final,
                 verloren_am=verloren_am, outcome_final=abgeschlossen)
        s["outcome"] = outcome_vis if outcome_vis != "offen" else "offen"
        buffer.setdefault((dep, key), []).append(s)
        return s

    def zerlege(total, n):
        # verteilt "total" (in 10-g-Einheiten) in n Teile >= 1, Summe bleibt exakt total
        if n == 1:
            return [total]
        w = [0.3 + r.f() for _ in range(n)]
        sw = sum(w)
        teile = [1 + int((total - n) * x / sw) for x in w]
        teile[0] += total - sum(teile)
        return teile

    def schreibe_rechnung(aid, k, lines, lieferung, rd):
        cnt["rechnung"] += 1
        rid = cnt["rechnung"]
        ware = sum(l["net"] for l in lines)
        fracht = sum(x["fracht"] + x["zuschlag"] for x in lieferung)
        mwst = sum((l["net"] * l["a"]["mwst"] + 50) // 100 for l in lines) + (fracht * 19 + 50) // 100
        netto = ware + fracht
        brutto = netto + mwst
        zz = k["zz"]
        faellig = rd + dt.timedelta(days=zz)
        verloren_oder_retour = any(x["outcome"] in ("retour", "verloren") for x in lieferung)
        zahlungen = []
        status = "offen"
        mahn = 0
        if verloren_oder_retour:
            status = "storniert"
        else:
            x = r.f()
            if x < 0.78:
                zd = rd + dt.timedelta(days=r.i(3, zz))
                zahlungen.append((zd, brutto))
            elif x < 0.93:
                zd = faellig + dt.timedelta(days=r.i(3, 40))
                zahlungen.append((zd, brutto))
            elif x < 0.97:
                zd = faellig + dt.timedelta(days=r.i(41, 120))
                zahlungen.append((zd, brutto))
            elif x < 0.985:
                teil = brutto * r.i(30, 70) // 100
                zd = faellig + dt.timedelta(days=r.i(-5, 15))
                zahlungen.append((zd, teil))
                if r.chance(0.5):
                    zahlungen.append((zd + dt.timedelta(days=r.i(20, 60)), brutto - teil))
            else:
                zahlungen = []   # zahlt nie (Mahnwesen)
            zahlungen = [(zd, b) for (zd, b) in zahlungen if zd <= END]
            bezahlt = sum(b for _, b in zahlungen)
            if bezahlt >= brutto:
                status = "bezahlt"
            elif bezahlt > 0:
                status = "teilbezahlt"
            else:
                status = "offen"
            if status != "bezahlt":
                ueber = (END - faellig).days
                mahn = 3 if ueber > 60 else 2 if ueber > 30 else 1 if ueber > 14 else 0
        out["finanz.rechnungen"].write([rid, "R%d-%07d" % (rd.year, rid), aid, k["id"], rd, faellig, cents(netto),
                                        cents(mwst), cents(brutto), status, mahn], money_cents=brutto)
        for (zd, b) in zahlungen:
            cnt["zahlung"] += 1
            art = r.pick(["Überweisung"] * 82 + ["Lastschrift"] * 12 + ["Karte"] * 4 + ["Bar"] * 2)
            ref = None if r.chance(0.2) else "RE-%07d" % rid
            out["finanz.zahlungen"].write([cnt["zahlung"], rid, zd, cents(b), art, ref], money_cents=b)

    # Schleife ueber alle Versandtage
    i0 = wd_index[wd_on_or_after(START)]
    iend = bisect.bisect_right(workdays, END)
    for idx in range(i0, iend):
        v = workdays[idx]
        yearfac = 1.0 + 0.09 * ((v - START).days / 365.25)
        season = {1: 0.88, 2: 0.92, 3: 1.0, 4: 1.0, 5: 1.02, 6: 0.98, 7: 0.93, 8: 0.90, 9: 1.02, 10: 1.08,
                  11: 1.25, 12: 1.30}[v.month]
        if v.month == 12 and v.day >= 22:
            season *= 0.55
        wdf = {0: 1.12, 1: 1.05, 2: 1.0, 3: 1.0, 4: 0.88}[v.weekday()]
        mu = P["sendungen_pro_tag"] * yearfac * season * wdf
        n = max(0, int(round(r.gauss(mu, math.sqrt(mu)))))
        erzeuge_tag(v, n)
        verarbeite_tag(v)
    # Offene Auftraege fuer den naechsten Werktag (noch keine Sendung)
    nxt = workdays[iend]
    erzeuge_tag(nxt, int(P["sendungen_pro_tag"] * 0.9), nur_offen=True)
    # Zukuenftige Touren (geplant) fuer noch offene Sendungen
    for key_day in sorted({k[1] for k in buffer}):
        verarbeite_tag(key_day)

    for t in out.values():
        t.close()

    # ---- Manifest + Selbsttest ------------------------------------------------------
    manifest = dict(generator=GENERATOR_VERSION, profil=args.profil, seed=args.seed, start=START.isoformat(),
                    ende=END.isoformat(), tabellen={})
    for name in LOAD_ORDER:
        t = out[name]
        manifest["tabellen"][name] = dict(datei=os.path.basename(t.path), zeilen=t.n, pk_summe=t.sum_pk,
                                          betrag_summe_cent=t.sum_money, spalten=SPECS[name]["cols"],
                                          fks=SPECS[name]["fks"], identity=name in IDENTITY)
    with open(os.path.join(outdir, "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=1)
    write_selftest(manifest, os.path.join(here, "..", "db", "90_selbsttest_%s.sql" % args.profil))
    print("Fertig: %s" % outdir)
    for name in LOAD_ORDER:
        print("  %-34s %9d Zeilen" % (name, out[name].n))


def write_selftest(manifest, path):
    z = []
    z.append("-- Selbsttest fuer Profil '%s' (Generator v%s, Seed %d)" % (manifest["profil"], manifest["generator"], manifest["seed"]))
    z.append("-- Vergleicht Zeilenzahlen und Pruefsummen mit den Sollwerten des Generators.")
    z.append("use speditionsdb;")
    z.append("go")
    z.append("set nocount on;")
    z.append("create table #erwartet (tabelle varchar(60) not null, zeilen bigint not null, pk_summe bigint not null, betrag_summe decimal(20,2) not null);")
    vals = []
    for name, t in manifest["tabellen"].items():
        vals.append("  ('%s', %d, %d, %s)" % (name, t["zeilen"], t["pk_summe"], cents(t["betrag_summe_cent"])))
    z.append("insert into #erwartet values\n" + ",\n".join(vals) + ";")
    z.append("")
    teile = []
    for name, t in manifest["tabellen"].items():
        spec = SPECS[name]
        pk = "sum(cast(%s as bigint))" % spec["pk"] if spec["pk"] else "cast(0 as bigint)"
        mo = "sum(cast(%s as decimal(20,2)))" % spec["money"] if spec["money"] else "cast(0 as decimal(20,2))"
        teile.append("  select '%s' as tabelle, count_big(*) as zeilen, coalesce(%s, 0) as pk_summe, coalesce(%s, 0) as betrag_summe from %s"
                     % (name, pk, mo, name))
    z.append("with ist as (\n" + "\n  union all\n".join(teile) + "\n)")
    z.append("select e.tabelle, e.zeilen as soll_zeilen, i.zeilen as ist_zeilen,")
    z.append("       case when e.zeilen = i.zeilen and e.pk_summe = i.pk_summe and e.betrag_summe = i.betrag_summe")
    z.append("            then 'OK' else 'ABWEICHUNG' end as ergebnis")
    z.append("from #erwartet e")
    z.append("join ist i on i.tabelle = e.tabelle")
    z.append("order by case when e.zeilen = i.zeilen and e.pk_summe = i.pk_summe and e.betrag_summe = i.betrag_summe then 1 else 0 end, e.tabelle;")
    z.append("")
    z.append("drop table #erwartet;")
    with open(path, "w", encoding="utf-8", newline="\r\n") as fh:
        fh.write("\n".join(z) + "\n")


if __name__ == "__main__":
    main()
