-- SQL_TSQL_Training (v0.4) - Schema "uebung": Tabellen zum Schreiben (insert, update, delete, merge)
-- Die Stammdaten der anderen Schemata bleiben unberuehrt. Hier darfst du alles kaputt machen.
-- Zuruecksetzen jederzeit mit:  exec uebung.sp_reset;
use speditionsdb;
go

if schema_id('uebung') is null exec('create schema uebung');
go

drop trigger if exists uebung.trg_bestand_log;
drop table if exists uebung.bestand_log;
drop table if exists uebung.bestellposition;
drop table if exists uebung.bestellung;
drop table if exists uebung.kontakte;
drop table if exists uebung.bestand;
drop table if exists uebung.kunden;
drop table if exists uebung.artikel;
drop table if exists uebung.artikel_backup;
go

-- Kopie von 200 Artikeln und 300 Kunden (zum Aendern und Loeschen)
create table uebung.artikel (
    artikel_id      int            not null primary key,
    artikelnummer   varchar(12)    not null,
    bezeichnung     nvarchar(120)  not null,
    kategorie_id    int            null,
    ek_preis        decimal(10,2)  null,
    vk_preis        decimal(10,2)  null,
    auslaufartikel  bit            not null
);

create table uebung.kunden (
    kunde_id      int            not null primary key,
    kundennummer  varchar(20)    not null,
    firma         nvarchar(200)  not null,
    status        varchar(20)    not null,
    kreditlimit   decimal(12,2)  null,
    email         nvarchar(200)  null
);

-- Bestand mit Check-Constraint (Menge darf nicht negativ sein)
create table uebung.bestand (
    artikel_id  int  not null primary key,
    menge       int  not null,
    constraint ck_bestand_menge check (menge >= 0)
);

-- Leere Tabelle mit Identity, Standardwerten und Pflichtfeld
create table uebung.kontakte (
    kontakt_id   int            not null identity(1,1) primary key,
    name         nvarchar(100)  not null,
    email        nvarchar(200)  null,
    status       varchar(20)    not null constraint df_kontakte_status default 'neu',
    erstellt_am  datetime2      not null constraint df_kontakte_erstellt default sysutcdatetime()
);

-- Kopf und Positionen mit Fremdschluessel
create table uebung.bestellung (
    bestell_id  int   not null identity(1,1) primary key,
    kunde_id    int   not null,
    datum       date  not null constraint df_bestellung_datum default cast(getdate() as date)
);

create table uebung.bestellposition (
    position_id  int  not null identity(1,1) primary key,
    bestell_id   int  not null constraint fk_position_bestellung references uebung.bestellung (bestell_id),
    artikel_id   int  not null,
    menge        int  not null
);

-- Protokolltabelle fuer die Trigger-Aufgabe
create table uebung.bestand_log (
    log_id      int       not null identity(1,1) primary key,
    artikel_id  int       not null,
    menge_alt   int       not null,
    menge_neu   int       not null,
    zeitpunkt   datetime2 not null constraint df_bestand_log_zeit default sysutcdatetime()
);
go

create or alter procedure uebung.sp_reset
as
begin
    set nocount on;
    drop trigger if exists uebung.trg_bestand_log;
    drop table if exists uebung.artikel_backup;

    delete from uebung.bestellposition;
    delete from uebung.bestellung;
    truncate table uebung.kontakte;
    truncate table uebung.bestand_log;
    delete from uebung.bestand;
    delete from uebung.kunden;
    delete from uebung.artikel;
    dbcc checkident ('uebung.bestellung', reseed, 0) with no_infomsgs;
    dbcc checkident ('uebung.bestellposition', reseed, 0) with no_infomsgs;

    insert into uebung.artikel (artikel_id, artikelnummer, bezeichnung, kategorie_id, ek_preis, vk_preis, auslaufartikel)
    select artikel_id, artikelnummer, bezeichnung, kategorie_id, ek_preis, vk_preis, auslaufartikel
    from lager.artikel
    where artikel_id <= 200;

    insert into uebung.kunden (kunde_id, kundennummer, firma, status, kreditlimit, email)
    select kunde_id, kundennummer, firma, status, kreditlimit, email
    from vertrieb.kunden
    where kunde_id <= 300;

    insert into uebung.bestand (artikel_id, menge)
    select artikel_id, (artikel_id % 7) * 10 + 5
    from uebung.artikel
    where artikel_id <= 50;
end;
go

exec uebung.sp_reset;
go

select 'artikel' as tabelle, count(*) as zeilen from uebung.artikel
union all select 'kunden', count(*) from uebung.kunden
union all select 'bestand', count(*) from uebung.bestand
union all select 'kontakte', count(*) from uebung.kontakte;
-- Erwartet: artikel 200, kunden 300, bestand 50, kontakte 0
