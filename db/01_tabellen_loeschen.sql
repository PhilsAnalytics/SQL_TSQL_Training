-- SQL_TSQL_Training (v0.1) - alle Tabellen loeschen
-- Nur noetig, wenn du die Datenbank neu aufbauen willst. Reihenfolge: Kinder vor Eltern.
use speditionsdb;
go

drop table if exists finanz.zahlungen;
drop table if exists finanz.rechnungen;
drop table if exists logistik.sendungsereignisse;
drop table if exists logistik.packstuecke;
drop table if exists logistik.sendungen;
drop table if exists logistik.touren;
drop table if exists logistik.frachttarife;
drop table if exists vertrieb.auftragspositionen;
drop table if exists vertrieb.auftraege;
drop table if exists vertrieb.kundenadressen;
drop table if exists vertrieb.kunden;
drop table if exists vertrieb.kundengruppen;
drop table if exists vertrieb.branchen;
drop table if exists lager.artikel;
drop table if exists lager.lieferanten;
drop table if exists lager.artikelkategorien;
drop table if exists fuhrpark.fahrzeuge;
drop table if exists fuhrpark.fahrzeugtypen;
drop table if exists personal.mitarbeiter;
drop table if exists personal.abteilungen;
drop table if exists stamm.kalender;
drop table if exists stamm.standorte;
drop table if exists stamm.plz_gebiete;
drop table if exists stamm.laender;
go
