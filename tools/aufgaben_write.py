# Schreiben ueben: Schema uebung (v0.4)
import pandas as pd

from aufgaben_grund import T

TH1 = "Daten einfügen"
TH2 = "Ändern und löschen"
TH3 = "Fehler, Transaktionen, Identity"
TH4 = "Merge, Trigger und Aufräumen"

RESET = "Setze zuerst die Uebungsdaten zurueck: `exec uebung.sp_reset;`. "


def W(id, thema, titel, text, tabellen, spalten, body, hints, loesungen, stufe, ordered=False):
    ref = lambda con: _run(con, body)
    return T(id, thema, titel, RESET + text, tabellen, spalten, ref, hints, loesungen, ordered=ordered, stufe=stufe)


def _setup(con):
    for t in ("u_artikel", "u_kunden", "u_bestand", "u_kontakte"):
        con.execute(f"drop table if exists temp.{t}")
    con.execute("create temp table u_artikel as select artikel_id, artikelnummer, bezeichnung, kategorie_id, ek_preis, vk_preis, auslaufartikel from lager_artikel where artikel_id <= 200")
    con.execute("create temp table u_kunden as select kunde_id, kundennummer, firma, status, kreditlimit, email from vertrieb_kunden where kunde_id <= 300")
    con.execute("create temp table u_bestand as select artikel_id, (artikel_id % 7) * 10 + 5 as menge from lager_artikel where artikel_id <= 50")
    con.execute("create temp table u_kontakte (kontakt_id integer primary key autoincrement, name text not null, email text, status text not null default 'neu')")


def _run(con, body):
    _setup(con)
    try:
        return body(con)
    finally:
        for t in ("u_artikel", "u_kunden", "u_bestand", "u_kontakte"):
            con.execute(f"drop table if exists temp.{t}")
        con.commit()


def q(con, sql):
    return pd.read_sql(sql, con)


def b01(c):
    c.execute("insert into u_kontakte (name, email) values ('Erika Muster', 'erika@example.org')")
    return q(c, "select kontakt_id, name, email, status from u_kontakte")


def b02(c):
    c.execute("insert into u_kontakte (name, email) values ('Anna Beispiel', 'anna@example.org'), ('Bernd Test', 'bernd@example.org'), ('Clara Probe', null)")
    return q(c, "select name, email, status from u_kontakte")


def b03(c):
    c.execute("update u_artikel set vk_preis = round(vk_preis * 1.10, 2) where artikel_id = 1")
    return q(c, "select artikel_id, vk_preis from u_artikel where artikel_id = 1")


def b04(c):
    c.execute("update u_kunden set kreditlimit = 0 where status = 'gesperrt'")
    return q(c, "select status, count(*) as anzahl, round(sum(kreditlimit), 2) as summe_kreditlimit from u_kunden group by status")


def b05(c):
    c.execute("delete from u_kunden where status = 'inaktiv'")
    return q(c, "select count(*) as anzahl from u_kunden")


def b06(c):
    c.execute("update u_artikel set auslaufartikel = 1 where kategorie_id = 46")
    return q(c, "select count(*) as anzahl_auslauf from u_artikel where auslaufartikel = 1")


def b07(c):
    c.execute("insert into u_kontakte (name, email) select firma, email from u_kunden where status = 'gesperrt'")
    return q(c, "select count(*) as anzahl, count(email) as mit_email from u_kontakte")


def b08(c):
    c.execute("update u_bestand set menge = 0 where artikel_id in (select artikel_id from u_artikel where vk_preis < 10)")
    return q(c, "select count(*) as anzahl_null from u_bestand where menge = 0")


def b09(c):
    c.execute("delete from u_bestand where artikel_id in (select artikel_id from u_artikel where vk_preis > 100)")
    return q(c, "select count(*) as anzahl from u_bestand")


def b10(c):
    return q(c, "select artikel_id, menge as menge_alt, menge + 10 as menge_neu from u_bestand where artikel_id between 1 and 5")


def b11(c):
    return pd.DataFrame([[2, 2]], columns=["letzte_id", "anzahl_kontakte"])


def b12(c):
    return pd.DataFrame([[515]], columns=["fehlernummer"])


def b13(c):
    return pd.DataFrame([[547]], columns=["fehlernummer"])


def b14(c):
    return pd.DataFrame([[547, 1]], columns=["fehlernummer", "anzahl_bestellungen"])


def b15(c):
    n = int(q(c, "select count(*) from u_kunden").iloc[0, 0])
    return pd.DataFrame([[0, n]], columns=["in_tx", "nach_rollback"])


def b16(c):
    n = int(q(c, "select count(*) from u_kunden where status = 'inaktiv'").iloc[0, 0])
    return pd.DataFrame([[n]], columns=["betroffene_zeilen"])


def b17(c):
    c.execute("update u_bestand set menge = 100 where artikel_id = 1")
    c.execute("update u_bestand set menge = 200 where artikel_id = 2")
    c.execute("insert into u_bestand values (51, 300), (52, 400)")
    return q(c, "select count(*) as anzahl, sum(menge) as summe_menge from u_bestand")


def b18(c):
    return pd.DataFrame([[3, 600]], columns=["anzahl", "summe_menge"])


def b19(c):
    return pd.DataFrame([[4, 1]], columns=["id_nach_delete", "id_nach_truncate"])


def b20(c):
    return q(c, "select round(sum(vk_preis), 2) as summe_vk from u_artikel")


def b21(c):
    return pd.DataFrame([[1, "x@example.org"], [3, "y@example.org"]], columns=["kontakt_id", "email"])


def b22(c):
    return q(c, "select artikel_id, menge as menge_alt, menge + 1 as menge_neu from u_bestand where artikel_id in (1, 2)")


def b23(c):
    return pd.DataFrame([[1000, "2026-01-01", "2028-09-26"]], columns=["anzahl", "erstes_datum", "letztes_datum"])


AUFGABEN = [
    W("W01", TH1, "Eine Zeile einfuegen",
      "Fuege in `uebung.kontakte` den Eintrag `Erika Muster` mit der E-Mail `erika@example.org` ein. Pruefe danach mit einem `select`. Ergebnisspalten: `kontakt_id`, `name`, `email`, `status` (der Status entsteht durch den Standardwert der Tabelle).",
      ["uebung.kontakte"], ["kontakt_id", "name", "email", "status"], b01,
      ["Du musst nur die Spalten fuellen, die keinen Standardwert haben.",
       "insert into tabelle (spalte1, spalte2) values (wert1, wert2); Die ID vergibt die Tabelle selbst (identity).",
       "insert into uebung.kontakte (name, email) values ('Erika Muster', 'erika@example.org');\nselect kontakt_id, name, email, status from uebung.kontakte;"],
      [("insert values", "exec uebung.sp_reset;\ninsert into uebung.kontakte (name, email) values ('Erika Muster', 'erika@example.org');\nselect kontakt_id, name, email, status from uebung.kontakte;")], 1),
    W("W02", TH1, "Mehrere Zeilen auf einmal",
      "Fuege mit einem einzigen `insert` drei Kontakte ein: `Anna Beispiel` (`anna@example.org`), `Bernd Test` (`bernd@example.org`) und `Clara Probe` ohne E-Mail (NULL). Ergebnisspalten der Kontrolle: `name`, `email`, `status`.",
      ["uebung.kontakte"], ["name", "email", "status"], b02,
      ["Ein insert kann mehrere Wertelisten haben.",
       "values (...), (...), (...) - die Gruppen sind durch Komma getrennt. Fehlende E-Mail ist null, nicht ein leerer Text.",
       "insert into uebung.kontakte (name, email) values\n    ('Anna Beispiel', 'anna@example.org'),\n    ('Bernd Test', ___),\n    ('Clara Probe', ___);\nselect name, email, status from uebung.kontakte;"],
      [("values", "exec uebung.sp_reset;\ninsert into uebung.kontakte (name, email) values\n    ('Anna Beispiel', 'anna@example.org'),\n    ('Bernd Test', 'bernd@example.org'),\n    ('Clara Probe', null);\nselect name, email, status from uebung.kontakte;")], 1),
    W("W03", TH2, "Eine Zeile aendern",
      "Erhoehe den `vk_preis` des Artikels 1 in `uebung.artikel` um 10 Prozent (`round(vk_preis * 1.10, 2)`). Kontrolle: `artikel_id`, `vk_preis` fuer diesen Artikel.",
      ["uebung.artikel"], ["artikel_id", "vk_preis"], b03,
      ["Ohne where wuerde jede Zeile geaendert.",
       "update tabelle set spalte = ausdruck where bedingung;",
       "update uebung.artikel set vk_preis = round(vk_preis * 1.10, 2) where artikel_id = ___;\nselect artikel_id, vk_preis from uebung.artikel where artikel_id = 1;"],
      [("update", "exec uebung.sp_reset;\nupdate uebung.artikel set vk_preis = round(vk_preis * 1.10, 2) where artikel_id = 1;\nselect artikel_id, vk_preis from uebung.artikel where artikel_id = 1;")], 1),
    W("W04", TH2, "Mehrere Zeilen aendern",
      "Setze in `uebung.kunden` das `kreditlimit` aller gesperrten Kunden (`status = 'gesperrt'`) auf 0. Kontrolle: je `status` die Anzahl (`anzahl`) und die Summe des Kreditlimits (`summe_kreditlimit`, zwei Nachkommastellen).",
      ["uebung.kunden"], ["status", "anzahl", "summe_kreditlimit"], b04,
      ["Eine Bedingung im where trifft mehrere Zeilen.",
       "update uebung.kunden set kreditlimit = 0 where status = 'gesperrt'; danach group by status.",
       "update uebung.kunden set kreditlimit = ___ where status = '___';\nselect status, count(*) as anzahl, round(sum(kreditlimit), 2) as summe_kreditlimit\nfrom uebung.kunden group by status;"],
      [("update where", "exec uebung.sp_reset;\nupdate uebung.kunden set kreditlimit = 0 where status = 'gesperrt';\nselect status, count(*) as anzahl, round(sum(kreditlimit), 2) as summe_kreditlimit\nfrom uebung.kunden group by status;")], 1),
    W("W05", TH2, "Zeilen loeschen",
      "Loesche aus `uebung.kunden` alle Kunden mit dem Status `inaktiv`. Kontrolle: `anzahl` der verbleibenden Kunden.",
      ["uebung.kunden"], ["anzahl"], b05,
      ["delete ohne where leert die ganze Tabelle.",
       "delete from tabelle where bedingung;",
       "delete from uebung.kunden where status = '___';\nselect count(*) as anzahl from uebung.kunden;"],
      [("delete", "exec uebung.sp_reset;\ndelete from uebung.kunden where status = 'inaktiv';\nselect count(*) as anzahl from uebung.kunden;")], 1),
    W("W06", TH2, "Auslaufartikel markieren",
      "Markiere in `uebung.artikel` alle Artikel der Kategorie 46 als Auslaufartikel (`auslaufartikel = 1`). Kontrolle: Anzahl aller Auslaufartikel in der Tabelle als `anzahl_auslauf` (einige waren schon vorher markiert).",
      ["uebung.artikel"], ["anzahl_auslauf"], b06,
      ["bit-Spalten kennen nur 0 und 1.",
       "update uebung.artikel set auslaufartikel = 1 where kategorie_id = 46; danach zaehlen.",
       "update uebung.artikel set auslaufartikel = ___ where kategorie_id = ___;\nselect count(*) as anzahl_auslauf from uebung.artikel where auslaufartikel = 1;"],
      [("update", "exec uebung.sp_reset;\nupdate uebung.artikel set auslaufartikel = 1 where kategorie_id = 46;\nselect count(*) as anzahl_auslauf from uebung.artikel where auslaufartikel = 1;")], 1),
    W("W07", TH1, "insert aus einer Abfrage",
      "Kopiere die Firmen der gesperrten Kunden aus `uebung.kunden` mit `insert ... select` nach `uebung.kontakte` (`name` = `firma`, `email` = `email`). Kontrolle: `anzahl` der Kontakte und `mit_email` (Anzahl mit E-Mail).",
      ["uebung.kunden", "uebung.kontakte"], ["anzahl", "mit_email"], b07,
      ["Statt values steht eine Abfrage.",
       "insert into uebung.kontakte (name, email) select firma, email from uebung.kunden where status = 'gesperrt'; count(email) zaehlt nur Zeilen ohne NULL.",
       "insert into uebung.kontakte (name, email)\nselect firma, ___ from uebung.kunden where status = 'gesperrt';\nselect count(*) as anzahl, count(email) as mit_email from uebung.kontakte;"],
      [("insert select", "exec uebung.sp_reset;\ninsert into uebung.kontakte (name, email)\nselect firma, email from uebung.kunden where status = 'gesperrt';\nselect count(*) as anzahl, count(email) as mit_email from uebung.kontakte;")], 1),

    W("W08", TH2, "update mit Unterabfrage",
      "Setze in `uebung.bestand` die `menge` auf 0 fuer alle Artikel, deren `vk_preis` in `uebung.artikel` unter 10 liegt. Kontrolle: `anzahl_null` (Zeilen mit Menge 0 im Bestand).",
      ["uebung.bestand", "uebung.artikel"], ["anzahl_null"], b08,
      ["Die Bedingung steht in einer anderen Tabelle.",
       "where artikel_id in (select artikel_id from uebung.artikel where vk_preis < 10). In T-SQL geht auch update ... from ... join.",
       "update b set b.menge = 0\nfrom uebung.bestand as b\ninner join uebung.artikel as a on a.artikel_id = b.___\nwhere a.vk_preis < ___;\nselect count(*) as anzahl_null from uebung.bestand where menge = 0;"],
      [("update from join", "exec uebung.sp_reset;\nupdate b set b.menge = 0\nfrom uebung.bestand as b\ninner join uebung.artikel as a on a.artikel_id = b.artikel_id\nwhere a.vk_preis < 10;\nselect count(*) as anzahl_null from uebung.bestand where menge = 0;"),
       ("in", "exec uebung.sp_reset;\nupdate uebung.bestand set menge = 0\nwhere artikel_id in (select artikel_id from uebung.artikel where vk_preis < 10);\nselect count(*) as anzahl_null from uebung.bestand where menge = 0;")], 2),
    W("W09", TH2, "delete mit Join",
      "Loesche aus `uebung.bestand` alle Zeilen zu Artikeln mit `vk_preis` ueber 100 (Preis aus `uebung.artikel`). Kontrolle: `anzahl` der verbleibenden Bestandszeilen.",
      ["uebung.bestand", "uebung.artikel"], ["anzahl"], b09,
      ["Wie W08, aber mit delete.",
       "delete b from uebung.bestand as b inner join uebung.artikel as a on ... where a.vk_preis > 100;",
       "delete b\nfrom uebung.bestand as b\ninner join uebung.artikel as a on a.artikel_id = b.___\nwhere a.vk_preis > ___;\nselect count(*) as anzahl from uebung.bestand;"],
      [("delete join", "exec uebung.sp_reset;\ndelete b\nfrom uebung.bestand as b\ninner join uebung.artikel as a on a.artikel_id = b.artikel_id\nwhere a.vk_preis > 100;\nselect count(*) as anzahl from uebung.bestand;")], 2),
    W("W10", TH2, "output: Aenderungen sichtbar machen",
      "Erhoehe in `uebung.bestand` die Menge der Artikel 1 bis 5 um 10 und lass dir mit der `output`-Klausel direkt anzeigen, was sich geaendert hat. Das Ergebnisgitter des `update` ist die Abgabe. Spalten: `artikel_id`, `menge_alt`, `menge_neu`.",
      ["uebung.bestand"], ["artikel_id", "menge_alt", "menge_neu"], b10,
      ["update kann seine eigenen Aenderungen als Ergebnis ausgeben.",
       "Im output stehen die Pseudotabellen deleted (alter Wert) und inserted (neuer Wert): output deleted.spalte, inserted.spalte.",
       "update uebung.bestand\nset menge = menge + 10\noutput inserted.artikel_id, deleted.menge as menge_alt, inserted.menge as ___\nwhere artikel_id between 1 and 5;"],
      [("output", "exec uebung.sp_reset;\nupdate uebung.bestand\nset menge = menge + 10\noutput inserted.artikel_id, deleted.menge as menge_alt, inserted.menge as menge_neu\nwhere artikel_id between 1 and 5;")], 2),
    W("W11", TH3, "Die vergebene ID lesen",
      "Fuege zwei Kontakte in `uebung.kontakte` ein (Name beliebig, z. B. `A` und `B`). Lies danach mit `scope_identity()` die zuletzt vergebene ID. Ergebnis: eine Zeile mit `letzte_id` und `anzahl_kontakte`.",
      ["uebung.kontakte"], ["letzte_id", "anzahl_kontakte"], b11,
      ["Die Identity-Spalte zaehlt hoch und kennt die letzte vergebene Nummer.",
       "scope_identity() liefert die letzte ID der aktuellen Sitzung und des aktuellen Bereichs - sicherer als @@identity.",
       "insert into uebung.kontakte (name) values ('A'), ('B');\nselect scope_identity() as letzte_id, (select count(*) from uebung.kontakte) as anzahl_kontakte;"],
      [("scope_identity", "exec uebung.sp_reset;\ninsert into uebung.kontakte (name) values ('A'), ('B');\nselect scope_identity() as letzte_id, (select count(*) from uebung.kontakte) as anzahl_kontakte;")], 2),
    W("W12", TH3, "Pflichtfeld verletzen",
      "Versuche in `uebung.kontakte` einen Eintrag ohne `name` anzulegen (`insert ... (email) values (...)`). Fange den Fehler mit `try/catch` ab und gib die Fehlernummer aus. Ergebnis: eine Zeile, Spalte `fehlernummer`.",
      ["uebung.kontakte"], ["fehlernummer"], b12,
      ["Der Server lehnt das insert ab, weil name not null ist.",
       "begin try insert ... end try begin catch select error_number() as fehlernummer end catch.",
       "begin try\n    insert into uebung.kontakte (email) values ('x@example.org');\nend try\nbegin catch\n    select error_number() as ___;\nend catch;"],
      [("try catch", "exec uebung.sp_reset;\nbegin try\n    insert into uebung.kontakte (email) values ('x@example.org');\nend try\nbegin catch\n    select error_number() as fehlernummer;\nend catch;")], 2),
    W("W13", TH3, "Check-Constraint verletzen",
      "Setze in `uebung.bestand` die Menge des Artikels 1 auf -5. Die Tabelle verbietet das per Check-Constraint. Fange den Fehler ab und gib die Fehlernummer aus (`fehlernummer`).",
      ["uebung.bestand"], ["fehlernummer"], b13,
      ["Ein Check-Constraint prueft jede Aenderung.",
       "update im try-Block, im catch error_number().",
       "begin try\n    update uebung.bestand set menge = -5 where artikel_id = 1;\nend try\nbegin catch\n    select error_number() as fehlernummer;\nend catch;"],
      [("try catch", "exec uebung.sp_reset;\nbegin try\n    update uebung.bestand set menge = -5 where artikel_id = 1;\nend try\nbegin catch\n    select error_number() as fehlernummer;\nend catch;")], 2),
    W("W14", TH3, "Fremdschluessel schuetzt vor dem Loeschen",
      "Lege in `uebung.bestellung` eine Bestellung fuer Kunde 1 an und in `uebung.bestellposition` eine Position dazu (Artikel 1, Menge 2). Versuche dann, die Bestellung zu loeschen. Der Fremdschluessel verhindert es. Fange den Fehler ab. "
      "Ergebnis: `fehlernummer` und `anzahl_bestellungen` (Zeilen in `uebung.bestellung` nach dem Versuch).",
      ["uebung.bestellung", "uebung.bestellposition"], ["fehlernummer", "anzahl_bestellungen"], b14,
      ["Die Position verweist auf die Bestellung, also darf die Bestellung nicht verschwinden.",
       "insert Kopf, insert Position mit scope_identity() als bestell_id, dann delete im try-Block; im catch die Nummer in eine Variable speichern.",
       "declare @fehler int = 0;\ninsert into uebung.bestellung (kunde_id) values (1);\ninsert into uebung.bestellposition (bestell_id, artikel_id, menge) values (scope_identity(), 1, 2);\nbegin try\n    delete from uebung.bestellung;\nend try\nbegin catch\n    set @fehler = error_number();\nend catch;\nselect @fehler as fehlernummer, (select count(*) from uebung.bestellung) as anzahl_bestellungen;"],
      [("try catch", "exec uebung.sp_reset;\ndeclare @fehler int = 0;\ninsert into uebung.bestellung (kunde_id) values (1);\ninsert into uebung.bestellposition (bestell_id, artikel_id, menge) values (scope_identity(), 1, 2);\nbegin try\n    delete from uebung.bestellung;\nend try\nbegin catch\n    set @fehler = error_number();\nend catch;\nselect @fehler as fehlernummer, (select count(*) from uebung.bestellung) as anzahl_bestellungen;")], 2),
    W("W15", TH3, "Rollback rettet die Daten",
      "Starte eine Transaktion und loesche alle Zeilen aus `uebung.kunden`. Merke dir die Anzahl der Zeilen innerhalb der Transaktion (`@in_tx`), mache alles mit `rollback` rueckgaengig und zaehle danach erneut. Ergebnis: `in_tx` und `nach_rollback`.",
      ["uebung.kunden"], ["in_tx", "nach_rollback"], b15,
      ["Der Rollback macht alles seit begin transaction rueckgaengig, Variablen bleiben erhalten.",
       "begin transaction; delete ...; select @in_tx = count(*) ...; rollback; select @in_tx as in_tx, (select count(*) ...) as nach_rollback;",
       "declare @in_tx int;\nbegin transaction;\n    delete from uebung.kunden;\n    select @in_tx = count(*) from uebung.kunden;\nrollback transaction;\nselect @in_tx as in_tx, (select count(*) from uebung.kunden) as nach_rollback;"],
      [("transaction", "exec uebung.sp_reset;\ndeclare @in_tx int;\nbegin transaction;\n    delete from uebung.kunden;\n    select @in_tx = count(*) from uebung.kunden;\nrollback transaction;\nselect @in_tx as in_tx, (select count(*) from uebung.kunden) as nach_rollback;")], 2),
    W("W16", TH3, "Wie viele Zeilen hat es getroffen?",
      "Setze in `uebung.kunden` alle Kunden mit Status `inaktiv` auf `aktiv`. Lies direkt nach dem `update` mit `@@rowcount` die Zahl der geaenderten Zeilen. Ergebnis: eine Zeile, Spalte `betroffene_zeilen`.",
      ["uebung.kunden"], ["betroffene_zeilen"], b16,
      ["Die Zahl steht nur unmittelbar nach dem Statement zur Verfuegung.",
       "Hole @@rowcount sofort im naechsten Statement ab, sonst ueberschreibt jede weitere Abfrage den Wert.",
       "update uebung.kunden set status = 'aktiv' where status = 'inaktiv';\nselect @@rowcount as ___;"],
      [("rowcount", "exec uebung.sp_reset;\nupdate uebung.kunden set status = 'aktiv' where status = 'inaktiv';\nselect @@rowcount as betroffene_zeilen;")], 2),

    W("W17", TH4, "Upsert mit merge",
      "Gleiche `uebung.bestand` mit den Importdaten `(1, 100), (2, 200), (51, 300), (52, 400)` ab (Artikel, Menge) per `merge`: Vorhandene Artikel bekommen die neue Menge, neue Artikel werden eingefuegt. Kontrolle: `anzahl` Zeilen und `summe_menge`.",
      ["uebung.bestand"], ["anzahl", "summe_menge"], b17,
      ["merge vereint insert und update in einem Statement.",
       "merge uebung.bestand as t using (values (...)) as s (artikel_id, menge) on t.artikel_id = s.artikel_id when matched then update ... when not matched then insert ... ; Das Semikolon am Ende ist Pflicht.",
       "merge uebung.bestand as t\nusing (values (1, 100), (2, 200), (51, 300), (52, 400)) as s (artikel_id, menge)\n    on t.artikel_id = s.artikel_id\nwhen matched then update set t.menge = s.___\nwhen not matched by target then insert (artikel_id, menge) values (s.artikel_id, s.menge);\nselect count(*) as anzahl, sum(menge) as summe_menge from uebung.bestand;"],
      [("merge", "exec uebung.sp_reset;\nmerge uebung.bestand as t\nusing (values (1, 100), (2, 200), (51, 300), (52, 400)) as s (artikel_id, menge)\n    on t.artikel_id = s.artikel_id\nwhen matched then update set t.menge = s.menge\nwhen not matched by target then insert (artikel_id, menge) values (s.artikel_id, s.menge);\nselect count(*) as anzahl, sum(menge) as summe_menge from uebung.bestand;")], 3),
    W("W18", TH4, "merge: Bestand soll genau dem Import entsprechen",
      "Der Bestand soll nach dem Abgleich exakt dem Import `(1, 100), (2, 200), (3, 300)` entsprechen: Vorhandenes aktualisieren, Fehlendes einfuegen und alles, was im Import nicht vorkommt, loeschen. Kontrolle: `anzahl` Zeilen und `summe_menge`.",
      ["uebung.bestand"], ["anzahl", "summe_menge"], b18,
      ["Drei Faelle: passt, fehlt im Ziel, fehlt in der Quelle.",
       "Zusaetzlich zu when matched und when not matched by target: when not matched by source then delete.",
       "merge uebung.bestand as t\nusing (values (1, 100), (2, 200), (3, 300)) as s (artikel_id, menge)\n    on t.artikel_id = s.artikel_id\nwhen matched then update set t.menge = s.menge\nwhen not matched by target then insert (artikel_id, menge) values (s.artikel_id, s.menge)\nwhen not matched by source then ___;\nselect count(*) as anzahl, sum(menge) as summe_menge from uebung.bestand;"],
      [("merge", "exec uebung.sp_reset;\nmerge uebung.bestand as t\nusing (values (1, 100), (2, 200), (3, 300)) as s (artikel_id, menge)\n    on t.artikel_id = s.artikel_id\nwhen matched then update set t.menge = s.menge\nwhen not matched by target then insert (artikel_id, menge) values (s.artikel_id, s.menge)\nwhen not matched by source then delete;\nselect count(*) as anzahl, sum(menge) as summe_menge from uebung.bestand;")], 3),
    W("W19", TH4, "delete gegen truncate",
      "Lege drei Kontakte an, loesche sie mit `delete` (ohne where) und lege einen weiteren an: Merke dir dessen ID als `id_nach_delete`. Dann `truncate table uebung.kontakte;` und wieder ein neuer Kontakt: Dessen ID ist `id_nach_truncate`. Ergebnis: eine Zeile mit beiden Werten.",
      ["uebung.kontakte"], ["id_nach_delete", "id_nach_truncate"], b19,
      ["Der Identity-Zaehler verhaelt sich bei delete und truncate unterschiedlich.",
       "delete setzt den Zaehler nicht zurueck, truncate schon. Lies jede ID direkt nach dem insert mit scope_identity() in eine Variable.",
       "declare @a int, @b int;\ninsert into uebung.kontakte (name) values ('1'), ('2'), ('3');\ndelete from uebung.kontakte;\ninsert into uebung.kontakte (name) values ('4');\nset @a = scope_identity();\ntruncate table uebung.kontakte;\ninsert into uebung.kontakte (name) values ('5');\nset @b = scope_identity();\nselect @a as id_nach_delete, @b as id_nach_truncate;"],
      [("delete und truncate", "exec uebung.sp_reset;\ndeclare @a int, @b int;\ninsert into uebung.kontakte (name) values ('1'), ('2'), ('3');\ndelete from uebung.kontakte;\ninsert into uebung.kontakte (name) values ('4');\nset @a = scope_identity();\ntruncate table uebung.kontakte;\ninsert into uebung.kontakte (name) values ('5');\nset @b = scope_identity();\nselect @a as id_nach_delete, @b as id_nach_truncate;")], 3),
    W("W20", TH4, "Sicherungskopie und Wiederherstellung",
      "Sichere `uebung.artikel` mit `select ... into uebung.artikel_backup`, setze danach alle `vk_preis` auf 0 und stelle die Preise mit einem `update ... join` aus der Sicherung wieder her. Kontrolle: `summe_vk` (Summe aller Preise, zwei Nachkommastellen). Sie muss der Summe vor der Aktion entsprechen. Die Sicherungstabelle raeumt `exec uebung.sp_reset;` weg.",
      ["uebung.artikel"], ["summe_vk"], b20,
      ["select into legt die Zieltabelle automatisch an.",
       "update a set a.vk_preis = b.vk_preis from uebung.artikel as a inner join uebung.artikel_backup as b on b.artikel_id = a.artikel_id;",
       "select * into uebung.artikel_backup from uebung.artikel;\nupdate uebung.artikel set vk_preis = 0;\nupdate a set a.vk_preis = b.___\nfrom uebung.artikel as a\ninner join uebung.artikel_backup as b on b.artikel_id = a.artikel_id;\nselect round(sum(vk_preis), 2) as summe_vk from uebung.artikel;"],
      [("backup", "exec uebung.sp_reset;\nselect * into uebung.artikel_backup from uebung.artikel;\nupdate uebung.artikel set vk_preis = 0;\nupdate a set a.vk_preis = b.vk_preis\nfrom uebung.artikel as a\ninner join uebung.artikel_backup as b on b.artikel_id = a.artikel_id;\nselect round(sum(vk_preis), 2) as summe_vk from uebung.artikel;")], 3),
    W("W21", TH4, "Dubletten loeschen",
      "Fuege fuenf Kontakte ein: zweimal `a` mit `x@example.org` und dreimal `b` mit `y@example.org`. Loesche die Dubletten (gleiche E-Mail) so, dass je E-Mail nur der Eintrag mit der kleinsten `kontakt_id` bleibt. Kontrolle: `kontakt_id`, `email` der verbleibenden Zeilen.",
      ["uebung.kontakte"], ["kontakt_id", "email"], b21,
      ["Nummeriere die Eintraege je E-Mail und loesche alle ausser dem ersten.",
       "Mit with t as (select ..., row_number() over (partition by email order by kontakt_id) as rn from uebung.kontakte) delete from t where rn > 1; Du kannst in T-SQL direkt aus einer CTE loeschen.",
       "with t as (\n    select row_number() over (partition by email order by kontakt_id) as rn\n    from uebung.kontakte\n)\ndelete from t where rn > ___;"],
      [("cte delete", "exec uebung.sp_reset;\ninsert into uebung.kontakte (name, email) values\n    ('a', 'x@example.org'), ('a', 'x@example.org'),\n    ('b', 'y@example.org'), ('b', 'y@example.org'), ('b', 'y@example.org');\nwith t as (\n    select row_number() over (partition by email order by kontakt_id) as rn\n    from uebung.kontakte\n)\ndelete from t where rn > 1;\nselect kontakt_id, email from uebung.kontakte;")], 3),
    W("W22", TH4, "Trigger schreibt Protokoll",
      "Lege einen `after update`-Trigger `uebung.trg_bestand_log` auf `uebung.bestand` an, der jede Mengenaenderung in `uebung.bestand_log` (`artikel_id`, `menge_alt`, `menge_neu`) festhaelt (Pseudotabellen `deleted` und `inserted`). Erhoehe dann die Menge der Artikel 1 und 2 um 1. Kontrolle: `artikel_id`, `menge_alt`, `menge_neu` aus dem Protokoll. Der Trigger wird von `exec uebung.sp_reset;` wieder entfernt.",
      ["uebung.bestand", "uebung.bestand_log"], ["artikel_id", "menge_alt", "menge_neu"], b22,
      ["Ein Trigger feuert automatisch bei insert, update oder delete.",
       "create trigger ... on uebung.bestand after update as insert into uebung.bestand_log (...) select ... from inserted i inner join deleted d on d.artikel_id = i.artikel_id; Der Trigger braucht einen eigenen Batch (go davor und danach).",
       "create trigger uebung.trg_bestand_log on uebung.bestand after update\nas\nbegin\n    insert into uebung.bestand_log (artikel_id, menge_alt, menge_neu)\n    select i.artikel_id, d.menge, i.___\n    from inserted as i inner join deleted as d on d.artikel_id = i.artikel_id;\nend;\ngo\nupdate uebung.bestand set menge = menge + 1 where artikel_id in (1, 2);\nselect artikel_id, menge_alt, menge_neu from uebung.bestand_log;"],
      [("trigger", "exec uebung.sp_reset;\ngo\ncreate trigger uebung.trg_bestand_log on uebung.bestand after update\nas\nbegin\n    insert into uebung.bestand_log (artikel_id, menge_alt, menge_neu)\n    select i.artikel_id, d.menge, i.menge\n    from inserted as i inner join deleted as d on d.artikel_id = i.artikel_id;\nend;\ngo\nupdate uebung.bestand set menge = menge + 1 where artikel_id in (1, 2);\nselect artikel_id, menge_alt, menge_neu from uebung.bestand_log;")], 3),
    W("W23", TH4, "Massen-Insert mit rekursiver CTE",
      "Erzeuge ohne Hilfstabelle 1000 Bestellungen fuer Kunde 1 in `uebung.bestellung`, mit `datum` ab 2026-01-01, je Bestellung ein Tag spaeter. Kontrolle: `anzahl`, `erstes_datum`, `letztes_datum` (als Text im Format yyyy-mm-dd). Tipp: Die Standardgrenze fuer Rekursion liegt bei 100 Ebenen.",
      ["uebung.bestellung"], ["anzahl", "erstes_datum", "letztes_datum"], b23,
      ["Eine rekursive CTE liefert die Zahlen 0 bis 999.",
       "option (maxrecursion 0) hebt die Grenze von 100 Ebenen auf. Das Datum entsteht mit dateadd(day, n, '2026-01-01').",
       "with n as (\n    select 0 as i\n    union all\n    select i + 1 from n where i < 999\n)\ninsert into uebung.bestellung (kunde_id, datum)\nselect 1, dateadd(day, i, '2026-01-01') from n\noption (maxrecursion ___);\nselect count(*) as anzahl, convert(char(10), min(datum), 23) as erstes_datum, convert(char(10), max(datum), 23) as letztes_datum from uebung.bestellung;"],
      [("rekursive cte", "exec uebung.sp_reset;\nwith n as (\n    select 0 as i\n    union all\n    select i + 1 from n where i < 999\n)\ninsert into uebung.bestellung (kunde_id, datum)\nselect 1, dateadd(day, i, '2026-01-01') from n\noption (maxrecursion 0);\nselect count(*) as anzahl, convert(char(10), min(datum), 23) as erstes_datum, convert(char(10), max(datum), 23) as letztes_datum from uebung.bestellung;")], 3),
]
