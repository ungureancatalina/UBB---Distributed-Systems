# Instalare și configurare manuală (Tema 2)

Varianta automată este `.\scripts\deploy.ps1`. Mai jos sunt pașii făcuți de script, de executat de mână.
Toate comenzile se rulează din folderul `tema2`.

## 1. Bazele de date (Docker)

```powershell
docker compose up -d postgres mssql mssql-init oracle
docker compose ps          # postgres, mssql, oracle: "healthy"; mssql-init: "exited (0)"
```

| Bază de date | Imagine | Port pe calculator | Ce se configurează |
|--------------|---------|--------------------|--------------------|
| PostgreSQL 16 | `postgres:16-alpine` | 5434 | baza `dicecoffee`, user `dicecoffee` (variabilele `POSTGRES_*`) |
| SQL Server 2022 Developer | `mcr.microsoft.com/mssql/server:2022-latest` | 1435 | parola `sa`; baza `dicecoffee` e creată de containerul `mssql-init` cu `sqlcmd` |
| Oracle 23ai Free | `gvenzl/oracle-free:23-slim` | 1522 | utilizatorul (schema) `dicecoffee` în PDB-ul `FREEPDB1` (variabilele `APP_USER*`) |

Porturile sunt alese astfel încât să nu se suprapună cu Tema 1 (5433) sau cu instalări locale (5432, 1433, 1434, 1521; 1434 e folosit de SQL Server-ul instalat în Windows).

Verificare din linia de comandă:

```powershell
docker exec -it tema2-postgres psql -U dicecoffee -d dicecoffee -c "SELECT * FROM games"
docker exec -it tema2-mssql /opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -P "DiceCoffee#2026" -C -d dicecoffee -Q "SELECT * FROM members"
docker exec -it tema2-oracle sqlplus dicecoffee/dicecoffee@//localhost:1521/FREEPDB1
```

Se poate folosi și un client grafic (DBeaver, DataGrip, SSMS, SQL Developer) cu datele de conectare din README.

### Instalare fără Docker
* **PostgreSQL**: installer de pe postgresql.org; `CREATE USER dicecoffee PASSWORD 'dicecoffee'; CREATE DATABASE dicecoffee OWNER dicecoffee;`
* **SQL Server**: SQL Server 2022 Developer + SSMS; autentificare mixtă (SQL Server and Windows), TCP/IP activat
  din SQL Server Configuration Manager; rulați `sql/2_mssql_members.sql`.
* **Oracle**: Oracle Database 23ai Free; în `FREEPDB1`:
  `CREATE USER dicecoffee IDENTIFIED BY dicecoffee QUOTA UNLIMITED ON USERS; GRANT CREATE SESSION, CREATE TABLE TO dicecoffee;`

Apoi modificați URL-urile JDBC (variabilele de mediu de la pasul 3) cu `localhost` și porturile standard.

## 2. Construirea aplicației

```powershell
mvn clean package
# fără Maven instalat:
docker run --rm -v "${PWD}:/app" -v dicecoffee-tema2-m2:/root/.m2 -w /app maven:3.9-eclipse-temurin-21 mvn -q -B clean package
```

Rezultat: `target/dicecoffee.war`. WAR-ul conține și driverele JDBC ale celor trei baze (`WEB-INF/lib`).
Testele unitare (`ReservationValidatorTest`) rulează automat la build.

## 3. WildFly

### În Docker (folosit de script)
```powershell
docker compose up -d --build wildfly
docker logs -f tema2-wildfly        # se așteaptă: WFLYSRV0010: Deployed "dicecoffee.war"
```

`docker/wildfly/Dockerfile` doar copiază `dicecoffee.war` în `standalone/deployments`. Conexiunile la baze
(datasource-urile) sunt în cod, în `src/main/java/ro/tpjad/cafe/config/DatabaseConfig.java`, cu `@DataSourceDefinition`:
WildFly le creează singur când încarcă WAR-ul.

### Pe un WildFly instalat local
1. În `DatabaseConfig.java` schimbați adresele `postgres:5432`, `mssql:1433`, `oracle:1521` în
   `localhost:5434`, `localhost:1435`, `localhost:1522` (porturile publicate de Docker) și recompilați.
2. Copiați `target\dicecoffee.war` în `standalone\deployments` și porniți `bin\standalone.bat`
   (cu `-Djboss.socket.binding.port-offset=10` dacă rulează și WildFly-ul din Tema 1).

## 4. Utilizare

http://localhost:8090/dicecoffee/ – deschide pagina Reservations, care afișează date din toate cele trei baze.

## 5. Oprire

```powershell
docker compose down        # păstrează datele (volume Docker)
docker compose down -v     # șterge și datele
```
