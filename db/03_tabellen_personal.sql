-- SQL_TSQL_Training (v0.1) - Schema personal: Abteilungen, Mitarbeiter
use speditionsdb;
go

create table personal.abteilungen (
    abteilung_id  int identity(1,1) not null,
    name          nvarchar(60)      not null,
    kostenstelle  varchar(10)       not null,
    constraint pk_abteilungen primary key (abteilung_id)
);

create table personal.mitarbeiter (
    mitarbeiter_id   int identity(1,1) not null,
    personalnummer   varchar(10)       not null,
    vorname          nvarchar(50)      not null,
    nachname         nvarchar(50)      not null,
    abteilung_id     int               not null,
    vorgesetzter_id  int               null,
    standort_id      int               null,
    rolle            nvarchar(40)      not null,
    eintrittsdatum   date              not null,
    austrittsdatum   date              null,
    geburtsdatum     date              not null,
    email            varchar(120)      not null,
    gehalt_brutto    decimal(10,2)     not null,   -- Monatsgehalt, frei erfunden
    aktiv            bit               not null,
    constraint pk_mitarbeiter primary key (mitarbeiter_id),
    constraint uq_mitarbeiter_personalnummer unique (personalnummer),
    constraint uq_mitarbeiter_email unique (email),
    constraint fk_mitarbeiter_abteilung foreign key (abteilung_id) references personal.abteilungen (abteilung_id),
    constraint fk_mitarbeiter_vorgesetzter foreign key (vorgesetzter_id) references personal.mitarbeiter (mitarbeiter_id),
    constraint fk_mitarbeiter_standort foreign key (standort_id) references stamm.standorte (standort_id)
);
go
