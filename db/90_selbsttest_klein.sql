-- Selbsttest fuer Profil 'klein' (Generator v0.1, Seed 20261219)
-- Vergleicht Zeilenzahlen und Pruefsummen mit den Sollwerten des Generators.
use speditionsdb;
go
set nocount on;
create table #erwartet (tabelle varchar(60) not null, zeilen bigint not null, pk_summe bigint not null, betrag_summe decimal(20,2) not null);
insert into #erwartet values
  ('stamm.laender', 10, 0, 0.00),
  ('stamm.plz_gebiete', 268, 0, 0.00),
  ('stamm.standorte', 6, 21, 0.00),
  ('stamm.kalender', 1826, 0, 0.00),
  ('personal.abteilungen', 8, 36, 0.00),
  ('personal.mitarbeiter', 140, 9870, 516489.00),
  ('fuhrpark.fahrzeugtypen', 4, 10, 0.00),
  ('fuhrpark.fahrzeuge', 24, 300, 3579600.00),
  ('lager.artikelkategorien', 47, 1128, 0.00),
  ('lager.lieferanten', 60, 1830, 0.00),
  ('lager.artikel', 600, 180300, 52372.13),
  ('vertrieb.branchen', 12, 78, 0.00),
  ('vertrieb.kundengruppen', 5, 15, 0.00),
  ('vertrieb.kunden', 1533, 1175811, 34100000.00),
  ('vertrieb.kundenadressen', 3635, 6608430, 0.00),
  ('vertrieb.auftraege', 48002, 1152120003, 0.00),
  ('vertrieb.auftragspositionen', 95637, 2294265826, 8267712.33),
  ('logistik.frachttarife', 84, 3570, 22228.90),
  ('logistik.touren', 6142, 18865153, 0.00),
  ('logistik.sendungen', 47525, 1129336575, 2421723.40),
  ('logistik.packstuecke', 246546, 30392588331, 4896234.38),
  ('logistik.sendungsereignisse', 244921, 29993270581, 0.00),
  ('finanz.rechnungen', 45708, 1044633486, 92425317.13),
  ('finanz.zahlungen', 42551, 905315076, 85118922.94);

with ist as (
  select 'stamm.laender' as tabelle, count_big(*) as zeilen, coalesce(cast(0 as bigint), 0) as pk_summe, coalesce(cast(0 as decimal(20,2)), 0) as betrag_summe from stamm.laender
  union all
  select 'stamm.plz_gebiete' as tabelle, count_big(*) as zeilen, coalesce(cast(0 as bigint), 0) as pk_summe, coalesce(cast(0 as decimal(20,2)), 0) as betrag_summe from stamm.plz_gebiete
  union all
  select 'stamm.standorte' as tabelle, count_big(*) as zeilen, coalesce(sum(cast(standort_id as bigint)), 0) as pk_summe, coalesce(cast(0 as decimal(20,2)), 0) as betrag_summe from stamm.standorte
  union all
  select 'stamm.kalender' as tabelle, count_big(*) as zeilen, coalesce(cast(0 as bigint), 0) as pk_summe, coalesce(cast(0 as decimal(20,2)), 0) as betrag_summe from stamm.kalender
  union all
  select 'personal.abteilungen' as tabelle, count_big(*) as zeilen, coalesce(sum(cast(abteilung_id as bigint)), 0) as pk_summe, coalesce(cast(0 as decimal(20,2)), 0) as betrag_summe from personal.abteilungen
  union all
  select 'personal.mitarbeiter' as tabelle, count_big(*) as zeilen, coalesce(sum(cast(mitarbeiter_id as bigint)), 0) as pk_summe, coalesce(sum(cast(gehalt_brutto as decimal(20,2))), 0) as betrag_summe from personal.mitarbeiter
  union all
  select 'fuhrpark.fahrzeugtypen' as tabelle, count_big(*) as zeilen, coalesce(sum(cast(fahrzeugtyp_id as bigint)), 0) as pk_summe, coalesce(cast(0 as decimal(20,2)), 0) as betrag_summe from fuhrpark.fahrzeugtypen
  union all
  select 'fuhrpark.fahrzeuge' as tabelle, count_big(*) as zeilen, coalesce(sum(cast(fahrzeug_id as bigint)), 0) as pk_summe, coalesce(sum(cast(anschaffungspreis as decimal(20,2))), 0) as betrag_summe from fuhrpark.fahrzeuge
  union all
  select 'lager.artikelkategorien' as tabelle, count_big(*) as zeilen, coalesce(sum(cast(kategorie_id as bigint)), 0) as pk_summe, coalesce(cast(0 as decimal(20,2)), 0) as betrag_summe from lager.artikelkategorien
  union all
  select 'lager.lieferanten' as tabelle, count_big(*) as zeilen, coalesce(sum(cast(lieferant_id as bigint)), 0) as pk_summe, coalesce(cast(0 as decimal(20,2)), 0) as betrag_summe from lager.lieferanten
  union all
  select 'lager.artikel' as tabelle, count_big(*) as zeilen, coalesce(sum(cast(artikel_id as bigint)), 0) as pk_summe, coalesce(sum(cast(vk_preis as decimal(20,2))), 0) as betrag_summe from lager.artikel
  union all
  select 'vertrieb.branchen' as tabelle, count_big(*) as zeilen, coalesce(sum(cast(branche_id as bigint)), 0) as pk_summe, coalesce(cast(0 as decimal(20,2)), 0) as betrag_summe from vertrieb.branchen
  union all
  select 'vertrieb.kundengruppen' as tabelle, count_big(*) as zeilen, coalesce(sum(cast(kundengruppe_id as bigint)), 0) as pk_summe, coalesce(cast(0 as decimal(20,2)), 0) as betrag_summe from vertrieb.kundengruppen
  union all
  select 'vertrieb.kunden' as tabelle, count_big(*) as zeilen, coalesce(sum(cast(kunde_id as bigint)), 0) as pk_summe, coalesce(sum(cast(kreditlimit as decimal(20,2))), 0) as betrag_summe from vertrieb.kunden
  union all
  select 'vertrieb.kundenadressen' as tabelle, count_big(*) as zeilen, coalesce(sum(cast(adresse_id as bigint)), 0) as pk_summe, coalesce(cast(0 as decimal(20,2)), 0) as betrag_summe from vertrieb.kundenadressen
  union all
  select 'vertrieb.auftraege' as tabelle, count_big(*) as zeilen, coalesce(sum(cast(auftrag_id as bigint)), 0) as pk_summe, coalesce(cast(0 as decimal(20,2)), 0) as betrag_summe from vertrieb.auftraege
  union all
  select 'vertrieb.auftragspositionen' as tabelle, count_big(*) as zeilen, coalesce(sum(cast(auftrag_id as bigint)), 0) as pk_summe, coalesce(sum(cast(einzelpreis as decimal(20,2))), 0) as betrag_summe from vertrieb.auftragspositionen
  union all
  select 'logistik.frachttarife' as tabelle, count_big(*) as zeilen, coalesce(sum(cast(tarif_id as bigint)), 0) as pk_summe, coalesce(sum(cast(preis as decimal(20,2))), 0) as betrag_summe from logistik.frachttarife
  union all
  select 'logistik.touren' as tabelle, count_big(*) as zeilen, coalesce(sum(cast(tour_id as bigint)), 0) as pk_summe, coalesce(cast(0 as decimal(20,2)), 0) as betrag_summe from logistik.touren
  union all
  select 'logistik.sendungen' as tabelle, count_big(*) as zeilen, coalesce(sum(cast(sendung_id as bigint)), 0) as pk_summe, coalesce(sum(cast(frachtkosten as decimal(20,2))), 0) as betrag_summe from logistik.sendungen
  union all
  select 'logistik.packstuecke' as tabelle, count_big(*) as zeilen, coalesce(sum(cast(packstueck_id as bigint)), 0) as pk_summe, coalesce(sum(cast(gewicht_kg as decimal(20,2))), 0) as betrag_summe from logistik.packstuecke
  union all
  select 'logistik.sendungsereignisse' as tabelle, count_big(*) as zeilen, coalesce(sum(cast(ereignis_id as bigint)), 0) as pk_summe, coalesce(cast(0 as decimal(20,2)), 0) as betrag_summe from logistik.sendungsereignisse
  union all
  select 'finanz.rechnungen' as tabelle, count_big(*) as zeilen, coalesce(sum(cast(rechnung_id as bigint)), 0) as pk_summe, coalesce(sum(cast(brutto as decimal(20,2))), 0) as betrag_summe from finanz.rechnungen
  union all
  select 'finanz.zahlungen' as tabelle, count_big(*) as zeilen, coalesce(sum(cast(zahlung_id as bigint)), 0) as pk_summe, coalesce(sum(cast(betrag as decimal(20,2))), 0) as betrag_summe from finanz.zahlungen
)
select e.tabelle, e.zeilen as soll_zeilen, i.zeilen as ist_zeilen,
       case when e.zeilen = i.zeilen and e.pk_summe = i.pk_summe and e.betrag_summe = i.betrag_summe
            then 'OK' else 'ABWEICHUNG' end as ergebnis
from #erwartet e
join ist i on i.tabelle = e.tabelle
order by case when e.zeilen = i.zeilen and e.pk_summe = i.pk_summe and e.betrag_summe = i.betrag_summe then 1 else 0 end, e.tabelle;

drop table #erwartet;
