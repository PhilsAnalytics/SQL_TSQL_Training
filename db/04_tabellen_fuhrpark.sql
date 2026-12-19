-- SQL_TSQL_Training (v0.1) - Schema fuhrpark: Fahrzeugtypen, Fahrzeuge
use speditionsdb;
go

create table fuhrpark.fahrzeugtypen (
    fahrzeugtyp_id                int identity(1,1) not null,
    bezeichnung                   nvarchar(60)      not null,
    nutzlast_kg                   int               not null,
    zulaessiges_gesamtgewicht_kg  int               not null,
    ladevolumen_m3                decimal(5,1)      not null,
    kuehlung                      bit               not null,
    verbrauch_l_100km             decimal(4,1)      not null,
    constraint pk_fahrzeugtypen primary key (fahrzeugtyp_id)
);

create table fuhrpark.fahrzeuge (
    fahrzeug_id        int identity(1,1) not null,
    kennzeichen        varchar(12)       not null,
    fahrzeugtyp_id     int               not null,
    standort_id        int               not null,
    baujahr            smallint          not null,
    erstzulassung      date              not null,
    km_stand           int               not null,
    status             varchar(15)       not null,
    anschaffungspreis  decimal(12,2)     not null,
    letzte_hu          date              null,
    constraint pk_fahrzeuge primary key (fahrzeug_id),
    constraint uq_fahrzeuge_kennzeichen unique (kennzeichen),
    constraint fk_fahrzeuge_typ foreign key (fahrzeugtyp_id) references fuhrpark.fahrzeugtypen (fahrzeugtyp_id),
    constraint fk_fahrzeuge_standort foreign key (standort_id) references stamm.standorte (standort_id),
    constraint ck_fahrzeuge_status check (status in ('aktiv', 'werkstatt', 'ausgemustert'))
);
go
