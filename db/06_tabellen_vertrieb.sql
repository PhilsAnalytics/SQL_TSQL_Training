-- SQL_TSQL_Training (v0.1) - Schema vertrieb: Kunden, Adressen, Auftraege, Positionen
use speditionsdb;
go

create table vertrieb.branchen (
    branche_id   int identity(1,1) not null,
    bezeichnung  nvarchar(60)      not null,
    constraint pk_branchen primary key (branche_id)
);

create table vertrieb.kundengruppen (
    kundengruppe_id  int identity(1,1) not null,
    bezeichnung      nvarchar(30)      not null,
    rabatt_prozent   decimal(4,1)      not null,
    constraint pk_kundengruppen primary key (kundengruppe_id)
);

create table vertrieb.kunden (
    kunde_id           int identity(1,1) not null,
    kundennummer       varchar(10)       not null,
    firma              nvarchar(120)     not null,
    branche_id         int               not null,
    kundengruppe_id    int               not null,
    ansprechpartner    nvarchar(80)      not null,
    email              varchar(120)      null,
    telefon            varchar(30)       null,
    ust_id             varchar(14)       null,
    angelegt_am        date              not null,
    status             varchar(15)       not null,
    zahlungsziel_tage  smallint          not null,
    kreditlimit        decimal(12,2)     not null,
    betreuer_id        int               not null,
    bemerkung          nvarchar(500)     null,
    constraint pk_kunden primary key (kunde_id),
    constraint uq_kunden_kundennummer unique (kundennummer),
    constraint fk_kunden_branche foreign key (branche_id) references vertrieb.branchen (branche_id),
    constraint fk_kunden_gruppe foreign key (kundengruppe_id) references vertrieb.kundengruppen (kundengruppe_id),
    constraint fk_kunden_betreuer foreign key (betreuer_id) references personal.mitarbeiter (mitarbeiter_id),
    constraint ck_kunden_status check (status in ('aktiv', 'inaktiv', 'gesperrt'))
);

create table vertrieb.kundenadressen (
    adresse_id    int identity(1,1) not null,
    kunde_id      int               not null,
    adresstyp     varchar(10)       not null,
    strasse       nvarchar(80)      not null,
    plz           varchar(10)       not null,   -- bewusst ohne Fremdschluessel (auch Ausland)
    ort           nvarchar(60)      not null,
    land_id       char(2)           not null,
    ist_standard  bit               not null,
    constraint pk_kundenadressen primary key (adresse_id),
    constraint fk_kundenadressen_kunde foreign key (kunde_id) references vertrieb.kunden (kunde_id),
    constraint fk_kundenadressen_land foreign key (land_id) references stamm.laender (land_id),
    constraint ck_kundenadressen_typ check (adresstyp in ('rechnung', 'liefer'))
);

create table vertrieb.auftraege (
    auftrag_id        int identity(1,1) not null,
    auftragsnummer    varchar(14)       not null,
    kunde_id          int               not null,
    lieferadresse_id  int               not null,
    auftragsdatum     date              not null,
    wunschtermin      date              null,
    status            varchar(20)       not null,
    kanal             varchar(10)       not null,
    erfasst_von       int               null,      -- NULL bei EDI und Portal
    bemerkung         nvarchar(300)     null,
    constraint pk_auftraege primary key (auftrag_id),
    constraint uq_auftraege_auftragsnummer unique (auftragsnummer),
    constraint fk_auftraege_kunde foreign key (kunde_id) references vertrieb.kunden (kunde_id),
    constraint fk_auftraege_adresse foreign key (lieferadresse_id) references vertrieb.kundenadressen (adresse_id),
    constraint fk_auftraege_erfasst foreign key (erfasst_von) references personal.mitarbeiter (mitarbeiter_id),
    constraint ck_auftraege_status check (status in ('offen', 'in_bearbeitung', 'versendet', 'abgeschlossen', 'storniert'))
);

create table vertrieb.auftragspositionen (
    auftrag_id      int           not null,
    positionsnr     smallint      not null,
    artikel_id      int           not null,
    menge           int           not null,
    einzelpreis     decimal(10,2) not null,
    rabatt_prozent  decimal(4,1)  not null,
    constraint pk_auftragspositionen primary key (auftrag_id, positionsnr),
    constraint fk_auftragspositionen_auftrag foreign key (auftrag_id) references vertrieb.auftraege (auftrag_id),
    constraint fk_auftragspositionen_artikel foreign key (artikel_id) references lager.artikel (artikel_id),
    constraint ck_auftragspositionen_menge check (menge > 0)
);
go
