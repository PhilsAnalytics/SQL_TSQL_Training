-- SQL_TSQL_Training (v0.1) - Schema logistik: Tarife, Touren, Sendungen, Packstuecke, Ereignisse
use speditionsdb;
go

create table logistik.frachttarife (
    tarif_id         int identity(1,1) not null,
    zone             tinyint           not null,
    gewicht_von_kg   decimal(9,2)      not null,   -- einschliesslich
    gewicht_bis_kg   decimal(9,2)      not null,   -- ausschliesslich
    preis            decimal(10,2)     not null,
    gueltig_ab       date              not null,
    gueltig_bis      date              not null,   -- 9999-12-31 = unbegrenzt
    constraint pk_frachttarife primary key (tarif_id)
);

create table logistik.touren (
    tour_id        int identity(1,1) not null,
    tourennummer   varchar(16)       not null,
    standort_id    int               not null,
    fahrer_id      int               not null,
    fahrzeug_id    int               not null,
    datum          date              not null,
    abfahrt        datetime2(0)      not null,
    rueckkehr      datetime2(0)      null,
    km_gefahren    decimal(7,1)      null,
    status         varchar(15)       not null,
    constraint pk_touren primary key (tour_id),
    constraint uq_touren_tourennummer unique (tourennummer),
    constraint fk_touren_standort foreign key (standort_id) references stamm.standorte (standort_id),
    constraint fk_touren_fahrer foreign key (fahrer_id) references personal.mitarbeiter (mitarbeiter_id),
    constraint fk_touren_fahrzeug foreign key (fahrzeug_id) references fuhrpark.fahrzeuge (fahrzeug_id),
    constraint ck_touren_status check (status in ('geplant', 'abgeschlossen'))
);

create table logistik.sendungen (
    sendung_id           int identity(1,1) not null,
    sendungsnummer       varchar(16)       not null,
    auftrag_id           int               not null,
    abgangs_standort_id  int               not null,
    lieferadresse_id     int               not null,
    tour_id              int               null,
    versanddatum         date              not null,
    soll_lieferdatum     date              not null,
    ist_lieferdatum      date              null,
    status               varchar(30)       not null,
    prioritaet           tinyint           not null,
    gewicht_kg           decimal(10,2)     null,
    volumen_m3           decimal(8,3)      null,
    anzahl_packstuecke   smallint          not null,
    frachtkosten         decimal(10,2)     not null,
    zuschlag_betrag      decimal(10,2)     not null,
    nachnahme_betrag     decimal(12,2)     null,
    versicherungswert    decimal(12,2)     null,
    waehrung             char(3)           not null constraint df_sendungen_waehrung default 'EUR',
    lieferart            varchar(15)       not null,
    incoterm             varchar(5)        null,
    gefahrgut            bit               not null,
    referenz_kunde       varchar(30)       null,
    lieferhinweis        nvarchar(500)     null,
    tracking_json        nvarchar(max)     null,
    empfaenger_name      nvarchar(80)      null,
    zustellnachweis_ref  varchar(40)       null,
    sachbearbeiter_id    int               null,
    quelle               varchar(10)       not null,
    angelegt_am          datetime2(0)      not null,
    geaendert_am         datetime2(0)      not null,
    constraint pk_sendungen primary key (sendung_id),
    constraint uq_sendungen_sendungsnummer unique (sendungsnummer),
    constraint fk_sendungen_auftrag foreign key (auftrag_id) references vertrieb.auftraege (auftrag_id),
    constraint fk_sendungen_standort foreign key (abgangs_standort_id) references stamm.standorte (standort_id),
    constraint fk_sendungen_adresse foreign key (lieferadresse_id) references vertrieb.kundenadressen (adresse_id),
    constraint fk_sendungen_tour foreign key (tour_id) references logistik.touren (tour_id),
    constraint fk_sendungen_sachbearbeiter foreign key (sachbearbeiter_id) references personal.mitarbeiter (mitarbeiter_id),
    constraint ck_sendungen_json check (tracking_json is null or isjson(tracking_json) = 1)
);

create table logistik.packstuecke (
    packstueck_id  int identity(1,1) not null,
    sendung_id     int               not null,
    laufnummer     smallint          not null,
    packstueckart  varchar(15)       not null,
    gewicht_kg     decimal(8,2)      not null,
    laenge_cm      smallint          not null,
    breite_cm      smallint          not null,
    hoehe_cm       smallint          not null,
    sscc           varchar(18)       not null,
    constraint pk_packstuecke primary key (packstueck_id),
    constraint uq_packstuecke_sscc unique (sscc),
    constraint fk_packstuecke_sendung foreign key (sendung_id) references logistik.sendungen (sendung_id)
);

create table logistik.sendungsereignisse (
    ereignis_id    bigint identity(1,1) not null,
    sendung_id     int                  not null,
    zeitpunkt      datetime2(0)         not null,
    ereignistyp    varchar(30)          not null,
    standort_id    int                  null,
    mitarbeiter_id int                  null,
    bemerkung      nvarchar(200)        null,
    constraint pk_sendungsereignisse primary key (ereignis_id),
    constraint fk_sendungsereignisse_sendung foreign key (sendung_id) references logistik.sendungen (sendung_id),
    constraint fk_sendungsereignisse_standort foreign key (standort_id) references stamm.standorte (standort_id),
    constraint fk_sendungsereignisse_mitarbeiter foreign key (mitarbeiter_id) references personal.mitarbeiter (mitarbeiter_id)
);
go
