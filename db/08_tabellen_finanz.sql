-- SQL_TSQL_Training (v0.1) - Schema finanz: Rechnungen, Zahlungen
use speditionsdb;
go

create table finanz.rechnungen (
    rechnung_id     int identity(1,1) not null,
    rechnungsnummer varchar(14)       not null,
    auftrag_id      int               not null,
    kunde_id        int               not null,
    rechnungsdatum  date              not null,
    faellig_am      date              not null,
    netto           decimal(12,2)     not null,
    mwst            decimal(12,2)     not null,
    brutto          decimal(12,2)     not null,
    status          varchar(15)       not null,
    mahnstufe       tinyint           not null,
    constraint pk_rechnungen primary key (rechnung_id),
    constraint uq_rechnungen_rechnungsnummer unique (rechnungsnummer),
    constraint fk_rechnungen_auftrag foreign key (auftrag_id) references vertrieb.auftraege (auftrag_id),
    constraint fk_rechnungen_kunde foreign key (kunde_id) references vertrieb.kunden (kunde_id),
    constraint ck_rechnungen_status check (status in ('offen', 'teilbezahlt', 'bezahlt', 'storniert'))
);

create table finanz.zahlungen (
    zahlung_id    int identity(1,1) not null,
    rechnung_id   int               not null,
    zahldatum     date              not null,
    betrag        decimal(12,2)     not null,
    zahlart       nvarchar(15)      not null,
    referenz      varchar(40)       null,
    constraint pk_zahlungen primary key (zahlung_id),
    constraint fk_zahlungen_rechnung foreign key (rechnung_id) references finanz.rechnungen (rechnung_id)
);
go
