-- Microsoft SQL Server 2022 - database dicecoffee, login sa (port 1435 in docker-compose)
-- The table is also created automatically by Hibernate at the first deployment.
--   sqlcmd -S localhost,1435 -U sa -P "DiceCoffee#2026" -C -i 2_mssql_members.sql

IF DB_ID('dicecoffee') IS NULL CREATE DATABASE dicecoffee;
GO
USE dicecoffee;
GO

IF OBJECT_ID('dbo.members') IS NULL
CREATE TABLE dbo.members (
    id           BIGINT IDENTITY(1, 1) PRIMARY KEY,
    full_name    VARCHAR(60)  NOT NULL,
    email        VARCHAR(100) NOT NULL UNIQUE,
    phone        VARCHAR(20)  NULL,
    member_since DATE         NOT NULL,
    points       INT          NOT NULL
);
GO

-- members.id is referenced by reservations.member_id in Oracle (link checked by ReservationService, GameService and MemberService)

SELECT id, full_name, email, points FROM dbo.members ORDER BY full_name;
GO
