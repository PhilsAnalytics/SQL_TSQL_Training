# SQL_TSQL_Training (v0.4)

Übungsumgebung für SQL und T-SQL mit einer realistisch großen Datenbank einer fiktiven Spedition. Gelernt wird gegen echte Datenmengen in einem echten SQL Server — nicht gegen drei Beispielzeilen.

Alle Firmen, Personen, Adressen und Zahlen sind frei erfunden. Postleitzahlen sind nur annähernd echt.

**Stand v0.4:** Datenbank, Tabellen (Kernbestand aller acht Schemata), Datengenerator mit dem Profil `klein` und das Prüftool `sql_tsql_pruefer.html` mit 168 Aufgaben in drei Stufen.

| Stufe | Aufgaben | Themen |
|---|---|---|
| Grundkenntnisse | 66 | Select und Sortieren, Filtern und NULL, Text/Datum/Umwandlung, Gruppieren, einfache Joins (inner, left, right), case when/then, Daten schreiben (insert, update, delete) |
| Fortgeschritten | 57 | case when/then, Schreiben mit Join/output/Fehlern/Transaktionen, Mehrere Tabellen verbinden, Self/Cross/Full Join, Unterabfragen, CTE und Mengenoperationen, Datenbereinigung, Kalender und bedingte Aggregation |
| Expert | 45 | Merge, Trigger, Dubletten löschen, Fensterfunktionen, rekursive CTEs, JSON, Pivot/Rollup/Median, T-SQL-Programmierung, Performance messen |

---

## Was du brauchst

| Programm | Wofür | Offizielle Quelle |
|---|---|---|
| SQL Server 2025 Express | die Datenbank selbst | `https://www.microsoft.com/sql-server/sql-server-downloads` |
| SQL Server Management Studio (SSMS) | Oberfläche zum Abfragen | `https://learn.microsoft.com/sql/ssms/download-sql-server-management-studio-ssms` |
| Python 3.9 oder neuer (optional) | erzeugt die Daten selbst | `https://www.python.org/downloads/` |

**Warnung vor Lookalike-Seiten:** Suchmaschinen zeigen bei "SQL Server Express download" oft Werbung für Download-Portale. Lade nur von `microsoft.com`, `learn.microsoft.com` und `python.org`. Alles andere ignorieren.

Installationshinweise für SQL Server Express: Installationstyp **Custom**, Feature **Datenbank-Engine-Dienste**, Instanz `SQLEXPRESS`, Authentifizierung **Gemischter Modus** (eigenes `sa`-Kennwort vergeben und selbst merken), und **"Aktuellen Benutzer hinzufügen"** anklicken. Die Sortierung bleibt auf dem Standard `Latin1_General_CI_AS`.

Speicherplatz: für das Profil `klein` weniger als 1 GB, für das spätere Profil `standard` rund 15 GB.

---

## Ordnerstruktur

```
SQL_TSQL_Training/
  README.md
  sql_tsql_pruefer.html   Prüftool mit den Aufgaben (im Browser öffnen)
  db/            T-SQL-Skripte (der Reihe nach ausführen, 11 = Übungsschema zum Schreiben)
  generator/     Python-Skripte, die die Daten erzeugen und prüfen
  tools/         Quelltexte des Prüftools (Aufgaben, Vorlage, Bauskript)
  data/          hier landen die erzeugten CSV-Dateien (nicht im Repo)
```

---

## Einrichtung in 7 Schritten (plus optional Schritt 8 zum Schreiben üben)

### Schritt 1: Ordner ablegen

Dieses Repo nach `C:\sqltraining\SQL_TSQL_Training` kopieren (der Ordner `SQL_TSQL_Training` liegt direkt in `C:\sqltraining`). Nicht auf den Desktop und nicht in Downloads — der SQL-Server-Dienst darf dort oft nicht lesen.

### Schritt 2: Datenbank anlegen

SSMS starten, mit `localhost\SQLEXPRESS` verbinden (Windows-Authentifizierung, bei einer Zertifikatswarnung "Serverzertifikat vertrauen" anhaken). Datei `db\00_datenbank_anlegen.sql` öffnen (Datei, Öffnen) und mit **Ausführen** (F5) starten. Am Ende erscheinen acht Schemata.

### Schritt 3: Tabellen anlegen

Nacheinander ausführen, in dieser Reihenfolge:

`02_tabellen_stamm.sql`, `03_tabellen_personal.sql`, `04_tabellen_fuhrpark.sql`, `05_tabellen_lager.sql`, `06_tabellen_vertrieb.sql`, `07_tabellen_logistik.sql`, `08_tabellen_finanz.sql`

Die Reihenfolge ist wichtig, weil spätere Tabellen auf frühere verweisen. Wenn du später alles neu aufbauen willst: zuerst `01_tabellen_loeschen.sql`, dann wieder Schritt 3.

### Schritt 4: Daten erzeugen

Variante A (mit Python): Eingabeaufforderung öffnen und eingeben:

```
cd C:\sqltraining\SQL_TSQL_Training\generator
python generate_data.py --profil klein
python pruefe_daten.py --profil klein
```

Falls `python` nicht gefunden wird, `py` statt `python` versuchen. Das Erzeugen dauert weniger als eine Minute. Am Ende steht `Fehler: 0`.

Variante B (ohne Python): Die fertigen CSV-Dateien liegen als Datenpaket im Release dieses Repos.

1. Datei herunterladen: <https://github.com/PhilsAnalytics/SQL_TSQL_Training/releases/download/v0.4/SQL_TSQL_Training_daten_klein_v0.1.zip> (13 MB). Nur dieser Link ist die offizielle Quelle, lade das Paket nicht von anderen Seiten.
2. Rechtsklick auf die Zip-Datei, **Alle extrahieren**. Als Ziel `C:\sqltraining\SQL_TSQL_Training` eintragen (nicht den vorgeschlagenen Ordner nehmen).
3. Danach muss `C:\sqltraining\SQL_TSQL_Training\data\klein\` die Dateien enthalten, zum Beispiel `logistik_sendungen.csv`. Entpackt sind es 24 CSV-Dateien mit zusammen rund 71 MB, plan also genug freien Platz ein.

Egal welche Variante: Die Daten sind bei jedem Lauf **identisch** (fester Seed). Nur so stimmen später die Prüfsummen und die Lösungen der Aufgaben.

### Schritt 5: Zugriffsrechte für den SQL-Server-Dienst

`bulk insert` liest die Dateien nicht als du, sondern als SQL-Server-Dienst. Einmalig als Administrator in der Eingabeaufforderung (Rechtsklick auf "Eingabeaufforderung", "Als Administrator ausführen"):

```
icacls C:\sqltraining /grant "NT Service\MSSQL$SQLEXPRESS:(OI)(CI)R"
```

Das ist die normale cmd, nicht PowerShell (dort würde das `$` anders behandelt).

### Schritt 6: Daten laden

`db\10_daten_laden.sql` in SSMS öffnen. Oben steht der Pfad:

```
declare @pfad nvarchar(260) = N'C:\sqltraining\SQL_TSQL_Training\data\klein\';
```

Hast du das Repo woanders abgelegt, hier anpassen (das `\` am Ende muss bleiben). Dann ausführen. Das Laden dauert wenige Minuten, in der Registerkarte "Meldungen" siehst du den Fortschritt.

### Schritt 7: Selbsttest

`db\90_selbsttest_klein.sql` ausführen. Jede Tabelle muss in der Spalte `ergebnis` den Wert `OK` zeigen. Steht irgendwo `ABWEICHUNG`, sind die Daten nicht identisch mit der Vorlage — dann Schritt 4 und 6 wiederholen (vorher `01_tabellen_loeschen.sql` und Schritt 3).

### Schritt 8 (nur für die Schreib-Aufgaben): Übungsschema anlegen

`db\11_uebung_anlegen.sql` ausführen. Das Skript legt das Schema `uebung` mit eigenen Tabellen an (Kopien von 200 Artikeln und 300 Kunden, dazu `bestand`, `kontakte`, `bestellung`, `bestellposition`, `bestand_log`). Die Original-Tabellen in den anderen Schemata werden bei den Schreib-Aufgaben nie verändert. Am Ende zeigt das Skript eine Kontrolle: `artikel` 200, `kunden` 300, `bestand` 50, `kontakte` 0.

Vor jeder Schreib-Aufgabe (W01 bis W23) führst du `exec uebung.sp_reset;` aus. Das setzt alle Übungstabellen auf den Ausgangszustand zurück, entfernt den Übungs-Trigger und löscht die Sicherungstabelle. Danach löst du die Aufgabe und kopierst das Ergebnis der Kontrollabfrage ins Prüftool, genau wie bei den Lese-Aufgaben.

---

## Aufgaben lösen

1. `sql_tsql_pruefer.html` per Doppelklick im Browser öffnen. Es wird nichts installiert und nichts ins Internet geschickt.
2. Eine Aufgabe auswählen und lesen. Dort stehen die Tabellen, die du brauchst, und die genauen Namen der Ergebnisspalten.
3. In SSMS die Datenbank `speditionsdb` wählen und die Abfrage schreiben und ausführen.
4. Im Ergebnisraster mit der rechten Maustaste auf **Mit Headern kopieren** klicken (Tastenkürzel Strg+Umschalt+C). Ohne Kopfzeile kann das Tool die Spalten nicht zuordnen.
5. Das Ergebnis in das Feld im Browser einfügen und auf **Prüfen** klicken.

Das Tool führt keine Abfragen aus. Es vergleicht nur dein Ergebnis mit dem erwarteten. Deshalb zählt jeder Lösungsweg, der das richtige Ergebnis liefert, egal ob mit Join, Unterabfrage, `top` oder `offset ... fetch`. Die Reihenfolge der Spalten ist egal, die Reihenfolge der Zeilen nur, wenn die Aufgabe es verlangt.

Wenn du nicht weiterkommst, gibt es drei Hinweisstufen, die nie das Ergebnis verraten. Nach einer richtigen Lösung werden Musterlösungen in mehreren Varianten angezeigt. Dein Fortschritt wird nur im Browser gespeichert, auf diesem Rechner.

**Grenzen:** Die Sollergebnisse sind als Prüfsummen in der HTML-Datei abgelegt, nicht im Klartext. Die Musterlösungen sind nur codiert, nicht verschlüsselt. Wer im Quelltext sucht, kommt also dran. Das Tool ist zum Lernen gedacht, nicht als Prüfung.

**Zahlenaufgaben (Performance):** Bei den Aufgaben E35 bis E38 gibt es keine Ergebnistabelle. Du misst mit `set statistics io on;` die logischen Lesevorgänge (Reiter Meldungen) und trägst die Zahl ein. Das Tool prüft nur, ob sie im plausiblen Bereich liegt. Diese Aufgaben legen einen Test-Index an. Wieder löschen mit `drop index ix_test_versand on logistik.sendungen;`.

**Aufräumen:** Die Aufgaben E29 (Funktion) und E30 (Prozedur) legen Objekte in der Datenbank an. Jeweils am Ende `drop function dbo.fn_brutto;` bzw. `drop procedure dbo.sp_kundenumsatz;` ausführen. E32 ändert einen Preis nur innerhalb einer Transaktion, die zurückgerollt wird.

**Datenfallen:** Manche Aufgaben sind absichtlich nicht ganz sauber (uneinheitliche Schreibweisen, Platzhalterdaten, fehlerhafte Werte). Erst die Daten ansehen, dann abfragen.

Neu bauen (nur nötig, wenn du Aufgaben änderst): `python tools\build_pruefer.py --profil klein`. Dafür braucht es Python mit `pandas`.

---

## Wenn etwas schiefgeht

| Meldung | Ursache | Lösung |
|---|---|---|
| `Cannot bulk load ... Operating system error code 5 (Access is denied)` | Dienst darf den Ordner nicht lesen | Schritt 5 wiederholen, Ordner prüfen |
| `... operating system error code 3 (The system cannot find the path specified)` | Pfad in `@pfad` stimmt nicht oder CSVs fehlen | Pfad und Dateien prüfen |
| `The FORMAT option ... CSV` nicht unterstützt | SQL Server älter als 2017 | SQL Server 2025 Express installieren |
| `Die Tabellen enthalten schon Daten` | Laden wurde schon einmal ausgeführt | `01_tabellen_loeschen.sql`, dann Schritt 3 und 6 |
| `ABWEICHUNG` im Selbsttest | Daten weichen ab | Neu erzeugen und neu laden |
| `python` wird nicht erkannt | Python nicht installiert oder nicht im Pfad | `py` statt `python` oder Variante B |

---

## Das Datenmodell (Kernbestand v0.1)

| Schema | Inhalt |
|---|---|
| `stamm` | `laender`, `plz_gebiete`, `standorte`, `kalender` |
| `personal` | `abteilungen`, `mitarbeiter` (mit Vorgesetzten) |
| `fuhrpark` | `fahrzeugtypen`, `fahrzeuge` |
| `lager` | `artikelkategorien` (hierarchisch), `lieferanten`, `artikel` |
| `vertrieb` | `branchen`, `kundengruppen`, `kunden`, `kundenadressen`, `auftraege`, `auftragspositionen` |
| `logistik` | `frachttarife`, `touren`, `sendungen`, `packstuecke`, `sendungsereignisse` |
| `finanz` | `rechnungen`, `zahlungen` |
| `audit` | angelegt, noch leer |

Profil `klein` (Zeitraum 02.01.2024 bis 18.12.2026): rund 1.500 Kunden, 48.000 Aufträge, 47.500 Sendungen, 245.000 Packstücke, 245.000 Sendungsereignisse, 45.000 Rechnungen. Insgesamt etwa 780.000 Zeilen.

Die Datenbank hat absichtlich keine Indizes außer Primärschlüsseln und Eindeutigkeitsregeln, und `logistik.sendungen` ist mit 31 Spalten und langen Textfeldern bewusst breit. Darauf bauen spätere Performance-Aufgaben auf.

**Datenqualität:** Die Daten enthalten, wie echte Systeme auch, Unsauberkeiten. Welche das sind, steht hier bewusst nicht. Wer saubere Auswertungen schreibt, findet sie.

---

## Geplant

- Stufe 2: weitere Tabellen (Wartungen, Tankungen, Zeiterfassung, Reklamationen, Lagerbewegungen, Buchungen, Telematik) und das Profil `standard` mit rund 1,5 Mio Sendungen
- Weitere Aufgaben: Trigger, Indizes und Ausführungspläne vertiefen, Power BI-Anbindung

---

## Versionen

| Version | Inhalt |
|---|---|
| v0.1 | Datenbank, 24 Tabellen, Generator und Prüfskript, Profil `klein`, Selbsttest |
| v0.2 | Prüftool `sql_tsql_pruefer.html` mit 22 Aufgaben (Grundlagen, Aggregation, inner/left/right join), Bauskript in `tools/` |
| v0.3 | 145 Aufgaben in drei Stufen mit Themengruppen, Zahlenaufgaben für Performance-Messungen, typrichtiges Laden der Referenzdaten im Bauskript |
| v0.4 | Schema `uebung` (db/11_uebung_anlegen.sql, `uebung.sp_reset`) und 23 Schreib-Aufgaben (insert, update, delete, merge, output, Trigger, Transaktionen), insgesamt 168 Aufgaben |
