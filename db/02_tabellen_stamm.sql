-- SQL_TSQL_Training (v0.1) - Schema stamm: Laender, PLZ, Standorte, Kalender
use speditionsdb;
go

create table stamm.laender (
    land_id  char(2)       not null,
    name     nvarchar(60)  not null,
    constraint pk_laender primary key (land_id)
);

create table stamm.plz_gebiete (
    plz         char(5)       not null,
    ort         nvarchar(60)  not null,
    bundesland  nvarchar(40)  not null,
    region      varchar(10)   not null,
    constraint pk_plz_gebiete primary key (plz)
);

create table stamm.standorte (
    standort_id   int identity(1,1) not null,
    kuerzel       char(3)           not null,
    name          nvarchar(60)      not null,
    typ           varchar(20)       not null,
    strasse       nvarchar(80)      not null,
    plz           char(5)           not null,
    ort           nvarchar(60)      not null,
    eroeffnet_am  date              not null,
    aktiv         bit               not null,
    constraint pk_standorte primary key (standort_id),
    constraint uq_standorte_kuerzel unique (kuerzel),
    constraint fk_standorte_plz foreign key (plz) references stamm.plz_gebiete (plz)
);

create table stamm.kalender (
    datum           date          not null,
    jahr            smallint      not null,
    quartal         tinyint       not null,
    monat           tinyint       not null,
    monatsname      nvarchar(12)  not null,
    kalenderwoche   tinyint       not null,
    wochentag_nr    tinyint       not null,   -- 1 = Montag
    wochentag       nvarchar(12)  not null,
    ist_wochenende  bit           not null,
    ist_feiertag    bit           not null,   -- nur bundesweite Feiertage
    feiertag_name   nvarchar(40)  null,
    constraint pk_kalender primary key (datum)
);
go
