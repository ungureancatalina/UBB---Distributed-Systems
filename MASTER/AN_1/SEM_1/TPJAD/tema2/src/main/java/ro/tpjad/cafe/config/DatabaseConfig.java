package ro.tpjad.cafe.config;

import jakarta.annotation.sql.DataSourceDefinition;
import jakarta.ejb.Singleton;

// conexiunile la cele 3 baze de date (datasource-uri); wildfly le creeaza cand incarca dicecoffee.war
// fiecare datasource e folosit de o unitate de persistenta din persistence.xml:
//   GamesDS        -> gamesPU        -> PostgreSQL  (tabelul games)
//   MembersDS      -> membersPU      -> SQL Server  (tabelul members)
//   ReservationsDS -> reservationsPU -> Oracle      (tabelul reservations)
// className = clasa DataSource a driverului jdbc; driverele sunt in WEB-INF/lib (dependintele din pom.xml)
// URL = adresa bazei; postgres, mssql si oracle sunt numele containerelor din docker-compose.yml
@DataSourceDefinition(
        name = "java:app/jdbc/GamesDS",
        className = "org.postgresql.ds.PGSimpleDataSource",
        properties = {"URL=jdbc:postgresql://postgres:5432/dicecoffee"},
        user = "dicecoffee",
        password = "dicecoffee",
        minPoolSize = 1,
        maxPoolSize = 10)
@DataSourceDefinition(
        name = "java:app/jdbc/MembersDS",
        className = "com.microsoft.sqlserver.jdbc.SQLServerDataSource",
        properties = {"URL=jdbc:sqlserver://mssql:1433;databaseName=dicecoffee;encrypt=false"},
        user = "sa",
        password = "DiceCoffee#2026",
        minPoolSize = 1,
        maxPoolSize = 10)
@DataSourceDefinition(
        name = "java:app/jdbc/ReservationsDS",
        className = "oracle.jdbc.pool.OracleDataSource",
        properties = {"URL=jdbc:oracle:thin:@//oracle:1521/FREEPDB1"},
        user = "dicecoffee",
        password = "dicecoffee",
        minPoolSize = 1,
        maxPoolSize = 10)
@Singleton
public class DatabaseConfig {
}
