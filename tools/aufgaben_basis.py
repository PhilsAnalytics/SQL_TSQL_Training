# Aufgabenquelle fuer den Pruefer (v0.2)
#
# Jede Aufgabe:
#   id, stufe, titel, text, tabellen, spalten, ordered, dec
#   ref      = SQLite-Abfrage, die das Sollergebnis aus den CSVs berechnet
#              (Spaltennamen genau wie in 'spalten')
#   hints    = 3 Hinweisstufen (Richtung, Sprachelement, Geruest mit Luecken)
#   loesungen = Liste (Bezeichnung, T-SQL-Code); mehrere Loesungswege moeglich
#
# Die Sollergebnisse werden NICHT im Klartext in die HTML-Datei geschrieben,
# sondern nur als Hashes (siehe build_pruefer.py).

STUFEN = {
    1: "Stufe 1 - Grundlagen",
    2: "Stufe 2 - Aggregation",
    3: "Stufe 3 - Joins (inner, left, right)",
}

AUFGABEN = [
    # ------------------------------------------------------------------ Stufe 1
    dict(
        id="G01", stufe=1, titel="Standorte auflisten",
        text="Zeige alle Standorte mit den Spalten `kuerzel`, `name`, `ort` und `typ`. "
             "Sortiere nach `standort_id` aufsteigend.",
        tabellen=["stamm.standorte"],
        spalten=["kuerzel", "name", "ort", "typ"], ordered=True,
        ref="select kuerzel, name, ort, typ from stamm_standorte order by standort_id",
        hints=[
            "Du brauchst nur eine Tabelle, und zwar aus dem Schema stamm.",
            "Nenne die vier Spalten einzeln, statt * zu verwenden. Sortiert wird mit order by - auch nach einer Spalte, die gar nicht im Ergebnis steht.",
            "select ___, ___, ___, ___\nfrom stamm.___\norder by ___;",
        ],
        loesungen=[("Standard", "select kuerzel, name, ort, typ\nfrom stamm.standorte\norder by standort_id;")],
    ),
    dict(
        id="G02", stufe=1, titel="Gesperrte Kunden",
        text="Welche Kunden haben den Status `gesperrt`? Zeige `kundennummer`, `firma` und `kreditlimit`, "
             "sortiert nach `kundennummer` aufsteigend.",
        tabellen=["vertrieb.kunden"],
        spalten=["kundennummer", "firma", "kreditlimit"], ordered=True,
        ref="select kundennummer, firma, kreditlimit from vertrieb_kunden where status = 'gesperrt' order by kundennummer",
        hints=[
            "Du suchst bestimmte Zeilen, nicht bestimmte Spalten. Das ist die Aufgabe von where.",
            "Texte stehen in SQL in einfachen Anfuehrungszeichen: status = 'gesperrt'.",
            "select kundennummer, ___, ___\nfrom vertrieb.kunden\nwhere ___ = '___'\norder by ___;",
        ],
        loesungen=[("Standard", "select kundennummer, firma, kreditlimit\nfrom vertrieb.kunden\nwhere status = 'gesperrt'\norder by kundennummer;")],
    ),
    dict(
        id="G03", stufe=1, titel="Die zehn teuersten Sendungen",
        text="Zeige die zehn Sendungen mit den hoechsten `frachtkosten`: `sendung_id`, `sendungsnummer`, `frachtkosten`. "
             "Sortiere absteigend nach `frachtkosten`. Bei gleichen Frachtkosten entscheidet `sendung_id` aufsteigend.",
        tabellen=["logistik.sendungen"],
        spalten=["sendung_id", "sendungsnummer", "frachtkosten"], ordered=True,
        ref="select sendung_id, sendungsnummer, frachtkosten from logistik_sendungen order by frachtkosten desc, sendung_id limit 10",
        hints=[
            "Zwei Dinge sind gefragt: eine Sortierung und eine Begrenzung auf zehn Zeilen.",
            "In T-SQL begrenzt man mit top (10) direkt hinter select. Es gibt auch die Variante offset ... fetch am Ende. Mehrere Sortierkriterien trennt man mit Komma.",
            "select top (10) ___, ___, ___\nfrom logistik.sendungen\norder by ___ desc, ___;",
        ],
        loesungen=[
            ("T-SQL mit top", "select top (10) sendung_id, sendungsnummer, frachtkosten\nfrom logistik.sendungen\norder by frachtkosten desc, sendung_id;"),
            ("Standard-SQL mit offset/fetch", "select sendung_id, sendungsnummer, frachtkosten\nfrom logistik.sendungen\norder by frachtkosten desc, sendung_id\noffset 0 rows fetch next 10 rows only;"),
        ],
    ),
    dict(
        id="G04", stufe=1, titel="Welche Lieferarten gibt es?",
        text="Zeige jede Lieferart aus den Sendungen genau einmal. Ergebnisspalte: `lieferart`.",
        tabellen=["logistik.sendungen"],
        spalten=["lieferart"], ordered=False,
        ref="select distinct lieferart from logistik_sendungen",
        hints=[
            "Die Tabelle hat sehr viele Zeilen, du willst aber nur die verschiedenen Werte.",
            "Mit distinct hinter select entfernst du doppelte Zeilen. Es gibt noch einen zweiten Weg ueber group by.",
            "select ___ ___\nfrom logistik.sendungen;",
        ],
        loesungen=[
            ("distinct", "select distinct lieferart\nfrom logistik.sendungen;"),
            ("group by", "select lieferart\nfrom logistik.sendungen\ngroup by lieferart;"),
        ],
    ),
    dict(
        id="G05", stufe=1, titel="Firmen, die mit Schmidt beginnen",
        text="Welche Kunden haben eine Firma, deren Name mit `Schmidt` beginnt? Zeige `kundennummer` und `firma`.",
        tabellen=["vertrieb.kunden"],
        spalten=["kundennummer", "firma"], ordered=False,
        ref="select kundennummer, firma from vertrieb_kunden where firma like 'Schmidt%'",
        hints=[
            "Es geht um einen Teil eines Textes, nicht um den ganzen Wert.",
            "Der Operator heisst like. Das Prozentzeichen % steht fuer beliebig viele beliebige Zeichen.",
            "select ___, ___\nfrom vertrieb.kunden\nwhere firma like '___%';",
        ],
        loesungen=[("like", "select kundennummer, firma\nfrom vertrieb.kunden\nwhere firma like 'Schmidt%';")],
    ),
    dict(
        id="G06", stufe=1, titel="Kunden ohne E-Mail",
        text="Wie viele Kunden haben keine E-Mail-Adresse hinterlegt? Ergebnis: eine Zeile, Spalte `anzahl_ohne_email`.",
        tabellen=["vertrieb.kunden"],
        spalten=["anzahl_ohne_email"], ordered=False,
        ref="select count(*) as anzahl_ohne_email from vertrieb_kunden where email is null",
        hints=[
            "Fehlende Werte sind in SQL NULL. NULL ist weder gleich noch ungleich irgendeinem Wert.",
            "Mit = null findest du nichts. Der richtige Vergleich lautet is null. Gezaehlt wird mit count(*).",
            "select count(*) as anzahl_ohne_email\nfrom vertrieb.kunden\nwhere email ___ ___;",
        ],
        loesungen=[
            ("count mit where", "select count(*) as anzahl_ohne_email\nfrom vertrieb.kunden\nwhere email is null;"),
            ("sum mit case", "select sum(case when email is null then 1 else 0 end) as anzahl_ohne_email\nfrom vertrieb.kunden;"),
        ],
    ),
    dict(
        id="G07", stufe=1, titel="Auftraege im Januar 2025",
        text="Wie viele Auftraege wurden im Januar 2025 erfasst (nach `auftragsdatum`)? Ergebnis: eine Zeile, Spalte `anzahl_auftraege`.",
        tabellen=["vertrieb.auftraege"],
        spalten=["anzahl_auftraege"], ordered=False,
        ref="select count(*) as anzahl_auftraege from vertrieb_auftraege where auftragsdatum between '2025-01-01' and '2025-01-31'",
        hints=[
            "Du brauchst einen Datumsbereich. Es gibt mindestens drei Wege, ihn auszudruecken.",
            "Datumswerte schreibst du als Text im Format 'JJJJ-MM-TT'. between ... and ... schliesst beide Grenzen ein. Alternativ: >= und <, oder die Funktionen year() und month().",
            "select count(*) as anzahl_auftraege\nfrom vertrieb.auftraege\nwhere auftragsdatum between '___' and '___';",
        ],
        loesungen=[
            ("between", "select count(*) as anzahl_auftraege\nfrom vertrieb.auftraege\nwhere auftragsdatum between '2025-01-01' and '2025-01-31';"),
            ("groesser-gleich / kleiner", "select count(*) as anzahl_auftraege\nfrom vertrieb.auftraege\nwhere auftragsdatum >= '2025-01-01'\n  and auftragsdatum <  '2025-02-01';"),
            ("year() und month()", "select count(*) as anzahl_auftraege\nfrom vertrieb.auftraege\nwhere year(auftragsdatum) = 2025\n  and month(auftragsdatum) = 1;"),
        ],
    ),
    dict(
        id="G08", stufe=1, titel="Zugestellte Sendungen",
        text="Wie viele Sendungen haben den Status `zugestellt`? Ergebnis: eine Zeile, Spalte `anzahl_zugestellt`. "
             "Schau dir die Werte in `status` genau an, bevor du zaehlst.",
        tabellen=["logistik.sendungen"],
        spalten=["anzahl_zugestellt"], ordered=False,
        ref="select count(*) as anzahl_zugestellt from logistik_sendungen where lower(rtrim(status)) = 'zugestellt'",
        hints=[
            "Echte Daten sind selten sauber. Pruefe zuerst, welche Werte in status vorkommen und wie oft, zum Beispiel mit group by status.",
            "Es gibt mehrere Schreibweisen desselben Status. Ueberlege, ob SQL Server sie bei einem Vergleich mit = ueberhaupt unterscheidet. Das haengt von der Collation der Datenbank ab.",
            "Die Collation deiner Datenbank ist Latin1_General_CI_AS (CI = case insensitive). Ausserdem ignoriert = beim Vergleich Leerzeichen am Ende. Teste beides mit einem normalen where status = 'zugestellt'.",
        ],
        loesungen=[
            ("Standardvergleich", "select count(*) as anzahl_zugestellt\nfrom logistik.sendungen\nwhere status = 'zugestellt';"),
            ("explizit bereinigt", "select count(*) as anzahl_zugestellt\nfrom logistik.sendungen\nwhere lower(rtrim(status)) = 'zugestellt';"),
        ],
    ),
    dict(
        id="G09", stufe=1, titel="Verspaetete Sendungen",
        text="Bei wie vielen Sendungen liegt das tatsaechliche Lieferdatum (`ist_lieferdatum`) nach dem geplanten (`soll_lieferdatum`)? "
             "Ergebnis: eine Zeile, Spalte `anzahl_verspaetet`.",
        tabellen=["logistik.sendungen"],
        spalten=["anzahl_verspaetet"], ordered=False,
        ref="select count(*) as anzahl_verspaetet from logistik_sendungen where ist_lieferdatum > soll_lieferdatum",
        hints=[
            "Zwei Spalten derselben Zeile lassen sich direkt miteinander vergleichen.",
            "Sendungen, die noch nicht zugestellt sind, haben kein ist_lieferdatum (NULL). Ueberlege, wie sich ein Vergleich mit NULL verhaelt, und ob du diese Zeilen extra behandeln musst.",
            "select count(*) as anzahl_verspaetet\nfrom logistik.sendungen\nwhere ___ > ___;",
        ],
        loesungen=[("Vergleich zweier Spalten", "select count(*) as anzahl_verspaetet\nfrom logistik.sendungen\nwhere ist_lieferdatum > soll_lieferdatum;")],
    ),

    # ------------------------------------------------------------------ Stufe 2
    dict(
        id="A01", stufe=2, titel="Kunden je Status",
        text="Zaehle die Kunden je `status`. Ergebnisspalten: `status`, `anzahl`.",
        tabellen=["vertrieb.kunden"],
        spalten=["status", "anzahl"], ordered=False,
        ref="select status, count(*) as anzahl from vertrieb_kunden group by status",
        hints=[
            "Du willst nicht eine Zahl, sondern eine Zahl pro Gruppe.",
            "Das ist group by. Alle Spalten im select, die keine Aggregatfunktion sind, muessen auch im group by stehen.",
            "select status, count(*) as anzahl\nfrom vertrieb.kunden\ngroup by ___;",
        ],
        loesungen=[("group by", "select status, count(*) as anzahl\nfrom vertrieb.kunden\ngroup by status;")],
    ),
    dict(
        id="A02", stufe=2, titel="Durchschnittliche Frachtkosten je Lieferart",
        text="Berechne die durchschnittlichen `frachtkosten` je `lieferart`, gerundet auf zwei Nachkommastellen. "
             "Ergebnisspalten: `lieferart`, `durchschnitt_fracht`.",
        tabellen=["logistik.sendungen"],
        spalten=["lieferart", "durchschnitt_fracht"], ordered=False,
        ref="select lieferart, round(avg(frachtkosten), 2) as durchschnitt_fracht from logistik_sendungen group by lieferart",
        hints=[
            "Gruppieren wie in der Aufgabe davor, aber mit einer anderen Aggregatfunktion.",
            "avg() berechnet den Mittelwert, round(wert, 2) rundet auf zwei Stellen. Die Funktionen lassen sich ineinander verschachteln.",
            "select lieferart, round(avg(___), 2) as durchschnitt_fracht\nfrom logistik.sendungen\ngroup by ___;",
        ],
        loesungen=[("round und avg", "select lieferart, round(avg(frachtkosten), 2) as durchschnitt_fracht\nfrom logistik.sendungen\ngroup by lieferart;")],
    ),
    dict(
        id="A03", stufe=2, titel="Sendungen je Monat 2025",
        text="Wie viele Sendungen wurden 2025 je Monat versendet (nach `versanddatum`)? Ergebnisspalten: `monat` (Zahl 1 bis 12), `anzahl`. "
             "Die Reihenfolge ist egal.",
        tabellen=["logistik.sendungen"],
        spalten=["monat", "anzahl"], ordered=False,
        ref="select cast(strftime('%m', versanddatum) as integer) as monat, count(*) as anzahl from logistik_sendungen where versanddatum >= '2025-01-01' and versanddatum < '2026-01-01' group by monat",
        hints=[
            "Erst auf das Jahr 2025 eingrenzen, dann nach dem Monat gruppieren.",
            "Die Funktion month(spalte) liefert den Monat als Zahl. Du kannst sie im select und im group by verwenden. Das Jahr grenzt du mit where ein.",
            "select month(versanddatum) as monat, count(*) as anzahl\nfrom logistik.sendungen\nwhere versanddatum >= '___' and versanddatum < '___'\ngroup by month(versanddatum);",
        ],
        loesungen=[
            ("Bereich im where", "select month(versanddatum) as monat, count(*) as anzahl\nfrom logistik.sendungen\nwhere versanddatum >= '2025-01-01'\n  and versanddatum <  '2026-01-01'\ngroup by month(versanddatum);"),
            ("year() im where", "select month(versanddatum) as monat, count(*) as anzahl\nfrom logistik.sendungen\nwhere year(versanddatum) = 2025\ngroup by month(versanddatum);"),
        ],
    ),
    dict(
        id="A04", stufe=2, titel="Kunden mit vielen Auftraegen",
        text="Welche Kunden haben mindestens 250 Auftraege (alle Status zaehlen)? Ergebnisspalten: `kunde_id`, `anzahl_auftraege`.",
        tabellen=["vertrieb.auftraege"],
        spalten=["kunde_id", "anzahl_auftraege"], ordered=False,
        ref="select kunde_id, count(*) as anzahl_auftraege from vertrieb_auftraege group by kunde_id having count(*) >= 250",
        hints=[
            "Du filterst hier nicht einzelne Zeilen, sondern fertige Gruppen.",
            "where wirkt vor dem Gruppieren, having wirkt danach. In having darfst du Aggregatfunktionen verwenden.",
            "select kunde_id, count(*) as anzahl_auftraege\nfrom vertrieb.auftraege\ngroup by ___\nhaving count(*) ___ 250;",
        ],
        loesungen=[("having", "select kunde_id, count(*) as anzahl_auftraege\nfrom vertrieb.auftraege\ngroup by kunde_id\nhaving count(*) >= 250;")],
    ),
    dict(
        id="A05", stufe=2, titel="Rechnungen je Status",
        text="Zeige je Rechnungsstatus die Anzahl der Rechnungen und die Summe der Bruttobetraege. "
             "Ergebnisspalten: `status`, `anzahl`, `summe_brutto`.",
        tabellen=["finanz.rechnungen"],
        spalten=["status", "anzahl", "summe_brutto"], ordered=False,
        ref="select status, count(*) as anzahl, sum(brutto) as summe_brutto from finanz_rechnungen group by status",
        hints=[
            "Mehrere Aggregatfunktionen duerfen im selben select stehen.",
            "count(*) zaehlt Zeilen, sum(spalte) addiert Werte.",
            "select status, count(*) as anzahl, sum(___) as summe_brutto\nfrom finanz.rechnungen\ngroup by ___;",
        ],
        loesungen=[("count und sum", "select status, count(*) as anzahl, sum(brutto) as summe_brutto\nfrom finanz.rechnungen\ngroup by status;")],
    ),

    # ------------------------------------------------------------------ Stufe 3
    dict(
        id="J01", stufe=3, titel="Kunden einer Branche (inner join)",
        text="Zeige alle Kunden der Branche `Bildung`: `kundennummer`, `firma` und die Branchenbezeichnung als Spalte `branche`.",
        tabellen=["vertrieb.kunden", "vertrieb.branchen"],
        spalten=["kundennummer", "firma", "branche"], ordered=False,
        ref="select k.kundennummer, k.firma, b.bezeichnung as branche from vertrieb_kunden k inner join vertrieb_branchen b on b.branche_id = k.branche_id where b.bezeichnung = 'Bildung'",
        hints=[
            "Die Branche steht nicht in der Kundentabelle, sondern nur als Nummer (branche_id). Den Namen musst du aus der zweiten Tabelle holen.",
            "inner join verbindet zwei Tabellen ueber eine gemeinsame Spalte: on b.branche_id = k.branche_id. Tabellen bekommen Kurznamen (Aliase), damit du die Spalten eindeutig ansprichst.",
            "select k.kundennummer, k.firma, b.bezeichnung as branche\nfrom vertrieb.kunden as k\ninner join vertrieb.branchen as b on b.___ = k.___\nwhere b.bezeichnung = '___';",
        ],
        loesungen=[("inner join", "select k.kundennummer, k.firma, b.bezeichnung as branche\nfrom vertrieb.kunden as k\ninner join vertrieb.branchen as b on b.branche_id = k.branche_id\nwhere b.bezeichnung = 'Bildung';")],
    ),
    dict(
        id="J02", stufe=3, titel="Auftraege eines Tages mit Kundenname",
        text="Zeige alle Auftraege vom 03.03.2025 (`auftragsdatum`) mit `auftragsnummer`, der Firma des Kunden (`firma`) und dem Auftragsstatus (`status`).",
        tabellen=["vertrieb.auftraege", "vertrieb.kunden"],
        spalten=["auftragsnummer", "firma", "status"], ordered=False,
        ref="select a.auftragsnummer, k.firma, a.status from vertrieb_auftraege a inner join vertrieb_kunden k on k.kunde_id = a.kunde_id where a.auftragsdatum = '2025-03-03'",
        hints=[
            "Auftraege kennen den Kunden nur ueber kunde_id. Die Firma steht in einer anderen Tabelle.",
            "Beide Tabellen haben eine Spalte status oder kunde_id. Damit SQL Server weiss, welche gemeint ist, setzt du den Alias davor (a.status).",
            "select a.auftragsnummer, k.firma, a.status\nfrom vertrieb.auftraege as a\ninner join vertrieb.kunden as k on k.___ = a.___\nwhere a.auftragsdatum = '___';",
        ],
        loesungen=[("inner join", "select a.auftragsnummer, k.firma, a.status\nfrom vertrieb.auftraege as a\ninner join vertrieb.kunden as k on k.kunde_id = a.kunde_id\nwhere a.auftragsdatum = '2025-03-03';")],
    ),
    dict(
        id="J03", stufe=3, titel="Mitarbeiter je Abteilung",
        text="Wie viele Mitarbeiter-Eintraege gibt es je Abteilung? Zeige den Abteilungsnamen als `abteilung` und die Anzahl als `anzahl_mitarbeiter`.",
        tabellen=["personal.mitarbeiter", "personal.abteilungen"],
        spalten=["abteilung", "anzahl_mitarbeiter"], ordered=False,
        ref="select ab.name as abteilung, count(*) as anzahl_mitarbeiter from personal_mitarbeiter m inner join personal_abteilungen ab on ab.abteilung_id = m.abteilung_id group by ab.name",
        hints=[
            "Erst verbinden, dann gruppieren. Die Gruppierung laeuft ueber den Namen aus der zweiten Tabelle.",
            "Nach dem join steht dir auch ab.name zur Verfuegung. Gruppiere danach und zaehle mit count(*).",
            "select ab.name as abteilung, count(*) as anzahl_mitarbeiter\nfrom personal.mitarbeiter as m\ninner join personal.abteilungen as ab on ab.___ = m.___\ngroup by ___;",
        ],
        loesungen=[("join und group by", "select ab.name as abteilung, count(*) as anzahl_mitarbeiter\nfrom personal.mitarbeiter as m\ninner join personal.abteilungen as ab on ab.abteilung_id = m.abteilung_id\ngroup by ab.name;")],
    ),
    dict(
        id="J04", stufe=3, titel="Sendungen je Abgangsstandort",
        text="Wie viele Sendungen gingen von jedem Standort ab? Zeige den Standortnamen als `standort` und die Anzahl als `anzahl`.",
        tabellen=["logistik.sendungen", "stamm.standorte"],
        spalten=["standort", "anzahl"], ordered=False,
        ref="select st.name as standort, count(*) as anzahl from logistik_sendungen s inner join stamm_standorte st on st.standort_id = s.abgangs_standort_id group by st.name",
        hints=[
            "Die Spalte in sendungen heisst anders als in standorte. Schau dir beide Spaltennamen an.",
            "In der on-Bedingung duerfen die Spalten unterschiedlich heissen: on st.standort_id = s.abgangs_standort_id.",
            "select st.name as standort, count(*) as anzahl\nfrom logistik.sendungen as s\ninner join stamm.standorte as st on st.___ = s.___\ngroup by ___;",
        ],
        loesungen=[("join und group by", "select st.name as standort, count(*) as anzahl\nfrom logistik.sendungen as s\ninner join stamm.standorte as st on st.standort_id = s.abgangs_standort_id\ngroup by st.name;")],
    ),
    dict(
        id="J05", stufe=3, titel="Kunden ohne Auftrag (left join)",
        text="Welche Kunden haben noch nie einen Auftrag erteilt? Zeige `kundennummer` und `firma`.",
        tabellen=["vertrieb.kunden", "vertrieb.auftraege"],
        spalten=["kundennummer", "firma"], ordered=False,
        ref="select k.kundennummer, k.firma from vertrieb_kunden k left join vertrieb_auftraege a on a.kunde_id = k.kunde_id where a.auftrag_id is null",
        hints=[
            "Ein inner join wirft Kunden ohne passenden Auftrag weg. Du willst sie aber gerade finden.",
            "Ein left join behaelt alle Zeilen der linken Tabelle. Wo es keinen Treffer gibt, sind die Spalten der rechten Tabelle NULL. Daran erkennst du die Kunden ohne Auftrag.",
            "select k.kundennummer, k.firma\nfrom vertrieb.kunden as k\nleft join vertrieb.auftraege as a on a.kunde_id = k.___\nwhere a.___ is null;",
        ],
        loesungen=[
            ("left join", "select k.kundennummer, k.firma\nfrom vertrieb.kunden as k\nleft join vertrieb.auftraege as a on a.kunde_id = k.kunde_id\nwhere a.auftrag_id is null;"),
            ("right join (Tabellen vertauscht)", "select k.kundennummer, k.firma\nfrom vertrieb.auftraege as a\nright join vertrieb.kunden as k on a.kunde_id = k.kunde_id\nwhere a.auftrag_id is null;"),
            ("not exists (ohne join)", "select k.kundennummer, k.firma\nfrom vertrieb.kunden as k\nwhere not exists (select 1 from vertrieb.auftraege as a where a.kunde_id = k.kunde_id);"),
        ],
    ),
    dict(
        id="J06", stufe=3, titel="Auftraege ohne Sendung",
        text="Es gibt Auftraege, zu denen keine Sendung existiert. Zaehle sie je Auftragsstatus. Ergebnisspalten: `status` (des Auftrags), `anzahl`.",
        tabellen=["vertrieb.auftraege", "logistik.sendungen"],
        spalten=["status", "anzahl"], ordered=False,
        ref="select a.status, count(*) as anzahl from vertrieb_auftraege a left join logistik_sendungen s on s.auftrag_id = a.auftrag_id where s.sendung_id is null group by a.status",
        hints=[
            "Gleiches Prinzip wie bei den Kunden ohne Auftrag, nur mit anderen Tabellen und zusaetzlich gruppiert.",
            "left join von auftraege auf sendungen, dann where ... is null auf eine Spalte der Sendungen, danach group by.",
            "select a.status, count(*) as anzahl\nfrom vertrieb.auftraege as a\nleft join logistik.sendungen as s on s.___ = a.___\nwhere s.___ is null\ngroup by a.status;",
        ],
        loesungen=[("left join und group by", "select a.status, count(*) as anzahl\nfrom vertrieb.auftraege as a\nleft join logistik.sendungen as s on s.auftrag_id = a.auftrag_id\nwhere s.sendung_id is null\ngroup by a.status;")],
    ),
    dict(
        id="J07", stufe=3, titel="Rechnungen ohne Zahlung (right join)",
        text="Zaehle die Rechnungen, zu denen es keine Zahlung gibt, je Rechnungsstatus. "
             "Schreibe die Abfrage mit einem `right join`, wobei `finanz.zahlungen` links und `finanz.rechnungen` rechts steht. "
             "Ergebnisspalten: `status` (der Rechnung), `anzahl`.",
        tabellen=["finanz.zahlungen", "finanz.rechnungen"],
        spalten=["status", "anzahl"], ordered=False,
        ref="select r.status, count(*) as anzahl from finanz_zahlungen z right join finanz_rechnungen r on r.rechnung_id = z.rechnung_id where z.zahlung_id is null group by r.status",
        hints=[
            "Ein right join ist ein left join mit vertauschten Seiten: Hier bleiben alle Zeilen der rechten Tabelle erhalten.",
            "Rechts steht finanz.rechnungen, also bleiben alle Rechnungen erhalten. Rechnungen ohne Zahlung erkennst du an NULL in den Spalten der Zahlungen.",
            "select r.status, count(*) as anzahl\nfrom finanz.zahlungen as z\nright join finanz.rechnungen as r on r.___ = z.___\nwhere z.___ is null\ngroup by r.status;",
        ],
        loesungen=[
            ("right join", "select r.status, count(*) as anzahl\nfrom finanz.zahlungen as z\nright join finanz.rechnungen as r on r.rechnung_id = z.rechnung_id\nwhere z.zahlung_id is null\ngroup by r.status;"),
            ("left join (Tabellen vertauscht)", "select r.status, count(*) as anzahl\nfrom finanz.rechnungen as r\nleft join finanz.zahlungen as z on z.rechnung_id = r.rechnung_id\nwhere z.zahlung_id is null\ngroup by r.status;"),
        ],
    ),
    dict(
        id="J08", stufe=3, titel="Zahlungen je Rechnungsstatus",
        text="Zeige je Rechnungsstatus die Anzahl der Zahlungen und die Summe der gezahlten Betraege. "
             "Ergebnisspalten: `status` (der Rechnung), `anzahl_zahlungen`, `summe_zahlungen`.",
        tabellen=["finanz.rechnungen", "finanz.zahlungen"],
        spalten=["status", "anzahl_zahlungen", "summe_zahlungen"], ordered=False,
        ref="select r.status, count(*) as anzahl_zahlungen, sum(z.betrag) as summe_zahlungen from finanz_rechnungen r inner join finanz_zahlungen z on z.rechnung_id = r.rechnung_id group by r.status",
        hints=[
            "Der Status gehoert zur Rechnung, die Betraege zur Zahlung. Du brauchst beide Tabellen.",
            "Erst inner join ueber rechnung_id, dann gruppieren nach dem Status der Rechnung und aggregieren ueber die Zahlungen.",
            "select r.status, count(*) as anzahl_zahlungen, sum(z.___) as summe_zahlungen\nfrom finanz.rechnungen as r\ninner join finanz.zahlungen as z on z.___ = r.___\ngroup by r.___;",
        ],
        loesungen=[("inner join und group by", "select r.status, count(*) as anzahl_zahlungen, sum(z.betrag) as summe_zahlungen\nfrom finanz.rechnungen as r\ninner join finanz.zahlungen as z on z.rechnung_id = r.rechnung_id\ngroup by r.status;")],
    ),
]
