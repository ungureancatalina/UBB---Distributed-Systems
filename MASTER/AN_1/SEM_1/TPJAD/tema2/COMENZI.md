# Comenzi și „ce e unde” – Tema 2

> **Începe cu [EXPLICATIE_SIMPLA.md](EXPLICATIE_SIMPLA.md)**: totul explicat foarte simplu, cu toți termenii.
>
> Explicația completă, pas cu pas (ce face fiecare fișier, cum se leagă de baze, ce schimbi dacă ți se cere ceva): **[EXPLICATIE.md](EXPLICATIE.md)**

Toate comenzile se scriu în **PowerShell**, din folderul `tema2`. Docker Desktop trebuie să fie pornit.

```powershell
cd C:\Users\ungur\OneDrive\Desktop\facultate_materiale\sem1\tpjad\tema2
```

Aplicația: http://localhost:8090/dicecoffee/

---

## 1. Pornire, oprire, după o schimbare în cod

| Ce vreau | Comanda |
|---|---|
| Pornesc tot (compilare + teste + 3 baze + WildFly) | `.\scripts\deploy.ps1` |
| **Am schimbat codul** (Java, JSP, CSS) | `.\scripts\deploy.ps1` (aceeași comandă: recompilează și repornește doar WildFly, datele rămân) |
| Văd dacă merge | `.\scripts\deploy.ps1 -Mode status` |
| Opresc (datele rămân) | `.\scripts\deploy.ps1 -Mode stop` |
| Opresc și șterg datele (tabelele pornesc iar goale) | `.\scripts\deploy.ps1 -Mode reset` |
| Văd erorile din WildFly | `docker logs -f tema2-wildfly` |

Prima pornire durează 1–2 minute (Oracle). După o schimbare în pagină apasă **Ctrl+F5** în browser.

---

## 2. Ce e unde (unde schimb ce)

Codul e în `src\main\java\ro\tpjad\cafe\`, împărțit în pachete ca la tema 1:

| Pachet | Ce e acolo | Fișiere |
|---|---|---|
| `controller` | servleturile (primesc cererile din browser, aleg pagina JSP); declarate în `web.xml` | `GameController` (/games), `MemberController` (/members), `ReservationController` (/reservations), `BaseController` (partea comună: listă / formular / salvare / ștergere) |
| `service` | logica (EJB-uri `@Stateless`): verificări, legăturile dintre baze | `GameService`, `MemberService`, `ReservationService`, `ReservationValidator` (program, mese), `FieldValidator` (câmpuri text) |
| `repository` | accesul la baze (EJB-uri cu `EntityManager`), câte unul pe bază | `GameRepository` → PostgreSQL, `MemberRepository` → SQL Server, `ReservationRepository` → Oracle |
| `model` | entitățile JPA = tabelele | `Game` (games, PostgreSQL), `Member` (members, SQL Server), `Reservation` (reservations, Oracle), `Difficulty`, `ReservationStatus` |
| `config` | **conexiunile la cele 3 baze** și regulile cafenelei | `DatabaseConfig` (adresa, utilizatorul și parola fiecărei baze), `BookingRules` (program 10–23, pas 30 min, max 4 ore, 20 de mese, 10 puncte) |
| `dto` | obiecte doar pt afișare | `ReservationView` (rezervare + nume membru + nume joc) |
| `exception` | erorile cu mesaj pt utilizator | `CafeException` (bază), `BadRequestException` 400, `NotFoundException` 404, `ConflictException` 409 |
| `util` | citirea câmpurilor din formulare | `FormUtil` |

Alte fișiere:

| Ce | Unde |
|---|---|
| Paginile (HTML) | `src\main\webapp\WEB-INF\jsp\` – fiecare pagină are sus un comentariu cu controllerul care o afișează |
| Stilul (culori, aspect) | `src\main\webapp\css\style.css` |
| Adresele paginilor (ce servlet e pe ce URL) | `src\main\webapp\WEB-INF\web.xml` |
| Ce entitate e în ce bază | `src\main\resources\META-INF\persistence.xml` |
| Conexiunile la baze (adresă, utilizator, parolă) | `src\main\java\ro\tpjad\cafe\config\DatabaseConfig.java` |
| Porturi, parole, imaginile bazelor | `docker-compose.yml` |
| Testele JUnit | `src\test\java\ro\tpjad\cafe\service\ReservationValidatorTest.java` |

Exemple rapide:

| Mi se cere să... | Schimb în |
|---|---|
| schimb programul (ex. deschidere la 9) sau numărul de mese | `config\BookingRules.java` |
| schimb câte puncte primește un membru | `config\BookingRules.java` (`POINTS_PER_VISIT`) |
| adaug o verificare la rezervare | `service\ReservationService.java`, metoda `saveReservation` (pașii 1–6 sunt comentați) |
| adaug o coloană nouă la joc | `model\Game.java` (câmp + getter/setter), `controller\GameController.java` (metoda `save`), `jsp\game-form.jsp` și `jsp\games.jsp` |
| schimb un mesaj de eroare | în serviciul respectiv (`service\...Service.java`) |

---

## 3. Bazele de date

| Bază | Tabel | Port | Utilizator / parolă | Verificare din linia de comandă |
|---|---|---|---|---|
| PostgreSQL 16 | `games` | 5434 | dicecoffee / dicecoffee | `docker exec -it tema2-postgres psql -U dicecoffee -c "SELECT * FROM games"` |
| SQL Server 2022 | `members` | 1435 | sa / DiceCoffee#2026 | `docker exec -it tema2-mssql /opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -P "DiceCoffee#2026" -C -d dicecoffee -Q "SELECT * FROM members"` |
| Oracle 23ai | `reservations` | 1522 | dicecoffee / dicecoffee | `docker exec -it tema2-oracle sqlplus dicecoffee/dicecoffee@//localhost:1521/FREEPDB1` |

Te poți conecta și din IntelliJ (Database → + → Data Source) cu datele din tabel (host `localhost`).

---

### Rulez de mână scripturile din `sql/` (opțional)

Nu e nevoie: tabelele le creează Hibernate la pornire. Scripturile sunt doar modelul scris de mână. Rulate, **nu strică nimic**: fiecare creează tabelul doar dacă nu există (`IF NOT EXISTS`) și la final afișează rândurile.

```powershell
# PostgreSQL -> tabelul games
docker cp sql_postgresql_games.sql tema2-postgres:/tmp/
docker exec tema2-postgres psql -U dicecoffee -d dicecoffee -f /tmp/1_postgresql_games.sql

# SQL Server -> tabelul members
docker cp sql_mssql_members.sql tema2-mssql:/tmp/
docker exec tema2-mssql /opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -P "DiceCoffee#2026" -C -i /tmp/2_mssql_members.sql

# Oracle -> tabelul reservations
docker cp sql_oracle_reservations.sql tema2-oracle:/tmp/
"exit" | docker exec -i tema2-oracle sqlplus -s dicecoffee/dicecoffee@//localhost:1521/FREEPDB1 "@/tmp/3_oracle_reservations.sql"
```

Mesaje normale: la PostgreSQL `NOTICE: relation "games" already exists, skipping` (PowerShell îl colorează roșu, dar nu e eroare); la Oracle `Table created.` (apare și când tabelul exista deja).

Din IntelliJ: deschizi fișierul `.sql`, alegi sus în dreapta conexiunea potrivită (de ex. *PostgreSQL - games (tema2)*), selectezi tot textul (Ctrl+A) și apeși **Ctrl+Enter**.

---

## 4. Probleme frecvente

| Problemă | Ce fac |
|---|---|
| `error during connect` / `docker ... not found` | Docker Desktop nu e pornit. Pornește-l și așteaptă să scrie „Engine running”. |
| Pagina dă eroare 404 | WildFly încă pornește (vezi `docker logs -f tema2-wildfly`, se așteaptă `Deployed "dicecoffee.war"`). |
| Pagina dă „Database error” | `docker compose ps` – toate bazele trebuie să fie „healthy”. Oracle are nevoie de 1–2 minute la prima pornire. |
| Build-ul dă eroare de compilare | Mesajul arată fișierul și linia (`[ERROR] ...Game.java:[42,5]`). |
| Am schimbat codul, dar nu se vede nimic | Rulează iar `.\scripts\deploy.ps1` și apasă Ctrl+F5 în browser. |
