-- SQL_TSQL_Training (v0.1) - Daten aus den CSV-Dateien laden (bulk insert)
--
-- VOR DEM START:
--   1. Pfad in @pfad anpassen (mit \ am Ende). Der Ordner muss die CSV-Dateien des Generators enthalten.
--   2. Der SQL-Server-Dienst muss den Ordner lesen duerfen (siehe README, Abschnitt "Zugriffsrechte").
--   3. Die Tabellen muessen leer sein (Skripte 01 bis 08 vorher ausfuehren).
use speditionsdb;
go

set nocount on;

declare @pfad nvarchar(260) = N'C:\sqltraining\SQL_TSQL_Training\data\klein\';

if exists (select 1 from stamm.laender)
    throw 50000, N'Die Tabellen enthalten schon Daten. Erst 01_tabellen_loeschen.sql und die Skripte 02 bis 08 ausfuehren.', 1;

declare @liste table (
    reihenfolge  int identity(1,1),
    tabelle      nvarchar(128),
    datei        nvarchar(128),
    mit_identity bit
);

insert into @liste (tabelle, datei, mit_identity) values
    (N'stamm.laender',                  N'stamm_laender.csv',                  0),
    (N'stamm.plz_gebiete',              N'stamm_plz_gebiete.csv',              0),
    (N'stamm.standorte',                N'stamm_standorte.csv',                1),
    (N'stamm.kalender',                 N'stamm_kalender.csv',                 0),
    (N'personal.abteilungen',           N'personal_abteilungen.csv',           1),
    (N'personal.mitarbeiter',           N'personal_mitarbeiter.csv',           1),
    (N'fuhrpark.fahrzeugtypen',         N'fuhrpark_fahrzeugtypen.csv',         1),
    (N'fuhrpark.fahrzeuge',             N'fuhrpark_fahrzeuge.csv',             1),
    (N'lager.artikelkategorien',        N'lager_artikelkategorien.csv',        1),
    (N'lager.lieferanten',              N'lager_lieferanten.csv',              1),
    (N'lager.artikel',                  N'lager_artikel.csv',                  1),
    (N'vertrieb.branchen',              N'vertrieb_branchen.csv',              1),
    (N'vertrieb.kundengruppen',         N'vertrieb_kundengruppen.csv',         1),
    (N'vertrieb.kunden',                N'vertrieb_kunden.csv',                1),
    (N'vertrieb.kundenadressen',        N'vertrieb_kundenadressen.csv',        1),
    (N'vertrieb.auftraege',             N'vertrieb_auftraege.csv',             1),
    (N'vertrieb.auftragspositionen',    N'vertrieb_auftragspositionen.csv',    0),
    (N'logistik.frachttarife',          N'logistik_frachttarife.csv',          1),
    (N'logistik.touren',                N'logistik_touren.csv',                1),
    (N'logistik.sendungen',             N'logistik_sendungen.csv',             1),
    (N'logistik.packstuecke',           N'logistik_packstuecke.csv',           1),
    (N'logistik.sendungsereignisse',    N'logistik_sendungsereignisse.csv',    1),
    (N'finanz.rechnungen',              N'finanz_rechnungen.csv',              1),
    (N'finanz.zahlungen',               N'finanz_zahlungen.csv',               1);

declare @tabelle nvarchar(128), @datei nvarchar(128), @mit_identity bit;
declare @sql nvarchar(max), @start datetime2(3);

declare c cursor local fast_forward for
    select tabelle, datei, mit_identity from @liste order by reihenfolge;

open c;
fetch next from c into @tabelle, @datei, @mit_identity;

while @@fetch_status = 0
begin
    set @start = sysdatetime();

    set @sql = N'bulk insert ' + @tabelle
             + N' from ''' + @pfad + @datei + N''''
             + N' with (format = ''csv'', firstrow = 2, codepage = ''65001'', keepnulls, check_constraints, tablock'
             + case when @mit_identity = 1 then N', keepidentity' else N'' end
             + N');';

    exec sys.sp_executesql @sql;

    print @tabelle + N' geladen in '
        + cast(datediff(millisecond, @start, sysdatetime()) as nvarchar(20)) + N' ms';

    fetch next from c into @tabelle, @datei, @mit_identity;
end

close c;
deallocate c;

print N'Fertig. Als Naechstes 90_selbsttest_klein.sql ausfuehren.';
go
