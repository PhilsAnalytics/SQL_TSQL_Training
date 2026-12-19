-- SQL_TSQL_Training (v0.1) - Datenbank und Schemata anlegen
-- Verbindung: localhost\SQLEXPRESS. Das Skript kann gefahrlos mehrfach ausgefuehrt werden.
use master;
go

if db_id(N'speditionsdb') is null
    create database speditionsdb;
go

alter database speditionsdb set recovery simple;
go

use speditionsdb;
go

if schema_id(N'stamm') is null exec (N'create schema stamm');
if schema_id(N'vertrieb') is null exec (N'create schema vertrieb');
if schema_id(N'lager') is null exec (N'create schema lager');
if schema_id(N'logistik') is null exec (N'create schema logistik');
if schema_id(N'fuhrpark') is null exec (N'create schema fuhrpark');
if schema_id(N'personal') is null exec (N'create schema personal');
if schema_id(N'finanz') is null exec (N'create schema finanz');
if schema_id(N'audit') is null exec (N'create schema audit');
go

select name from sys.schemas
where name in (N'stamm', N'vertrieb', N'lager', N'logistik', N'fuhrpark', N'personal', N'finanz', N'audit')
order by name;
go
