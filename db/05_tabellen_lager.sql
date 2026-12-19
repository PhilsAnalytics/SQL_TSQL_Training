-- SQL_TSQL_Training (v0.1) - Schema lager: Kategorien, Lieferanten, Artikel
use speditionsdb;
go

create table lager.artikelkategorien (
    kategorie_id  int identity(1,1) not null,
    parent_id     int               null,      -- Oberkategorie (Hierarchie)
    name          nvarchar(60)      not null,
    constraint pk_artikelkategorien primary key (kategorie_id),
    constraint fk_artikelkategorien_parent foreign key (parent_id) references lager.artikelkategorien (kategorie_id)
);

create table lager.lieferanten (
    lieferant_id       int identity(1,1) not null,
    firma              nvarchar(100)     not null,
    ort                nvarchar(60)      not null,
    land_id            char(2)           not null,
    zahlungsziel_tage  smallint          not null,
    aktiv              bit               not null,
    constraint pk_lieferanten primary key (lieferant_id),
    constraint fk_lieferanten_land foreign key (land_id) references stamm.laender (land_id)
);

create table lager.artikel (
    artikel_id      int identity(1,1) not null,
    artikelnummer   varchar(12)       not null,
    bezeichnung     nvarchar(120)     not null,
    beschreibung    nvarchar(500)     null,
    kategorie_id    int               not null,
    lieferant_id    int               not null,
    gewicht_kg      decimal(8,3)      not null,
    laenge_cm       smallint          not null,
    breite_cm       smallint          not null,
    hoehe_cm        smallint          not null,
    ek_preis        decimal(10,2)     not null,
    vk_preis        decimal(10,2)     not null,
    mwst_satz       decimal(4,1)      not null,
    gefahrgut       bit               not null,
    angelegt_am     date              not null,
    auslaufartikel  bit               not null,
    constraint pk_artikel primary key (artikel_id),
    constraint uq_artikel_artikelnummer unique (artikelnummer),
    constraint fk_artikel_kategorie foreign key (kategorie_id) references lager.artikelkategorien (kategorie_id),
    constraint fk_artikel_lieferant foreign key (lieferant_id) references lager.lieferanten (lieferant_id)
);
go
