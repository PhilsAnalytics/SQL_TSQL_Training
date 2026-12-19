# Expert (v0.3)
from decimal import Decimal, ROUND_HALF_UP

import pandas as pd

from aufgaben_grund import T

WF = "Fensterfunktionen"
RC = "Rekursive CTEs"
JS = "JSON"
AG = "Auswertungen: Pivot, Rollup, Median"
PR = "T-SQL Programmierung"
PF = "Performance messen"


def E(*a, **k):
    k.setdefault("stufe", 3)
    return T(*a, **k)


def ref_stringagg(con):
    d = pd.read_sql("select distinct lieferart, prioritaet from logistik_sendungen", con)
    d = d.sort_values(["lieferart", "prioritaet"])
    g = d.groupby("lieferart")["prioritaet"].apply(lambda s: ", ".join(str(int(x)) for x in s)).reset_index()
    g.columns = ["lieferart", "prioritaeten"]
    return g


def ref_rollup(con):
    d = pd.read_sql("select cast(strftime('%Y', rechnungsdatum) as integer) as jahr, status, count(*) as anzahl "
                    "from finanz_rechnungen group by 1, 2", con)
    sub = d.groupby("jahr", as_index=False)["anzahl"].sum()
    sub["status"] = None
    tot = pd.DataFrame([{"jahr": None, "status": None, "anzahl": int(d["anzahl"].sum())}])
    out = pd.concat([d, sub[["jahr", "status", "anzahl"]], tot], ignore_index=True)
    return out[["jahr", "status", "anzahl"]]


def ref_median(con):
    d = pd.read_sql("select lieferart, frachtkosten from logistik_sendungen where frachtkosten is not null", con)
    g = d.groupby("lieferart")["frachtkosten"].median().round(2).reset_index()
    g.columns = ["lieferart", "median_fracht"]
    return g


def ref_fn_brutto(con):
    d = pd.read_sql("select artikelnummer, vk_preis, mwst_satz from lager_artikel where artikel_id between 1 and 5 order by artikel_id", con)
    def f(r):
        v = (Decimal(str(r.vk_preis)) * (1 + Decimal(str(r.mwst_satz)) / 100)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return float(v)
    d["brutto"] = d.apply(f, axis=1)
    return d[["artikelnummer", "brutto"]]


def konst(cols, row):
    return lambda con: pd.DataFrame([row], columns=cols)


def ref_tx(con):
    p = float(pd.read_sql("select vk_preis from lager_artikel where artikel_id = 1", con).iloc[0, 0])
    return pd.DataFrame([[round(p * 2, 2), p]], columns=["preis_in_tx", "preis_nach"])


def ref_kunde1(con):
    s = float(pd.read_sql("select coalesce(sum(brutto), 0) from finanz_rechnungen where kunde_id = 1", con).iloc[0, 0])
    return pd.DataFrame([[round(s, 2)]], columns=["summe_brutto"])


AUFGABEN = [
    # ---------------------------------------------------------------- Fensterfunktionen
    E("E01", WF, "Erste Bestellung je Kunde",
      "Zeige fuer die Kunden mit `kunde_id` 1 bis 5 jeweils den ersten Auftrag (kleinstes `auftragsdatum`, bei gleichem Datum die kleinere `auftrag_id`). Ergebnisspalten: `kunde_id`, `auftrag_id`, `auftragsdatum`.",
      ["vertrieb.auftraege"], ["kunde_id", "auftrag_id", "auftragsdatum"],
      "select kunde_id, auftrag_id, auftragsdatum from (select kunde_id, auftrag_id, auftragsdatum, row_number() over (partition by kunde_id order by auftragsdatum, auftrag_id) as rn from vertrieb_auftraege where kunde_id between 1 and 5) where rn = 1",
      ["Du brauchst je Kunde eine Nummerierung der Auftraege.",
       "row_number() over (partition by kunde_id order by auftragsdatum, auftrag_id). Die Nummer kannst du nicht direkt im where verwenden - packe die Abfrage in eine CTE oder Unterabfrage.",
       "with t as (\n    select kunde_id, auftrag_id, auftragsdatum,\n           row_number() over (partition by ___ order by ___, ___) as rn\n    from vertrieb.auftraege\n    where kunde_id between 1 and 5\n)\nselect kunde_id, auftrag_id, auftragsdatum from t where rn = 1;"],
      [("row_number", "with t as (\n    select kunde_id, auftrag_id, auftragsdatum,\n           row_number() over (partition by kunde_id order by auftragsdatum, auftrag_id) as rn\n    from vertrieb.auftraege\n    where kunde_id between 1 and 5\n)\nselect kunde_id, auftrag_id, auftragsdatum from t where rn = 1;")]),
    E("E02", WF, "rank und dense_rank",
      "Rangfolge der Artikel der Kategorie 25 nach `vk_preis` aufsteigend (guenstigste zuerst). Zeige `artikelnummer`, `vk_preis`, `rang` (mit `rank()`) und `dichter_rang` (mit `dense_rank()`), aber nur die Zeilen mit `rang` bis 15.",
      ["lager.artikel"], ["artikelnummer", "vk_preis", "rang", "dichter_rang"],
      "select * from (select artikelnummer, vk_preis, rank() over (order by vk_preis) as rang, dense_rank() over (order by vk_preis) as dichter_rang from lager_artikel where kategorie_id = 25) where rang <= 15",
      ["Bei gleichen Preisen verhalten sich rank und dense_rank unterschiedlich.",
       "rank() laesst nach Gleichstaenden Nummern aus, dense_rank() nicht. Filtere den Rang in einer CTE.",
       "with t as (\n    select artikelnummer, vk_preis,\n           rank() over (order by vk_preis) as rang,\n           dense_rank() over (order by vk_preis) as dichter_rang\n    from lager.artikel\n    where kategorie_id = 25\n)\nselect * from t where rang <= ___;"],
      [("cte", "with t as (\n    select artikelnummer, vk_preis,\n           rank() over (order by vk_preis) as rang,\n           dense_rank() over (order by vk_preis) as dichter_rang\n    from lager.artikel\n    where kategorie_id = 25\n)\nselect * from t where rang <= 15;")]),
    E("E03", WF, "Die drei schwersten je Standort",
      "Zeige je Abgangsstandort (`abgangs_standort_id`) die drei schwersten Sendungen mit `versanddatum` im Jahr 2025 (nur `gewicht_kg` > 0, bei gleichem Gewicht die kleinere `sendung_id`). Ergebnisspalten: `abgangs_standort_id`, `sendung_id`, `gewicht_kg`.",
      ["logistik.sendungen"], ["abgangs_standort_id", "sendung_id", "gewicht_kg"],
      "select abgangs_standort_id, sendung_id, gewicht_kg from (select abgangs_standort_id, sendung_id, gewicht_kg, row_number() over (partition by abgangs_standort_id order by gewicht_kg desc, sendung_id) as rn from logistik_sendungen where versanddatum >= '2025-01-01' and versanddatum < '2026-01-01' and gewicht_kg > 0) where rn <= 3",
      ["Top-N je Gruppe ist der Klassiker fuer row_number().",
       "row_number() over (partition by abgangs_standort_id order by gewicht_kg desc, sendung_id), dann rn <= 3 in der aeusseren Abfrage.",
       "with t as (\n    select abgangs_standort_id, sendung_id, gewicht_kg,\n           row_number() over (partition by ___ order by ___ desc, sendung_id) as rn\n    from logistik.sendungen\n    where versanddatum >= '2025-01-01' and versanddatum < '2026-01-01' and gewicht_kg > 0\n)\nselect abgangs_standort_id, sendung_id, gewicht_kg from t where rn <= 3;"],
      [("row_number", "with t as (\n    select abgangs_standort_id, sendung_id, gewicht_kg,\n           row_number() over (partition by abgangs_standort_id order by gewicht_kg desc, sendung_id) as rn\n    from logistik.sendungen\n    where versanddatum >= '2025-01-01' and versanddatum < '2026-01-01' and gewicht_kg > 0\n)\nselect abgangs_standort_id, sendung_id, gewicht_kg from t where rn <= 3;")]),
    E("E04", WF, "Abstand zur letzten Bestellung (lag)",
      "Zeige alle Auftraege des Kunden 12 mit dem Abstand in Tagen zum vorherigen Auftrag desselben Kunden. Reihenfolge der Auftraege: nach `auftragsdatum`, dann `auftrag_id`. Ergebnisspalten: `auftrag_id`, `auftragsdatum`, `tage_seit_vorher` (beim ersten Auftrag NULL).",
      ["vertrieb.auftraege"], ["auftrag_id", "auftragsdatum", "tage_seit_vorher"],
      "select auftrag_id, auftragsdatum, cast(julianday(auftragsdatum) - julianday(lag(auftragsdatum) over (order by auftragsdatum, auftrag_id)) as integer) as tage_seit_vorher from vertrieb_auftraege where kunde_id = 12",
      ["Du brauchst Zugriff auf die Zeile davor.",
       "lag(auftragsdatum) over (order by auftragsdatum, auftrag_id) liefert das Datum der vorherigen Zeile. datediff(day, vorher, jetzt) berechnet den Abstand.",
       "select auftrag_id, auftragsdatum,\n       datediff(day, lag(auftragsdatum) over (order by ___, ___), auftragsdatum) as tage_seit_vorher\nfrom vertrieb.auftraege\nwhere kunde_id = 12;"],
      [("lag", "select auftrag_id, auftragsdatum,\n       datediff(day, lag(auftragsdatum) over (order by auftragsdatum, auftrag_id), auftragsdatum) as tage_seit_vorher\nfrom vertrieb.auftraege\nwhere kunde_id = 12;")]),
    E("E05", WF, "Zeit zwischen Ereignissen",
      "Zeige die Ereignisse der Sendung 10 in zeitlicher Reihenfolge (`zeitpunkt`, dann `ereignis_id`) mit den Minuten seit dem vorherigen Ereignis. Ergebnisspalten: `ereignistyp`, `zeitpunkt`, `minuten_seit_vorher` (beim ersten Ereignis NULL).",
      ["logistik.sendungsereignisse"], ["ereignistyp", "zeitpunkt", "minuten_seit_vorher"],
      "select ereignistyp, zeitpunkt, cast(round((julianday(zeitpunkt) - julianday(lag(zeitpunkt) over (order by zeitpunkt, ereignis_id))) * 1440) as integer) as minuten_seit_vorher from logistik_sendungsereignisse where sendung_id = 10",
      ["Wie E04, aber mit Datum und Uhrzeit.",
       "datediff(minute, vorher, jetzt) mit lag(zeitpunkt) over (order by zeitpunkt, ereignis_id).",
       "select ereignistyp, zeitpunkt,\n       datediff(___, lag(zeitpunkt) over (order by zeitpunkt, ereignis_id), zeitpunkt) as minuten_seit_vorher\nfrom logistik.sendungsereignisse\nwhere sendung_id = 10;"],
      [("lag", "select ereignistyp, zeitpunkt,\n       datediff(minute, lag(zeitpunkt) over (order by zeitpunkt, ereignis_id), zeitpunkt) as minuten_seit_vorher\nfrom logistik.sendungsereignisse\nwhere sendung_id = 10;")]),
    E("E06", WF, "Kumulierter Umsatz",
      "Berechne je Monat 2025 die Summe `brutto` der Rechnungen und die laufende Summe seit Januar 2025. Ergebnisspalten: `monat` (1 bis 12), `summe_monat`, `summe_kumuliert` (beide ganze Zahlen, gerundet).",
      ["finanz.rechnungen"], ["monat", "summe_monat", "summe_kumuliert"],
      "select monat, round(s, 0) as summe_monat, round(sum(s) over (order by monat), 0) as summe_kumuliert from (select cast(strftime('%m', rechnungsdatum) as integer) as monat, sum(brutto) as s from finanz_rechnungen where rechnungsdatum >= '2025-01-01' and rechnungsdatum < '2026-01-01' group by 1)",
      ["Erst aggregieren, dann ueber die aggregierten Zeilen eine laufende Summe bilden.",
       "sum(s) over (order by monat) - die Fensterfunktion kommt in die aeussere Abfrage ueber die Monatssummen. Gib bei order by mit an: rows between unbounded preceding and current row.",
       "with m as (\n    select month(rechnungsdatum) as monat, sum(brutto) as s\n    from finanz.rechnungen\n    where rechnungsdatum >= '2025-01-01' and rechnungsdatum < '2026-01-01'\n    group by month(rechnungsdatum)\n)\nselect monat, round(s, 0) as summe_monat,\n       round(sum(s) over (order by monat rows between unbounded preceding and current row), 0) as summe_kumuliert\nfrom m;"],
      [("sum over", "with m as (\n    select month(rechnungsdatum) as monat, sum(brutto) as s\n    from finanz.rechnungen\n    where rechnungsdatum >= '2025-01-01' and rechnungsdatum < '2026-01-01'\n    group by month(rechnungsdatum)\n)\nselect monat, round(s, 0) as summe_monat,\n       round(sum(s) over (order by monat rows between unbounded preceding and current row), 0) as summe_kumuliert\nfrom m;")]),
    E("E07", WF, "Gleitender Durchschnitt",
      "Zaehle die Sendungen je Monat 2025 (nach `versanddatum`) und berechne den gleitenden Durchschnitt ueber den aktuellen und die beiden vorherigen Monate (in den ersten Monaten entsprechend weniger Werte). Ergebnisspalten: `monat`, `anzahl`, `gleitender_durchschnitt` (zwei Nachkommastellen).",
      ["logistik.sendungen"], ["monat", "anzahl", "gleitender_durchschnitt"],
      "select monat, n as anzahl, round(avg(1.0 * n) over (order by monat rows between 2 preceding and current row), 2) as gleitender_durchschnitt from (select cast(strftime('%m', versanddatum) as integer) as monat, count(*) as n from logistik_sendungen where versanddatum >= '2025-01-01' and versanddatum < '2026-01-01' group by 1)",
      ["Das Fenster hat eine feste Groesse.",
       "avg(...) over (order by monat rows between 2 preceding and current row). Multipliziere mit 1.0, damit nicht ganzzahlig gerechnet wird.",
       "with m as (select month(versanddatum) as monat, count(*) as n from logistik.sendungen where versanddatum >= '2025-01-01' and versanddatum < '2026-01-01' group by month(versanddatum))\nselect monat, n as anzahl,\n       round(avg(1.0 * n) over (order by monat rows between ___ preceding and current row), 2) as gleitender_durchschnitt\nfrom m;"],
      [("rows between", "with m as (\n    select month(versanddatum) as monat, count(*) as n\n    from logistik.sendungen\n    where versanddatum >= '2025-01-01' and versanddatum < '2026-01-01'\n    group by month(versanddatum)\n)\nselect monat, n as anzahl,\n       round(avg(1.0 * n) over (order by monat rows between 2 preceding and current row), 2) as gleitender_durchschnitt\nfrom m;")]),
    E("E08", WF, "Kunden in Quartile einteilen (ntile)",
      "Teile alle Kunden mit Rechnungen nach der Summe ihrer `brutto`-Betraege in vier gleich grosse Gruppen (ntile, absteigend, bei Gleichstand nach `kunde_id`). Zeige je Gruppe `gruppe` (1 = umsatzstaerkste), `anzahl_kunden` und `kleinste_summe` (ganze Zahl).",
      ["finanz.rechnungen"], ["gruppe", "anzahl_kunden", "kleinste_summe"],
      "select gruppe, count(*) as anzahl_kunden, round(min(s), 0) as kleinste_summe from (select kunde_id, s, ntile(4) over (order by s desc, kunde_id) as gruppe from (select kunde_id, sum(brutto) as s from finanz_rechnungen group by kunde_id)) group by gruppe",
      ["Erst die Summe je Kunde, dann die Gruppen, dann je Gruppe auswerten.",
       "ntile(4) over (order by s desc, kunde_id) vergibt Gruppennummern 1 bis 4. Danach group by gruppe.",
       "with s as (select kunde_id, sum(brutto) as summe from finanz.rechnungen group by kunde_id),\n     g as (select summe, ntile(___) over (order by summe desc, kunde_id) as gruppe from s)\nselect gruppe, count(*) as anzahl_kunden, round(min(summe), 0) as kleinste_summe\nfrom g\ngroup by gruppe;"],
      [("ntile", "with s as (\n    select kunde_id, sum(brutto) as summe from finanz.rechnungen group by kunde_id\n), g as (\n    select summe, ntile(4) over (order by summe desc, kunde_id) as gruppe from s\n)\nselect gruppe, count(*) as anzahl_kunden, round(min(summe), 0) as kleinste_summe\nfrom g\ngroup by gruppe;")]),
    E("E09", WF, "Anteil am Gesamtumsatz",
      "Wie gross ist der Anteil jeder Kundengruppe an der Gesamtsumme aller `brutto`-Betraege? Ergebnisspalten: `gruppe` (Bezeichnung), `summe_brutto` (ganze Zahl), `anteil_prozent` (zwei Nachkommastellen). Die Gesamtsumme soll in derselben Abfrage per Fensterfunktion entstehen.",
      ["finanz.rechnungen", "vertrieb.kunden", "vertrieb.kundengruppen"], ["gruppe", "summe_brutto", "anteil_prozent"],
      "select gruppe, round(s, 0) as summe_brutto, round(100.0 * s / sum(s) over (), 2) as anteil_prozent from (select g.bezeichnung as gruppe, sum(r.brutto) as s from finanz_rechnungen r join vertrieb_kunden k on k.kunde_id = r.kunde_id join vertrieb_kundengruppen g on g.kundengruppe_id = k.kundengruppe_id group by g.bezeichnung)",
      ["Eine Fensterfunktion ohne partition by schaut auf alle Zeilen.",
       "sum(s) over () liefert in jeder Zeile die Gesamtsumme. Es muss vorher aggregiert sein.",
       "with t as (\n    select g.bezeichnung as gruppe, sum(r.brutto) as s\n    from finanz.rechnungen as r\n    inner join vertrieb.kunden as k on k.kunde_id = r.kunde_id\n    inner join vertrieb.kundengruppen as g on g.kundengruppe_id = k.kundengruppe_id\n    group by g.bezeichnung\n)\nselect gruppe, round(s, 0) as summe_brutto, round(100.0 * s / sum(s) over (), 2) as anteil_prozent\nfrom t;"],
      [("sum over ()", "with t as (\n    select g.bezeichnung as gruppe, sum(r.brutto) as s\n    from finanz.rechnungen as r\n    inner join vertrieb.kunden as k on k.kunde_id = r.kunde_id\n    inner join vertrieb.kundengruppen as g on g.kundengruppe_id = k.kundengruppe_id\n    group by g.bezeichnung\n)\nselect gruppe, round(s, 0) as summe_brutto, round(100.0 * s / sum(s) over (), 2) as anteil_prozent\nfrom t;")]),
    E("E10", WF, "Dubletten finden",
      "Je Firmenname (`lower(rtrim(firma))`) soll der Kunde mit der kleinsten `kunde_id` bleiben. Gib die `kunde_id` aller uebrigen Dubletten aus - das waeren die Kandidaten zum Zusammenfuehren. Ergebnisspalte: `kunde_id`.",
      ["vertrieb.kunden"], ["kunde_id"],
      "select kunde_id from (select kunde_id, row_number() over (partition by lower(rtrim(firma)) order by kunde_id) as rn from vertrieb_kunden) where rn > 1",
      ["Nummeriere die Kunden innerhalb gleicher Firmennamen.",
       "row_number() over (partition by lower(rtrim(firma)) order by kunde_id). Alle mit Nummer groesser als 1 sind Dubletten.",
       "with t as (\n    select kunde_id, row_number() over (partition by lower(rtrim(firma)) order by kunde_id) as rn\n    from vertrieb.kunden\n)\nselect kunde_id from t where rn > ___;"],
      [("row_number", "with t as (\n    select kunde_id, row_number() over (partition by lower(rtrim(firma)) order by kunde_id) as rn\n    from vertrieb.kunden\n)\nselect kunde_id from t where rn > 1;")]),
    E("E11", WF, "Vergleich mit dem Vorjahresmonat",
      "Vergleiche den Rechnungsumsatz (`brutto`) jedes Monats 2025 mit dem desselben Monats 2024. Ergebnisspalten: `monat` (1 bis 12), `summe` (ganze Zahl), `vorjahr` (ganze Zahl), `veraenderung_prozent` (zwei Nachkommastellen). Tipp: lag mit Versatz 12 ueber alle Monate 2024 und 2025.",
      ["finanz.rechnungen"], ["monat", "summe", "vorjahr", "veraenderung_prozent"],
      "select cast(substr(ym, 6, 2) as integer) as monat, round(s, 0) as summe, round(v, 0) as vorjahr, round(100.0 * (s - v) / v, 2) as veraenderung_prozent from (select ym, s, lag(s, 12) over (order by ym) as v from (select strftime('%Y-%m', rechnungsdatum) as ym, sum(brutto) as s from finanz_rechnungen where rechnungsdatum >= '2024-01-01' and rechnungsdatum < '2026-01-01' group by 1)) where ym >= '2025-01'",
      ["Das Vorjahr steht genau zwoelf Zeilen weiter oben - vorausgesetzt, es gibt keine Luecken.",
       "Gruppiere nach Jahr und Monat (als Text 'yyyy-mm' sortierbar), lag(s, 12) over (order by ym). Die Einschraenkung auf 2025 muss in der aeusseren Abfrage stehen, sonst fehlen die Vorjahreszeilen.",
       "with m as (\n    select left(convert(char(10), rechnungsdatum, 23), 7) as ym, sum(brutto) as s\n    from finanz.rechnungen\n    where rechnungsdatum >= '2024-01-01' and rechnungsdatum < '2026-01-01'\n    group by left(convert(char(10), rechnungsdatum, 23), 7)\n), l as (\n    select ym, s, lag(s, 12) over (order by ym) as v from m\n)\nselect cast(right(ym, 2) as int) as monat, round(s, 0) as summe, round(v, 0) as vorjahr,\n       round(100.0 * (s - v) / v, 2) as veraenderung_prozent\nfrom l\nwhere ym >= '2025-01';"],
      [("lag 12", "with m as (\n    select left(convert(char(10), rechnungsdatum, 23), 7) as ym, sum(brutto) as s\n    from finanz.rechnungen\n    where rechnungsdatum >= '2024-01-01' and rechnungsdatum < '2026-01-01'\n    group by left(convert(char(10), rechnungsdatum, 23), 7)\n), l as (\n    select ym, s, lag(s, 12) over (order by ym) as v from m\n)\nselect cast(right(ym, 2) as int) as monat, round(s, 0) as summe, round(v, 0) as vorjahr,\n       round(100.0 * (s - v) / v, 2) as veraenderung_prozent\nfrom l\nwhere ym >= '2025-01';")]),
    E("E12", WF, "Cross apply: letzte Touren je Standort",
      "Zeige je Standort (alle Zeilen aus `stamm.standorte`) die zwei juengsten Touren (`datum` absteigend, bei gleichem Datum groessere `tour_id` zuerst). Ergebnisspalten: `standort_id`, `tour_id`, `datum`. Loese es mit `cross apply` und `top (2)`.",
      ["stamm.standorte", "logistik.touren"], ["standort_id", "tour_id", "datum"],
      "select standort_id, tour_id, datum from (select s.standort_id, t.tour_id, t.datum, row_number() over (partition by s.standort_id order by t.datum desc, t.tour_id desc) as rn from stamm_standorte s join logistik_touren t on t.standort_id = s.standort_id) where rn <= 2",
      ["cross apply ruft fuer jede Zeile links eine Abfrage rechts auf, die auf die linke Zeile verweisen darf.",
       "cross apply (select top (2) tour_id, datum from logistik.touren as t where t.standort_id = s.standort_id order by datum desc, tour_id desc) as x.",
       "select s.standort_id, x.tour_id, x.datum\nfrom stamm.standorte as s\ncross apply (\n    select top (2) t.tour_id, t.datum\n    from logistik.touren as t\n    where t.standort_id = s.___\n    order by t.datum desc, t.tour_id desc\n) as x;"],
      [("cross apply", "select s.standort_id, x.tour_id, x.datum\nfrom stamm.standorte as s\ncross apply (\n    select top (2) t.tour_id, t.datum\n    from logistik.touren as t\n    where t.standort_id = s.standort_id\n    order by t.datum desc, t.tour_id desc\n) as x;"),
       ("row_number", "with t as (\n    select s.standort_id, x.tour_id, x.datum,\n           row_number() over (partition by s.standort_id order by x.datum desc, x.tour_id desc) as rn\n    from stamm.standorte as s\n    inner join logistik.touren as x on x.standort_id = s.standort_id\n)\nselect standort_id, tour_id, datum from t where rn <= 2;")]),

    # ---------------------------------------------------------------- Rekursive CTEs
    E("E13", RC, "Kategoriepfade",
      "Gib fuer jede Artikelkategorie den vollstaendigen Pfad aus, Ebenen getrennt durch ` > ` (also zum Beispiel `Eltern > Kind`; oberste Kategorien nur mit ihrem Namen). Ergebnisspalten: `kategorie_id`, `pfad`. Nutze eine rekursive CTE.",
      ["lager.artikelkategorien"], ["kategorie_id", "pfad"],
      "with recursive p(kategorie_id, pfad) as (select kategorie_id, name from lager_artikelkategorien where parent_id is null union all select c.kategorie_id, p.pfad || ' > ' || c.name from lager_artikelkategorien c join p on c.parent_id = p.kategorie_id) select kategorie_id, pfad from p",
      ["Beginne bei den Wurzeln und haenge Ebene fuer Ebene die Kinder an.",
       "Anker: parent_id is null. Rekursiver Teil: join der Kinder an die CTE (c.parent_id = p.kategorie_id) und den Namen anhaengen. In T-SQL heisst es einfach with (ohne recursive).",
       "with p as (\n    select kategorie_id, cast(name as nvarchar(400)) as pfad\n    from lager.artikelkategorien\n    where parent_id is null\n    union all\n    select c.kategorie_id, cast(p.pfad + ' > ' + c.name as nvarchar(400))\n    from lager.artikelkategorien as c\n    inner join p on c.parent_id = p.___\n)\nselect kategorie_id, pfad from p;"],
      [("rekursive cte", "with p as (\n    select kategorie_id, cast(name as nvarchar(400)) as pfad\n    from lager.artikelkategorien\n    where parent_id is null\n    union all\n    select c.kategorie_id, cast(p.pfad + ' > ' + c.name as nvarchar(400))\n    from lager.artikelkategorien as c\n    inner join p on c.parent_id = p.kategorie_id\n)\nselect kategorie_id, pfad from p;")]),
    E("E14", RC, "Vorgesetztenkette",
      "Zeige fuer Mitarbeiter 27 die Kette nach oben bis zur Spitze. Ergebnisspalten: `ebene` (0 fuer Mitarbeiter 27 selbst, dann 1, 2, ...), `mitarbeiter_id`, `nachname`. Sortiere nach `ebene`.",
      ["personal.mitarbeiter"], ["ebene", "mitarbeiter_id", "nachname"],
      "with recursive k(ebene, mitarbeiter_id, vorgesetzter_id, nachname) as (select 0, mitarbeiter_id, vorgesetzter_id, nachname from personal_mitarbeiter where mitarbeiter_id = 27 union all select k.ebene + 1, m.mitarbeiter_id, m.vorgesetzter_id, m.nachname from personal_mitarbeiter m join k on m.mitarbeiter_id = k.vorgesetzter_id) select ebene, mitarbeiter_id, nachname from k order by ebene",
      ["Du gehst Schritt fuer Schritt zum jeweiligen Vorgesetzten.",
       "Anker: Mitarbeiter 27 mit ebene 0. Rekursiv: join auf m.mitarbeiter_id = k.vorgesetzter_id und ebene + 1.",
       "with k as (\n    select 0 as ebene, mitarbeiter_id, vorgesetzter_id, nachname\n    from personal.mitarbeiter where mitarbeiter_id = 27\n    union all\n    select k.ebene + 1, m.mitarbeiter_id, m.vorgesetzter_id, m.nachname\n    from personal.mitarbeiter as m\n    inner join k on m.___ = k.___\n)\nselect ebene, mitarbeiter_id, nachname from k order by ebene;"],
      [("rekursive cte", "with k as (\n    select 0 as ebene, mitarbeiter_id, vorgesetzter_id, nachname\n    from personal.mitarbeiter where mitarbeiter_id = 27\n    union all\n    select k.ebene + 1, m.mitarbeiter_id, m.vorgesetzter_id, m.nachname\n    from personal.mitarbeiter as m\n    inner join k on m.mitarbeiter_id = k.vorgesetzter_id\n)\nselect ebene, mitarbeiter_id, nachname from k order by ebene;")],
      ordered=True),
    E("E15", RC, "Alle Untergebenen",
      "Wie viele Mitarbeiter sind jeder Fuehrungskraft direkt oder indirekt unterstellt? Zeige nur Mitarbeiter mit mindestens einem Untergebenen. Ergebnisspalten: `mitarbeiter_id`, `anzahl_untergebene`.",
      ["personal.mitarbeiter"], ["mitarbeiter_id", "anzahl_untergebene"],
      "with recursive u(chef, mitarbeiter_id) as (select vorgesetzter_id, mitarbeiter_id from personal_mitarbeiter where vorgesetzter_id is not null union all select u.chef, m.mitarbeiter_id from personal_mitarbeiter m join u on m.vorgesetzter_id = u.mitarbeiter_id) select chef as mitarbeiter_id, count(*) as anzahl_untergebene from u group by chef",
      ["Erzeuge Paare aus Chef und Untergebenem ueber alle Ebenen.",
       "Anker: direkte Paare (vorgesetzter_id, mitarbeiter_id). Rekursiv: die Untergebenen der Untergebenen mit demselben Chef. Danach group by chef.",
       "with u as (\n    select vorgesetzter_id as chef, mitarbeiter_id\n    from personal.mitarbeiter where vorgesetzter_id is not null\n    union all\n    select u.chef, m.mitarbeiter_id\n    from personal.mitarbeiter as m\n    inner join u on m.vorgesetzter_id = u.___\n)\nselect chef as mitarbeiter_id, count(*) as anzahl_untergebene from u group by chef;"],
      [("rekursive cte", "with u as (\n    select vorgesetzter_id as chef, mitarbeiter_id\n    from personal.mitarbeiter where vorgesetzter_id is not null\n    union all\n    select u.chef, m.mitarbeiter_id\n    from personal.mitarbeiter as m\n    inner join u on m.vorgesetzter_id = u.mitarbeiter_id\n)\nselect chef as mitarbeiter_id, count(*) as anzahl_untergebene from u group by chef;")]),
    E("E16", RC, "Datumsreihe erzeugen",
      "Erzeuge ohne Hilfstabelle alle Tage vom 2026-12-20 bis einschliesslich 2026-12-31 mit dem Wochentag aus `stamm.kalender`. Ergebnisspalten: `datum`, `wochentag`.",
      ["stamm.kalender"], ["datum", "wochentag"],
      "with recursive d(datum) as (select '2026-12-20' union all select date(datum, '+1 day') from d where datum < '2026-12-31') select d.datum, k.wochentag from d join stamm_kalender k on k.datum = d.datum",
      ["Eine rekursive CTE kann auch Zahlen und Daten erzeugen.",
       "Anker: das Startdatum. Rekursiv: dateadd(day, 1, datum), solange datum < Enddatum.",
       "with d as (\n    select cast('2026-12-20' as date) as datum\n    union all\n    select dateadd(day, 1, datum) from d where datum < '2026-12-31'\n)\nselect d.datum, k.wochentag\nfrom d\ninner join stamm.kalender as k on k.datum = d.datum;"],
      [("rekursive cte", "with d as (\n    select cast('2026-12-20' as date) as datum\n    union all\n    select dateadd(day, 1, datum) from d where datum < '2026-12-31'\n)\nselect d.datum, k.wochentag\nfrom d\ninner join stamm.kalender as k on k.datum = d.datum;")]),

    # ---------------------------------------------------------------- JSON
    E("E17", JS, "Werte aus JSON lesen",
      "In `logistik.sendungen.tracking_json` steht je Sendung ein JSON-Text. Lies fuer die Sendungen mit `sendung_id` 1 bis 10 das Feld `gewicht_kg` aus dem JSON. Ergebnisspalten: `sendungsnummer`, `json_gewicht`.",
      ["logistik.sendungen"], ["sendungsnummer", "json_gewicht"],
      "select sendungsnummer, json_extract(tracking_json, '$.gewicht_kg') as json_gewicht from logistik_sendungen where sendung_id between 1 and 10",
      ["T-SQL hat Funktionen, die einen Wert aus einem JSON-Text holen.",
       "json_value(spalte, '$.feldname') liefert einen Textwert.",
       "select sendungsnummer, json_value(tracking_json, '$.___') as json_gewicht\nfrom logistik.sendungen\nwhere sendung_id between 1 and 10;"],
      [("json_value", "select sendungsnummer, json_value(tracking_json, '$.gewicht_kg') as json_gewicht\nfrom logistik.sendungen\nwhere sendung_id between 1 and 10;")]),
    E("E18", JS, "Sendungen mit Hinweisen",
      "Wie viele Sendungen haben im JSON ein nicht leeres Array `hinweise`? Ergebnis: eine Zeile, Spalte `anzahl`.",
      ["logistik.sendungen"], ["anzahl"],
      "select count(*) as anzahl from logistik_sendungen where json_array_length(tracking_json, '$.hinweise') > 0",
      ["Ein Array hat Elemente - zaehle sie.",
       "openjson(spalte, '$.hinweise') liefert eine Zeile je Element. Mit exists (select 1 from openjson(...)) pruefst du, ob es mindestens eins gibt.",
       "select count(*) as anzahl\nfrom logistik.sendungen as s\nwhere exists (select 1 from openjson(s.tracking_json, '$.___'));"],
      [("exists openjson", "select count(*) as anzahl\nfrom logistik.sendungen as s\nwhere exists (select 1 from openjson(s.tracking_json, '$.hinweise'));"),
       ("json_query", "select count(*) as anzahl\nfrom logistik.sendungen\nwhere json_query(tracking_json, '$.hinweise') <> '[]';")]),
    E("E19", JS, "Stationen je Sendung",
      "Das Array `stationen` im JSON hat je Sendung eine unterschiedliche Anzahl Eintraege. Zeige die Verteilung: `anzahl_stationen` und `anzahl_sendungen`.",
      ["logistik.sendungen"], ["anzahl_stationen", "anzahl_sendungen"],
      "select json_array_length(tracking_json, '$.stationen') as anzahl_stationen, count(*) as anzahl_sendungen from logistik_sendungen group by 1",
      ["Zaehle je Sendung die Array-Elemente, dann gruppiere.",
       "(select count(*) from openjson(tracking_json, '$.stationen')) als Teilabfrage, dann group by darauf - am einfachsten in einer CTE.",
       "with t as (\n    select (select count(*) from openjson(s.tracking_json, '$.stationen')) as n\n    from logistik.sendungen as s\n)\nselect n as anzahl_stationen, count(*) as anzahl_sendungen from t group by n;"],
      [("openjson", "with t as (\n    select (select count(*) from openjson(s.tracking_json, '$.stationen')) as n\n    from logistik.sendungen as s\n)\nselect n as anzahl_stationen, count(*) as anzahl_sendungen from t group by n;")]),
    E("E20", JS, "JSON in Zeilen zerlegen",
      "Zerlege das Array `stationen` der Sendungen 1 bis 5 in einzelne Zeilen. Ergebnisspalten: `sendungsnummer`, `typ`, `ts` (jeweils der Textwert aus dem JSON).",
      ["logistik.sendungen"], ["sendungsnummer", "typ", "ts"],
      "select s.sendungsnummer, json_extract(j.value, '$.typ') as typ, json_extract(j.value, '$.ts') as ts from logistik_sendungen s, json_each(s.tracking_json, '$.stationen') j where s.sendung_id between 1 and 5",
      ["Aus einem Array soll eine Tabelle werden.",
       "cross apply openjson(spalte, '$.stationen') with (typ nvarchar(50) '$.typ', ts nvarchar(30) '$.ts') - die with-Klausel legt Spalten und Pfade fest.",
       "select s.sendungsnummer, j.typ, j.ts\nfrom logistik.sendungen as s\ncross apply openjson(s.tracking_json, '$.stationen')\n    with (typ nvarchar(50) '$.typ', ts nvarchar(30) '$.ts') as j\nwhere s.sendung_id between 1 and 5;"],
      [("openjson with", "select s.sendungsnummer, j.typ, j.ts\nfrom logistik.sendungen as s\ncross apply openjson(s.tracking_json, '$.stationen')\n    with (typ nvarchar(50) '$.typ', ts nvarchar(30) '$.ts') as j\nwhere s.sendung_id between 1 and 5;")]),

    # ---------------------------------------------------------------- Pivot, Rollup, Median
    E("E21", AG, "Pivot per bedingter Aggregation",
      "Zaehle je Monat 2025 (nach `versanddatum`) die Sendungen getrennt nach Lieferart in drei Spalten. Ergebnisspalten: `monat`, `express`, `standard`, `same_day`. Lieferarten: `Express`, `Standard`, `Same-Day`.",
      ["logistik.sendungen"], ["monat", "express", "standard", "same_day"],
      "select cast(strftime('%m', versanddatum) as integer) as monat, sum(case when lieferart = 'Express' then 1 else 0 end) as express, sum(case when lieferart = 'Standard' then 1 else 0 end) as standard, sum(case when lieferart = 'Same-Day' then 1 else 0 end) as same_day from logistik_sendungen where versanddatum >= '2025-01-01' and versanddatum < '2026-01-01' group by 1",
      ["Aus Zeilenwerten werden Spalten.",
       "sum(case when lieferart = '...' then 1 else 0 end) je Spalte. Alternativ der pivot-Operator von T-SQL.",
       "select month(versanddatum) as monat,\n       sum(case when lieferart = 'Express' then 1 else 0 end) as express,\n       sum(case when lieferart = '___' then 1 else 0 end) as standard,\n       sum(case when lieferart = '___' then 1 else 0 end) as same_day\nfrom logistik.sendungen\nwhere versanddatum >= '2025-01-01' and versanddatum < '2026-01-01'\ngroup by month(versanddatum);"],
      [("bedingte Aggregation", "select month(versanddatum) as monat,\n       sum(case when lieferart = 'Express' then 1 else 0 end) as express,\n       sum(case when lieferart = 'Standard' then 1 else 0 end) as standard,\n       sum(case when lieferart = 'Same-Day' then 1 else 0 end) as same_day\nfrom logistik.sendungen\nwhere versanddatum >= '2025-01-01' and versanddatum < '2026-01-01'\ngroup by month(versanddatum);"),
       ("pivot", "select monat, [Express] as express, [Standard] as standard, [Same-Day] as same_day\nfrom (select month(versanddatum) as monat, lieferart from logistik.sendungen\n      where versanddatum >= '2025-01-01' and versanddatum < '2026-01-01') as q\npivot (count(lieferart) for lieferart in ([Express], [Standard], [Same-Day])) as p;")]),
    E("E22", AG, "Zwischensummen mit rollup",
      "Zaehle die Rechnungen je Jahr (`rechnungsdatum`) und `status`, dazu je Jahr eine Zwischensumme und eine Gesamtsumme. Ergebnisspalten: `jahr`, `status`, `anzahl`. Die Zwischensummenzeilen haben NULL im Status, die Gesamtzeile NULL in Jahr und Status. Nutze `group by rollup`.",
      ["finanz.rechnungen"], ["jahr", "status", "anzahl"],
      ref_rollup,
      ["Eine Abfrage statt mehrerer union-Abfragen.",
       "group by rollup(jahr, status) erzeugt Detailzeilen, Zwischensummen je Jahr und eine Gesamtzeile.",
       "select year(rechnungsdatum) as jahr, status, count(*) as anzahl\nfrom finanz.rechnungen\ngroup by rollup(year(rechnungsdatum), ___);"],
      [("rollup", "select year(rechnungsdatum) as jahr, status, count(*) as anzahl\nfrom finanz.rechnungen\ngroup by rollup(year(rechnungsdatum), status);")]),
    E("E23", AG, "Median der Frachtkosten",
      "Berechne den Median der `frachtkosten` je Lieferart, gerundet auf zwei Nachkommastellen. Ergebnisspalten: `lieferart`, `median_fracht`. Tipp: `percentile_cont(0.5) within group (order by ...) over (partition by ...)`.",
      ["logistik.sendungen"], ["lieferart", "median_fracht"],
      ref_median,
      ["Der Median ist das 50-Prozent-Quantil.",
       "percentile_cont ist in T-SQL nur als Fensterfunktion verfuegbar, also mit over (partition by lieferart). Danach distinct.",
       "select distinct lieferart,\n       round(percentile_cont(0.5) within group (order by frachtkosten) over (partition by lieferart), 2) as median_fracht\nfrom logistik.sendungen;"],
      [("percentile_cont", "select distinct lieferart,\n       round(percentile_cont(0.5) within group (order by frachtkosten) over (partition by lieferart), 2) as median_fracht\nfrom logistik.sendungen;")]),
    E("E24", AG, "Werte zu Text verketten",
      "Welche Prioritaeten kommen je Lieferart bei den Sendungen vor? Gib sie aufsteigend sortiert als kommagetrennten Text aus, zum Beispiel `1, 2, 3`. Ergebnisspalten: `lieferart`, `prioritaeten`. Nutze `string_agg`.",
      ["logistik.sendungen"], ["lieferart", "prioritaeten"],
      ref_stringagg,
      ["Erst die Kombinationen ohne Doppelte, dann zusammenfassen.",
       "string_agg(cast(prioritaet as varchar(5)), ', ') within group (order by prioritaet), vorher in einer Unterabfrage distinct.",
       "select lieferart, string_agg(cast(prioritaet as varchar(5)), ', ') within group (order by prioritaet) as prioritaeten\nfrom (select distinct lieferart, prioritaet from logistik.sendungen) as t\ngroup by lieferart;"],
      [("string_agg", "select lieferart, string_agg(cast(prioritaet as varchar(5)), ', ') within group (order by prioritaet) as prioritaeten\nfrom (select distinct lieferart, prioritaet from logistik.sendungen) as t\ngroup by lieferart;")]),

    # ---------------------------------------------------------------- T-SQL Programmierung
    E("E25", PR, "Variablen und if",
      "Schreibe ein T-SQL-Skript mit einer Variable `@grenze` (Wert 100). Zaehle die Artikel mit `vk_preis` groesser als `@grenze`. Ergebnis: eine Zeile, Spalte `anzahl`. Kopiere das Ergebnis des letzten `select`.",
      ["lager.artikel"], ["anzahl"],
      "select count(*) as anzahl from lager_artikel where vk_preis > 100",
      ["Variablen beginnen mit @ und werden mit declare angelegt.",
       "declare @grenze decimal(10,2) = 100; danach select count(*) ... where vk_preis > @grenze.",
       "declare @grenze decimal(10,2) = 100;\nselect count(*) as anzahl from lager.artikel where vk_preis > @___;"],
      [("variable", "declare @grenze decimal(10,2) = 100;\nselect count(*) as anzahl from lager.artikel where vk_preis > @grenze;")]),
    E("E26", PR, "while-Schleife: Fibonacci",
      "Berechne mit einer `while`-Schleife die 30. Fibonacci-Zahl (die ersten beiden sind 1 und 1). Gib sie in einer Zeile mit der Spalte `ergebnis` aus.",
      [], ["ergebnis"],
      konst(["ergebnis"], [832040]),
      ["Du brauchst zwei Variablen fuer die letzten beiden Zahlen und einen Zaehler.",
       "Schleife: solange @i < 30: @n = @a + @b; @a = @b; @b = @n; @i += 1. Starte mit @a = 1, @b = 1, @i = 2.",
       "declare @a bigint = 1, @b bigint = 1, @n bigint, @i int = 2;\nwhile @i < ___\nbegin\n    set @n = @a + @b;\n    set @a = @b;\n    set @b = @n;\n    set @i += 1;\nend;\nselect @b as ergebnis;"],
      [("while", "declare @a bigint = 1, @b bigint = 1, @n bigint, @i int = 2;\nwhile @i < 30\nbegin\n    set @n = @a + @b;\n    set @a = @b;\n    set @b = @n;\n    set @i += 1;\nend;\nselect @b as ergebnis;")]),
    E("E27", PR, "Fakultaet mit Schleife",
      "Berechne 12! (Fakultaet von 12) in einer Schleife mit dem passenden Datentyp. Ausgabe: eine Zeile, Spalte `ergebnis`.",
      [], ["ergebnis"],
      konst(["ergebnis"], [479001600]),
      ["12! passt gerade noch in int, 13! nicht mehr. bigint ist trotzdem die sichere Wahl.",
       "Zaehler @i von 2 bis 12, @f = @f * @i.",
       "declare @f bigint = 1, @i int = 2;\nwhile @i <= ___\nbegin\n    set @f = @f * @i;\n    set @i += 1;\nend;\nselect @f as ergebnis;"],
      [("while", "declare @f bigint = 1, @i int = 2;\nwhile @i <= 12\nbegin\n    set @f = @f * @i;\n    set @i += 1;\nend;\nselect @f as ergebnis;")]),
    E("E28", PR, "Temporaere Tabelle",
      "Lege eine temporaere Tabelle `#umsatz` mit `kunde_id` und `summe` an und fuelle sie mit der Summe der `brutto`-Betraege je Kunde. Zaehle dann die Kunden mit `summe` ueber 500000. Ergebnis: eine Zeile, Spalte `anzahl`.",
      ["finanz.rechnungen"], ["anzahl"],
      "select count(*) as anzahl from (select kunde_id, sum(brutto) as s from finanz_rechnungen group by kunde_id) where s > 500000",
      ["Temporaere Tabellen beginnen mit # und verschwinden mit der Sitzung.",
       "select kunde_id, sum(brutto) as summe into #umsatz from finanz.rechnungen group by kunde_id; danach normal abfragen.",
       "select kunde_id, sum(brutto) as summe\ninto #umsatz\nfrom finanz.rechnungen\ngroup by kunde_id;\n\nselect count(*) as anzahl from #umsatz where summe > ___;\n\ndrop table #umsatz;"],
      [("select into", "select kunde_id, sum(brutto) as summe\ninto #umsatz\nfrom finanz.rechnungen\ngroup by kunde_id;\n\nselect count(*) as anzahl from #umsatz where summe > 500000;\n\ndrop table #umsatz;")]),
    E("E29", PR, "Skalare Funktion",
      "Lege die Funktion `dbo.fn_brutto(@netto decimal(12,2), @satz decimal(5,2))` an. Sie liefert `round(@netto * (1 + @satz / 100), 2)` als `decimal(12,2)`. Rufe sie fuer die Artikel 1 bis 5 mit `vk_preis` und `mwst_satz` auf. Ergebnisspalten: `artikelnummer`, `brutto`. Raeume danach auf: `drop function dbo.fn_brutto;`.",
      ["lager.artikel"], ["artikelnummer", "brutto"],
      ref_fn_brutto,
      ["Eine Funktion muss in einem eigenen Batch angelegt werden - trenne mit go.",
       "create function dbo.fn_brutto(...) returns decimal(12,2) as begin return round(...); end. Danach select dbo.fn_brutto(vk_preis, mwst_satz) ...",
       "create function dbo.fn_brutto(@netto decimal(12,2), @satz decimal(5,2))\nreturns decimal(12,2)\nas\nbegin\n    return round(@netto * (1 + @satz / 100), 2);\nend;\ngo\nselect artikelnummer, dbo.fn_brutto(vk_preis, mwst_satz) as brutto\nfrom lager.artikel where artikel_id between 1 and 5;\ngo\ndrop function dbo.fn_brutto;"],
      [("function", "create function dbo.fn_brutto(@netto decimal(12,2), @satz decimal(5,2))\nreturns decimal(12,2)\nas\nbegin\n    return round(@netto * (1 + @satz / 100), 2);\nend;\ngo\nselect artikelnummer, dbo.fn_brutto(vk_preis, mwst_satz) as brutto\nfrom lager.artikel where artikel_id between 1 and 5;\ngo\ndrop function dbo.fn_brutto;")]),
    E("E30", PR, "Gespeicherte Prozedur",
      "Lege die Prozedur `dbo.sp_kundenumsatz @kunde_id int` an. Sie liefert die Summe der `brutto`-Betraege des Kunden als `summe_brutto` (0, wenn es keine Rechnung gibt). Rufe sie mit `exec dbo.sp_kundenumsatz @kunde_id = 1;` auf, runde das Ergebnis auf zwei Nachkommastellen. Raeume danach auf: `drop procedure dbo.sp_kundenumsatz;`.",
      ["finanz.rechnungen"], ["summe_brutto"],
      ref_kunde1,
      ["Eine Prozedur ist eine gespeicherte Abfrage mit Parametern.",
       "create procedure dbo.sp_kundenumsatz @kunde_id int as select round(coalesce(sum(brutto), 0), 2) as summe_brutto from finanz.rechnungen where kunde_id = @kunde_id; Das create muss das erste Statement im Batch sein.",
       "create procedure dbo.sp_kundenumsatz @kunde_id int\nas\nbegin\n    select round(coalesce(sum(brutto), 0), 2) as summe_brutto\n    from finanz.rechnungen\n    where kunde_id = @___;\nend;\ngo\nexec dbo.sp_kundenumsatz @kunde_id = 1;\ngo\ndrop procedure dbo.sp_kundenumsatz;"],
      [("procedure", "create procedure dbo.sp_kundenumsatz @kunde_id int\nas\nbegin\n    select round(coalesce(sum(brutto), 0), 2) as summe_brutto\n    from finanz.rechnungen\n    where kunde_id = @kunde_id;\nend;\ngo\nexec dbo.sp_kundenumsatz @kunde_id = 1;\ngo\ndrop procedure dbo.sp_kundenumsatz;")]),
    E("E31", PR, "Fehler abfangen mit try/catch",
      "Provoziere in einem `begin try`-Block absichtlich eine Division durch null (`select 1 / 0`). Gib im `catch`-Block die Fehlernummer mit `error_number()` aus. Ergebnis: eine Zeile, Spalte `fehlernummer`.",
      [], ["fehlernummer"],
      konst(["fehlernummer"], [8134]),
      ["Fehler laufen im try-Block in den catch-Block.",
       "begin try ... end try begin catch ... end catch. Im catch stehen error_number(), error_message() und weitere Funktionen zur Verfuegung.",
       "begin try\n    select 1 / 0 as x;\nend try\nbegin catch\n    select error_number() as ___;\nend catch;"],
      [("try catch", "begin try\n    select 1 / 0 as x;\nend try\nbegin catch\n    select error_number() as fehlernummer;\nend catch;")]),
    E("E32", PR, "Transaktion mit Rollback",
      "Starte eine Transaktion, verdopple den `vk_preis` des Artikels 1 per `update`, merke dir den Preis in der Variable `@in_tx`, mache die Transaktion mit `rollback` rueckgaengig und lies dann den Preis erneut aus. "
      "Ausgabe in einer Zeile: `preis_in_tx` (Wert in der Transaktion) und `preis_nach` (Wert nach dem Rollback).",
      ["lager.artikel"], ["preis_in_tx", "preis_nach"],
      ref_tx,
      ["Mit rollback wird alles seit begin transaction verworfen.",
       "begin transaction; update ...; select @in_tx = vk_preis ...; rollback; dann select @in_tx as preis_in_tx, (select vk_preis ...) as preis_nach. Variablen ueberleben den rollback.",
       "declare @in_tx decimal(12,2);\nbegin transaction;\n    update lager.artikel set vk_preis = vk_preis * 2 where artikel_id = 1;\n    select @in_tx = vk_preis from lager.artikel where artikel_id = 1;\nrollback transaction;\nselect @in_tx as preis_in_tx, (select vk_preis from lager.artikel where artikel_id = 1) as preis_nach;"],
      [("rollback", "declare @in_tx decimal(12,2);\nbegin transaction;\n    update lager.artikel set vk_preis = vk_preis * 2 where artikel_id = 1;\n    select @in_tx = vk_preis from lager.artikel where artikel_id = 1;\nrollback transaction;\nselect @in_tx as preis_in_tx,\n       (select vk_preis from lager.artikel where artikel_id = 1) as preis_nach;")]),
    E("E33", PR, "Dynamisches SQL mit Parameter",
      "Fuehre mit `sp_executesql` eine dynamisch zusammengesetzte Abfrage aus, die die Sendungen der Lieferart zaehlt, die du in der Variable `@art` uebergibst (Wert `Express`). Ergebnis: eine Zeile, Spalte `anzahl`. Verwende einen echten Parameter statt den Wert in den Text zu kleben (Schutz vor SQL-Injection).",
      ["logistik.sendungen"], ["anzahl"],
      "select count(*) as anzahl from logistik_sendungen where lieferart = 'Express'",
      ["Der Abfragetext steht in einer nvarchar-Variable.",
       "exec sp_executesql @sql, N'@art nvarchar(30)', @art = @art. Im Text steht where lieferart = @art.",
       "declare @art nvarchar(30) = N'Express';\ndeclare @sql nvarchar(max) = N'select count(*) as anzahl from logistik.sendungen where lieferart = @art';\nexec sp_executesql @sql, N'@art nvarchar(30)', @art = @art;"],
      [("sp_executesql", "declare @art nvarchar(30) = N'Express';\ndeclare @sql nvarchar(max) = N'select count(*) as anzahl from logistik.sendungen where lieferart = @art';\nexec sp_executesql @sql, N'@art nvarchar(30)', @art = @art;")]),
    E("E34", PR, "Cursor",
      "Gehe mit einem Cursor ueber alle Standorte (`stamm.standorte`) und addiere die Laenge jedes Standortnamens (`len(name)`) in einer Variable. Gib die Summe aus. Ergebnis: eine Zeile, Spalte `gesamtlaenge`. (Mit `sum(len(name))` waere es eine Zeile - hier geht es um die Cursor-Technik.)",
      ["stamm.standorte"], ["gesamtlaenge"],
      "select sum(length(name)) as gesamtlaenge from stamm_standorte",
      ["Ein Cursor liest eine Ergebnismenge Zeile fuer Zeile.",
       "declare c cursor for select name from ...; open c; fetch next from c into @name; while @@fetch_status = 0 begin ...; fetch next ... end; close c; deallocate c;",
       "declare @name nvarchar(100), @summe int = 0;\ndeclare c cursor for select name from stamm.standorte;\nopen c;\nfetch next from c into @name;\nwhile @@fetch_status = 0\nbegin\n    set @summe += len(@name);\n    fetch next from c into @name;\nend;\nclose c;\ndeallocate c;\nselect @summe as gesamtlaenge;"],
      [("cursor", "declare @name nvarchar(100), @summe int = 0;\ndeclare c cursor for select name from stamm.standorte;\nopen c;\nfetch next from c into @name;\nwhile @@fetch_status = 0\nbegin\n    set @summe += len(@name);\n    fetch next from c into @name;\nend;\nclose c;\ndeallocate c;\nselect @summe as gesamtlaenge;"),
       ("set-basiert", "select sum(len(name)) as gesamtlaenge from stamm.standorte;")]),

    # ---------------------------------------------------------------- Performance (Messaufgaben)
    E("E35", PF, "Messung: Full Scan",
      "Schalte mit `set statistics io on;` die I/O-Statistik ein, fuehre `select * from logistik.sendungen;` aus und lies im Reiter Meldungen den Wert `logical reads` fuer die Tabelle `sendungen` ab. Gib die Zahl ein.",
      ["logistik.sendungen"], ["logical_reads"],
      None,
      ["Die Zahl steht im Reiter Meldungen, nicht im Ergebnis.",
       "Suche die Zeile: Table 'sendungen'. Scan count 1, logical reads ... Die Zahl hinter logical reads ist gesucht (nicht physical reads, nicht lob logical reads).",
       "set statistics io on;\nselect * from logistik.sendungen;\nset statistics io off;"],
      [("Messung", "set statistics io on;\nselect * from logistik.sendungen;\nset statistics io off;")],
      kind="zahl", zahl_min=6000, zahl_max=6150),
    E("E36", PF, "Messung: Weniger Spalten, gleiche Seiten",
      "Messe dasselbe mit `select sendung_id, versanddatum, status from logistik.sendungen;` und gib die logical reads ein. Vergleiche mit E35: Weniger Spalten fuehren ohne passenden Index zum selben Ergebnis, weil der Server trotzdem alle Seiten der Tabelle liest.",
      ["logistik.sendungen"], ["logical_reads"],
      None,
      ["Schalte zuerst set statistics io on; ein.",
       "Erwarte etwa denselben Wert wie bei E35 - eine Tabelle ohne passenden Index wird komplett gelesen.",
       "set statistics io on;\nselect sendung_id, versanddatum, status from logistik.sendungen;\nset statistics io off;"],
      [("Messung", "set statistics io on;\nselect sendung_id, versanddatum, status from logistik.sendungen;\nset statistics io off;")],
      kind="zahl", zahl_min=6000, zahl_max=6150),
    E("E37", PF, "Messung: mit passendem Index",
      "Lege einen nicht gruppierten Index an: `create nonclustered index ix_test_versand on logistik.sendungen (versanddatum, status);`. Messe dann `select versanddatum, status from logistik.sendungen;` und gib die logical reads ein. "
      "Raeume danach auf: `drop index ix_test_versand on logistik.sendungen;`. Beachte: Ohne `order by` kann sich die Zeilenreihenfolge durch den Index aendern.",
      ["logistik.sendungen"], ["logical_reads"],
      None,
      ["Der Index enthaelt nur die beiden Spalten und ist deshalb viel kleiner als die Tabelle.",
       "Der Server liest jetzt den Index statt der Tabelle (covering index). Erwarte einen dreistelligen Wert.",
       "create nonclustered index ix_test_versand on logistik.sendungen (versanddatum, status);\nset statistics io on;\nselect versanddatum, status from logistik.sendungen;\nset statistics io off;\ndrop index ix_test_versand on logistik.sendungen;"],
      [("Index", "create nonclustered index ix_test_versand on logistik.sendungen (versanddatum, status);\ngo\nset statistics io on;\nselect versanddatum, status from logistik.sendungen;\nset statistics io off;\ngo\ndrop index ix_test_versand on logistik.sendungen;")],
      kind="zahl", zahl_min=100, zahl_max=400),
    E("E38", PF, "Messung: Index Seek",
      "Lege den Index aus E37 wieder an und messe `select count(*) from logistik.sendungen where versanddatum = '2025-03-03';`. Gib die logical reads ein und raeume den Index danach wieder auf. Ein Seek liest nur wenige Seiten statt des ganzen Index.",
      ["logistik.sendungen"], ["logical_reads"],
      None,
      ["Eine Gleichheitsabfrage auf die erste Indexspalte nutzt einen Seek.",
       "Erwarte einen einstelligen bis niedrigen zweistelligen Wert. Pruefe zur Kontrolle den Ausfuehrungsplan (Strg+M): Index Seek statt Index Scan.",
       "create nonclustered index ix_test_versand on logistik.sendungen (versanddatum, status);\nset statistics io on;\nselect count(*) from logistik.sendungen where versanddatum = '2025-03-03';\nset statistics io off;\ndrop index ix_test_versand on logistik.sendungen;"],
      [("Index Seek", "create nonclustered index ix_test_versand on logistik.sendungen (versanddatum, status);\ngo\nset statistics io on;\nselect count(*) from logistik.sendungen where versanddatum = '2025-03-03';\nset statistics io off;\ngo\ndrop index ix_test_versand on logistik.sendungen;")],
      kind="zahl", zahl_min=1, zahl_max=30),
]
