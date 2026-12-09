# Tema 2 explicată pas cu pas

> Deschide fișierul ăsta în IntelliJ și apasă pe iconița de **Preview** (sus în dreapta), ca să-l vezi frumos.
> Toate căile de fișiere de mai jos pornesc din folderul `tema2`.

---

## Cuprins
1. [Ce face aplicația, într-o frază](#1-ce-face-aplicația-într-o-frază)
2. [Cum o pornesc și cum o opresc](#2-cum-o-pornesc-și-cum-o-opresc)
3. [Ce bucăți există și unde rulează](#3-ce-bucăți-există-și-unde-rulează)
4. [Cuvinte pe care trebuie să le știi](#4-cuvinte-pe-care-trebuie-să-le-știi)
5. [Unde e fiecare lucru în proiect](#5-unde-e-fiecare-lucru-în-proiect)
6. [Cum se leagă codul de cele 3 baze](#6-cum-se-leagă-codul-de-cele-3-baze)
7. [Drumul unei cereri, pas cu pas](#7-drumul-unei-cereri-pas-cu-pas)
8. [Legăturile dintre cele 3 baze](#8-legăturile-dintre-cele-3-baze)
9. [Dacă profesorul îmi cere să schimb ceva](#9-dacă-profesorul-îmi-cere-să-schimb-ceva)
10. [Cum văd datele direct în baze](#10-cum-văd-datele-direct-în-baze)
11. [Când ceva nu merge](#11-când-ceva-nu-merge)
12. [Întrebări pe care le poate pune profesorul](#12-întrebări-pe-care-le-poate-pune-profesorul)
13. [Exemplu complet: o rezervare, cap-coadă (cu termenii tehnici)](#13-exemplu-complet-o-rezervare-cap-coadă-cu-termenii-tehnici)

---

## 1. Ce face aplicația, într-o frază

**Dice & Coffee** e pagina de administrare a unei cafenele cu jocuri de societate. Din browser poți **adăuga, vedea, modifica și șterge** (CRUD):

| Pagina | Ce ții acolo | În ce bază de date se salvează |
|---|---|---|
| **Games** | jocurile de pe raft (Catan, Azul…) | **PostgreSQL** |
| **Members** | membrii clubului (nume, e-mail, puncte) | **SQL Server** |
| **Reservations** | cine a rezervat ce masă, ce joc, când | **Oracle** |

O rezervare **leagă** un membru de un joc. De aceea pagina **Reservations** afișează date din **toate cele 3 baze**: rezervarea vine din Oracle, numele membrului din SQL Server și numele jocului din PostgreSQL. Asta e cerința „o pagină cu date din toate cele 3 baze”.

---

## 2. Cum o pornesc și cum o opresc

### Ce trebuie să fie deschis
- **Docker Desktop**, pornit și cu mesajul „Engine running”. Fără el nu merge nimic.

### Comenzile
Deschizi **PowerShell** (sau terminalul din IntelliJ: jos, tab-ul *Terminal*) și intri în folderul temei:

```powershell
cd C:\Users\ungur\OneDrive\Desktop\facultate_materiale\sem1\tpjad\tema2
```

| Vreau să... | Scriu | Ce se întâmplă |
|---|---|---|
| **pornesc tot** | `.\scripts\deploy.ps1` | compilează codul, rulează testele, pornește cele 3 baze și WildFly |
| **pornesc după ce am schimbat codul** | `.\scripts\deploy.ps1` | aceeași comandă: recompilează și repornește doar WildFly; datele rămân |
| văd dacă merge | `.\scripts\deploy.ps1 -Mode status` | arată containerele și dacă pagina răspunde |
| **opresc** | `.\scripts\deploy.ps1 -Mode stop` | oprește tot; **datele rămân salvate** |
| opresc și **șterg toate datele** | `.\scripts\deploy.ps1 -Mode reset` | tabelele pornesc iar goale; adaugi datele din pagini |

**Prima pornire** durează 1–2 minute, pentru că Oracle pornește greu. Când scrie `[UP]`, e gata.

### Unde o deschid
**http://localhost:8090/dicecoffee/** te duce direct la pagina Reservations.

După o schimbare în pagini (JSP sau CSS), apasă **Ctrl+F5** în browser, ca să nu vezi varianta veche din cache.

---

## 3. Ce bucăți există și unde rulează

Când rulezi `deploy.ps1`, pornesc **4 „calculatoare mici”** (containere Docker):

```
                         ┌──────────────── Docker ────────────────────────────────┐
                         │                                                        │
 Browser ──HTTP:8090──▶  │  tema2-wildfly  (serverul care rulează codul Java)     │
                         │       │                                                │
                         │       ├──JDBC──▶ tema2-postgres  (PostgreSQL)  games   │
                         │       ├──JDBC──▶ tema2-mssql     (SQL Server)  members │
                         │       └──JDBC──▶ tema2-oracle    (Oracle)      reserv. │
                         └────────────────────────────────────────────────────────┘
```

| Container | Ce e | Port pe calculatorul tău | Ce păstrează |
|---|---|---|---|
| `tema2-wildfly` | **WildFly**, serverul aplicației; rulează `dicecoffee.war` | **8090** (pagina), 9991 (consola admin) | nimic, doar rulează codul |
| `tema2-postgres` | PostgreSQL 16 | **5434** | tabelul `games` |
| `tema2-mssql` | SQL Server 2022 | **1435** | tabelul `members` |
| `tema2-oracle` | Oracle 23ai | **1522** | tabelul `reservations` |

**Unde stau datele, fizic:** în „volume” Docker (`pgdata`, `mssqldata`, `oradata`). Seamănă cu niște hard-diskuri ale containerelor. De aceea datele rămân și după `stop`. Doar `reset` le șterge.

**Cine creează tabelele:** nimeni de mână. La prima pornire, **Hibernate** (biblioteca JPA din WildFly) se uită la clasele `Game`, `Member`, `Reservation` și creează singur tabelele. Asta face setarea `hibernate.hbm2ddl.auto=update` din `persistence.xml`. În folderul `sql/` e același SQL scris de mână, doar ca model.

**Unde sunt definite containerele:** în `docker-compose.yml` (imaginile, porturile, parolele).

---

## 4. Cuvinte pe care trebuie să le știi

| Cuvânt | Pe înțelesul tuturor | Unde îl găsești în proiect |
|---|---|---|
| **Servlet** | o clasă Java care primește o cerere din browser (GET/POST) și răspunde | `controller/*Controller.java` |
| **JSP** | o pagină HTML în care poți pune date din Java (`${game.name}`) | `webapp/WEB-INF/jsp/*.jsp` |
| **EJB** | o clasă Java „ținută” de server: WildFly o creează singur, ți-o dă cu `@EJB` și îi pornește singur tranzacțiile | `service/*Service.java`, `repository/*Repository.java` (au `@Stateless`) |
| **JPA** | felul în care lucrezi cu baza prin obiecte Java, nu prin SQL scris de mână | `model/*.java` (au `@Entity`) + `EntityManager` din repository-uri |
| **Entitate** (`@Entity`) | o clasă = un tabel; un obiect = un rând | `Game`, `Member`, `Reservation` |
| **EntityManager** | „telecomanda” spre bază: `persist` (INSERT), `find` (SELECT după id), `merge` (UPDATE), `remove` (DELETE) | în fiecare repository |
| **Datasource** | conexiunea la o bază: adresă + utilizator + parolă | `config/DatabaseConfig.java` |
| **Persistence unit** | „pachetul” care spune: entitatea X se salvează prin datasource-ul Y | `META-INF/persistence.xml` |
| **WildFly** | serverul care rulează tot: servleturi, JSP, EJB, JPA | containerul `tema2-wildfly` |
| **WAR** | „arhiva” aplicației (cod compilat + pagini + drivere), pe care o încarcă WildFly | `target/dicecoffee.war` |
| **Maven** | unealta care compilează proiectul și face WAR-ul | `pom.xml` |
| **Docker** | pornește programe (bazele, WildFly) în „cutii” separate, fără să le instalezi în Windows | `docker-compose.yml` |
| **CRUD** | Create, Read, Update, Delete | toate cele 3 pagini |

---

## 5. Unde e fiecare lucru în proiect

```
tema2/
├── src/main/java/ro/tpjad/cafe/        ← CODUL JAVA
│   ├── controller/   primește cererile din browser (servleturi)
│   ├── service/      regulile și verificările (EJB)
│   ├── repository/   vorbește cu bazele de date (EJB + EntityManager)
│   ├── model/        tabelele, ca și clase Java (entități JPA)
│   ├── dto/          obiecte doar pentru afișare
│   ├── config/       conexiunile la baze, regulile cafenelei
│   ├── exception/    erorile cu mesaj pentru utilizator
│   └── util/         citirea câmpurilor din formulare
├── src/main/resources/META-INF/persistence.xml   ← ce entitate merge în ce bază
├── src/main/webapp/
│   ├── WEB-INF/web.xml        ← ce URL duce la ce servlet
│   ├── WEB-INF/jsp/*.jsp      ← PAGINILE (ce vezi în browser)
│   ├── css/style.css          ← culorile și aspectul
│   └── index.jsp              ← pagina de start: te trimite la /reservations
├── src/test/java/...          ← testele JUnit
├── docker-compose.yml         ← cele 4 containere: porturi, parole
├── docker/wildfly/Dockerfile  ← cum se face containerul WildFly (copiază WAR-ul)
├── scripts/deploy.ps1         ← scriptul de pornire/oprire
├── sql/                       ← SQL-ul tabelelor (doar ca model)
├── pom.xml                    ← dependențele (drivere, Jakarta EE) pentru Maven
└── docs/                      ← documentația (.docx + .pdf) și diagramele
```

### Fiecare fișier Java, pe scurt

**`controller/`**: servleturile, una pentru fiecare pagină

| Fișier | URL | Ce face |
|---|---|---|
| `BaseController` | – | partea comună tuturor: decide dacă arată lista, formularul, salvează sau șterge |
| `GameController` | `/games` | jocurile |
| `MemberController` | `/members` | membrii |
| `ReservationController` | `/reservations` | rezervările; trimite formularului și listele de membri și jocuri |

**`service/`**: logica

| Fișier | Ce face |
|---|---|
| `GameService` | verifică datele unui joc, îl salvează; nu-l lasă șters dacă are rezervări |
| `MemberService` | la fel pentru membri; verifică și că e-mailul e unic |
| `ReservationService` | **cel mai important**: verifică o rezervare în 6 pași (capitolul 7) și face lista cu date din toate 3 bazele |
| `ReservationValidator` | regulile de program și de locuri la masă |
| `FieldValidator` | verifică câmpurile text (lungime, e-mail, telefon) |

**`repository/`**: câte unul pentru fiecare bază

| Fișier | Bază | Metode |
|---|---|---|
| `GameRepository` | PostgreSQL | `findAll`, `findById`, `insert`, `update`, `delete` |
| `MemberRepository` | SQL Server | la fel + `findByEmail`, `addPoints` |
| `ReservationRepository` | Oracle | la fel + `countByMember`, `countByGame`, `findOverlappingByTable`, `findOverlappingByGame` |

**`model/`**: tabelele

| Fișier | Tabel | Coloane |
|---|---|---|
| `Game` | `games` | id, name, category, min_players, max_players, play_time, difficulty, copies, description |
| `Member` | `members` | id, full_name, email (unic), phone, member_since, points |
| `Reservation` | `reservations` | id, **member_id**, **game_id**, table_no, start_at, end_at, players, status, notes |
| `Difficulty` | – | EASY / MEDIUM / HARD |
| `ReservationStatus` | – | CONFIRMED / COMPLETED / CANCELLED |

**`config/`**

| Fișier | Ce face |
|---|---|
| `DatabaseConfig` | **adresa, utilizatorul și parola** celor 3 baze |
| `BookingRules` | programul (10–23), pasul de 30 de minute, maxim 4 ore, 20 de mese, 10 puncte |

**`dto/ReservationView`**: o rezervare + numele membrului + numele jocului, ca lista să le poată afișa împreună.

**`exception/`**: `CafeException` (de bază), `BadRequestException` (400, date greșite), `NotFoundException` (404, nu există), `ConflictException` (409, ocupat sau folosit).

**`util/FormUtil`**: citește ce ai scris în formular și transformă în număr, dată sau oră; ține și mesajele verde/roșu.

### Paginile (`webapp/WEB-INF/jsp/`)

| Fișier | Ce arată | Cine îl afișează |
|---|---|---|
| `games.jsp` / `game-form.jsp` | lista / formularul de joc | `GameController` |
| `members.jsp` / `member-form.jsp` | lista / formularul de membru | `MemberController` |
| `reservations.jsp` / `reservation-form.jsp` | lista / formularul de rezervare | `ReservationController` |
| `header.jspf` | partea de sus (titlul, meniul, mesajele verde/roșu), inclusă în toate paginile | – |
| `footer.jspf` | sfârșitul paginii + întrebarea „Delete…?” la ștergere | – |
| `error.jsp` | pagina de eroare | `web.xml` |

---

## 6. Cum se leagă codul de cele 3 baze

Ăsta e „lanțul” de la cod până la bază. Fiecare verigă trimite la următoarea **printr-un nume**:

```
config/DatabaseConfig.java
   definește 3 conexiuni, cu nume:
   java:app/jdbc/GamesDS  ·  java:app/jdbc/MembersDS  ·  java:app/jdbc/ReservationsDS
        │
        ▼
META-INF/persistence.xml
   gamesPU        = GamesDS        + clasa Game
   membersPU      = MembersDS      + clasa Member
   reservationsPU = ReservationsDS + clasa Reservation
        │
        ▼
repository/GameRepository.java
   @PersistenceContext(unitName = "gamesPU")   ← aici alege baza
   private EntityManager em;                    ← cu el face INSERT/SELECT/UPDATE/DELETE
        │
        ▼
model/Game.java   (@Entity @Table(name = "games"))   ← tabelul
```

Pe scurt:

| Bază | Conexiunea (`DatabaseConfig`) | Unitatea (`persistence.xml`) | Repository | Entitate |
|---|---|---|---|---|
| PostgreSQL | `GamesDS` | `gamesPU` | `GameRepository` | `Game` |
| SQL Server | `MembersDS` | `membersPU` | `MemberRepository` | `Member` |
| Oracle | `ReservationsDS` | `reservationsPU` | `ReservationRepository` | `Reservation` |

**De ce în `DatabaseConfig` scrie `postgres:5432` și nu `localhost:5434`?** Pentru că aplicația rulează **în Docker**, lângă baze. Acolo containerele se văd între ele după nume (`postgres`, `mssql`, `oracle`) și pe porturile lor normale. Porturile 5434, 1435 și 1522 sunt doar „ușile” de pe calculatorul tău, prin care intri tu din IntelliJ.

**Driverele JDBC** (programele care știu să vorbească cu fiecare bază) sunt trecute în `pom.xml` și intră în WAR, în `WEB-INF/lib`.

---

## 7. Drumul unei cereri, pas cu pas

### Exemplul A – deschid lista de jocuri (READ)

```
1. Browserul cere            GET http://localhost:8090/dicecoffee/games
2. web.xml                   /games  →  GameController
3. BaseController.doGet      nu e niciun ?action=  →  arată lista
4. GameController.showList   gameService.listGames(q)
5. GameService.listGames     games.findAll(q)
6. GameRepository.findAll    EntityManager → SELECT ... FROM games   (PostgreSQL)
7. GameController            pune lista în request și trimite la games.jsp
8. games.jsp                 face tabelul HTML cu <c:forEach var="g" items="${games}">
```

### Exemplul B – adaug un joc (CREATE)

```
1. Apeși „+ New game”        GET /games?action=new → BaseController vede action=new
                             → GameController.showForm(..., null) → game-form.jsp gol
2. Completezi și apeși Save  POST /games  cu action=save și câmpurile (name, category, ...)
3. BaseController.doPost     vede action=save → apelează GameController.save(req)
4. GameController.save       citește câmpurile cu FormUtil.readText / readInt
                             și face un obiect Game
5. GameService.saveGame      verifică: nume 2–80 caractere, 1 ≤ min ≤ max ≤ 20 etc.
                             id == null → e joc nou → games.insert(g)
6. GameRepository.insert     em.persist(game) → INSERT INTO games ... (PostgreSQL)
7. BaseController            pune mesajul verde „Game "X" added (id N)”
                             și face redirect înapoi la /games → vezi lista nouă
   Dacă o verificare pică:   se aruncă BadRequestException → BaseController o prinde
                             și reafișează formularul cu mesajul roșu și ce ai scris
```

**Modificarea (UPDATE)** e la fel, doar că formularul are în el `id`-ul. Atunci `saveGame` vede că `id != null` și apelează `games.update(g)`, adică `em.merge`, care face UPDATE.

**Ștergerea (DELETE)**: butonul Delete trimite `POST /games` cu `action=delete&id=N`. Apoi `BaseController.doPost` → `GameController.delete(id)` → `GameService.deleteGame` → `GameRepository.delete` → `em.remove`, care face DELETE.

### Exemplul C – salvez o rezervare (cel mai important, folosește toate 3 bazele)

Metoda e `ReservationService.saveReservation`. Pașii sunt numerotați și în comentariile din cod:

| Pas | Ce verifică | În ce bază | Dacă pică |
|---|---|---|---|
| 1 | membrul există? (`members.findById`) | SQL Server | „Member … does not exist” |
| 2 | jocul există? (`games.findById`) | PostgreSQL | „Game … does not exist” |
| 3 | programul 10–23, din 30 în 30 de minute, maxim 4 ore; locurile la masă; jocul acceptă numărul de jucători | – (doar reguli) | mesaj cu regula |
| 4 | masa e liberă în intervalul ales? (`findOverlappingByTable`) | Oracle | „Table X is already booked…” |
| 5 | mai e un exemplar liber din joc? Numără rezervările care se suprapun și compară cu `copies` | Oracle | „No free copy of …” |
| 6 | salvează rezervarea; dacă a devenit COMPLETED, membrul primește **+10 puncte** | Oracle + SQL Server | – |

Pașii 4 și 5 se fac doar pentru rezervările **CONFIRMED**. Cele COMPLETED sau CANCELLED nu mai ocupă masa.

**Starea la creare:** o rezervare nouă e **mereu CONFIRMED**. Câmpul *Status* apare în formular doar la **Edit** (`reservation-form.jsp`, `<c:if test="${not empty reservation.id}">`), iar `ReservationController.save` pune singur CONFIRMED când `id` e gol.

### Exemplul D – lista de rezervări (pagina cu toate 3 bazele)

`ReservationService.listReservations()`:
1. citește **toți membrii** din SQL Server și face un dicționar `id → nume`;
2. citește **toate jocurile** din PostgreSQL și face un dicționar `id → nume`;
3. citește **toate rezervările** din Oracle;
4. pentru fiecare rezervare face un `ReservationView` (rezervarea + numele membrului + numele jocului).

Asta e un „join” făcut în Java, pentru că SQL-ul nu poate face join între servere diferite.

---

## 8. Legăturile dintre cele 3 baze

```
 members (SQL Server)          reservations (Oracle)            games (PostgreSQL)
 ┌────────────┐                ┌──────────────────┐             ┌────────────┐
 │ id  ◀──────┼────────────────┤ member_id        │             │ id         │
 │ full_name  │                │ game_id ─────────┼────────────▶│ name       │
 │ email      │                │ table_no, ...    │             │ copies ... │
 └────────────┘                └──────────────────┘             └────────────┘
```

- **Nu sunt chei străine (FOREIGN KEY) în baze**, pentru că o cheie străină nu poate arăta spre un tabel de pe alt server. Oracle nu „vede” SQL Server-ul.
- De aceea **le verifică codul**:
  - la **salvarea** unei rezervări: `ReservationService` (pașii 1 și 2: membrul și jocul trebuie să existe);
  - la **ștergerea** unui membru sau joc: `MemberService.deleteMember` și `GameService.deleteGame` numără întâi rezervările (`countByMember` / `countByGame`). Dacă sunt > 0, refuză: „Cannot delete … Delete those first.”

**Tranzacții:** serviciile au `@TransactionAttribute(NOT_SUPPORTED)`, adică nu au tranzacție proprie. Fiecare apel de repository are tranzacția lui, pe **o singură bază**. Altfel ar fi fost nevoie de XA (o tranzacție peste 3 servere diferite), care e complicat de configurat.

---

## 9. Dacă profesorul îmi cere să schimb ceva

### Regula de aur
1. schimbi codul în IntelliJ;
2. rulezi `.\scripts\deploy.ps1` (dacă dă eroare de compilare, îți arată fișierul și linia);
3. **Ctrl+F5** în browser.

### Schimbări mici

| Mi se cere... | Unde | Ce schimb |
|---|---|---|
| cafeneaua să se deschidă la 9 | `config/BookingRules.java` | `OPENS = LocalTime.of(9, 0)` |
| să se închidă la 22 | `config/BookingRules.java` | `CLOSES = LocalTime.of(22, 0)` |
| rezervări de maxim 3 ore | `config/BookingRules.java` | `MAX_MINUTES = 180` |
| 30 de mese | `config/BookingRules.java` | `TABLE_COUNT = 30` (și eventual `seatsOfTable`) |
| 20 de puncte pe vizită | `config/BookingRules.java` | `POINTS_PER_VISIT = 20` |
| alt mesaj de eroare | serviciul respectiv | textul din `throw new ...Exception("...")` |
| numele jocului să aibă minim 3 litere | `service/GameService.java`, `saveGame` | `FieldValidator.required(g.getName(), "Name", 3, 80)` |
| alte texte sau titluri în pagină | `webapp/WEB-INF/jsp/...jsp` | textul HTML |
| altă culoare | `webapp/css/style.css` | ex. `--accent: #e36414;` (butoanele portocalii) |

### O verificare nouă la rezervare
În `service/ReservationService.java`, metoda `saveReservation`, adaugi la pasul 3, de exemplu:
```java
// nu se rezerva duminica
if (r.getStartAt().getDayOfWeek() == java.time.DayOfWeek.SUNDAY) {
    throw new BadRequestException("We are closed on Sundays");
}
```

### O coloană nouă (exemplu: `publisher` la joc)

| # | Fișier | Ce adaugi |
|---|---|---|
| 1 | `model/Game.java` | `@Column(length = 60) private String publisher;` + `getPublisher()` / `setPublisher()` |
| 2 | `controller/GameController.java`, metoda `save` | `g.setPublisher(FormUtil.readText(req, "publisher"));` |
| 3 | `jsp/game-form.jsp` | `<label>Publisher<input name="publisher" value="<c:out value='${game.publisher}'/>"></label>` |
| 4 | `jsp/games.jsp` | `<th>Publisher</th>` în antet și `<td><c:out value="${g.publisher}"/></td>` în rând |

Coloana în baza de date o adaugă **Hibernate singur** la pornire. Nu trebuie SQL.

### Un tabel nou (exemplu: `tables`, mesele, în Oracle)
Copiezi tot „setul” de la Game și îl adaptezi:
1. `model/CafeTable.java` (`@Entity @Table(name = "cafe_tables")`);
2. în `persistence.xml`, în unitatea **`reservationsPU`**: `<class>ro.tpjad.cafe.model.CafeTable</class>`;
3. `repository/CafeTableRepository.java` cu `@PersistenceContext(unitName = "reservationsPU")`;
4. `service/CafeTableService.java`;
5. `controller/CafeTableController.java` (extinde `BaseController`);
6. în `web.xml`, un `<servlet>` + `<servlet-mapping>` pentru `/cafe-tables`;
7. două JSP-uri: lista și formularul (copiezi `games.jsp` și `game-form.jsp`);
8. un link în meniu, în `header.jspf`.

> Ca tabelul să fie în **altă bază**, alegi altă unitate: `gamesPU` = PostgreSQL, `membersPU` = SQL Server, `reservationsPU` = Oracle.

### Altă parolă sau alt port pentru o bază
Schimbi **în două locuri, la fel**:
1. `docker-compose.yml`: parola sau portul containerului;
2. `config/DatabaseConfig.java`: parola sau adresa din `URL=...`.

Apoi rulezi `-Mode reset` (parolele se setează doar la prima creare a bazei) și `deploy.ps1`.

---

## 10. Cum văd datele direct în baze

### Din IntelliJ (panoul Database, în dreapta)

| Conexiune | Port | Utilizator / parolă | Unde e tabelul |
|---|---|---|---|
| PostgreSQL - games (tema2) | 5434 | dicecoffee / dicecoffee | `dicecoffee` → `public` → `games` |
| SQL Server - members (tema2) | **1435** | sa / DiceCoffee#2026 | `dicecoffee` → `dbo` → `members` |
| Oracle - reservations (tema2) | 1522 | dicecoffee / dicecoffee | `DICECOFFEE` → `RESERVATIONS` |

Dublu-click pe un tabel îți arată rândurile. Click dreapta pe o conexiune → **New → Query Console** îți dă o fereastră în care scrii SQL (`SELECT * FROM games`) și îl rulezi cu **Ctrl+Enter**.

### Din PowerShell
```powershell
docker exec -it tema2-postgres psql -U dicecoffee -c "SELECT * FROM games"
docker exec -it tema2-mssql /opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -P "DiceCoffee#2026" -C -d dicecoffee -Q "SELECT * FROM members"
docker exec -it tema2-oracle sqlplus dicecoffee/dicecoffee@//localhost:1521/FREEPDB1
```
(la Oracle scrii apoi `SELECT * FROM reservations;` și ieși cu `exit`)

---

## 11. Când ceva nu merge

| Ce vezi | De ce | Ce faci |
|---|---|---|
| `error during connect` / `docker ... cannot find` | Docker Desktop nu e pornit | pornește Docker Desktop, așteaptă „Engine running”, rulează iar `deploy.ps1` |
| pagina dă 404 sau nu se încarcă | WildFly încă pornește | așteaptă; vezi `docker logs -f tema2-wildfly` până apare `Deployed "dicecoffee.war"` |
| pagina dă „Database error” | o bază nu e gata (de obicei Oracle la prima pornire) | `docker compose ps`: toate trebuie să fie `healthy`; așteaptă 1–2 minute |
| `[ERROR] ...Game.java:[42,5] ...` la build | greșeală în cod | mergi la fișierul și linia din mesaj |
| am schimbat codul și nu se vede | nu s-a repornit sau e cache | rulează iar `deploy.ps1` și apasă Ctrl+F5 |
| IntelliJ: „Login failed for user 'sa'” | te conectezi la SQL Server-ul instalat în Windows, nu la cel din Docker | portul trebuie să fie **1435**, nu 1434 sau 1433 |
| IntelliJ, la Oracle: „RemoteServer not found” | driverul Oracle e vechi sau lipsește | la driver pui fișierul `C:\Users\ungur\jdbc-drivers\ojdbc11-23.5.0.24.07.jar` |

Ca să vezi erorile serverului: `docker logs -f tema2-wildfly` (ieși cu Ctrl+C).

---

## 12. Întrebări pe care le poate pune profesorul

**De ce WildFly și nu Tomcat?**
Pentru că tema cere **EJB**. EJB-urile (și JPA cu tranzacții JTA) merg doar pe un server Jakarta EE complet, cum e WildFly. Tomcat rulează doar servleturi și JSP.

**Unde folosești EJB?**
Toate clasele din `service/` și `repository/` au `@Stateless`, deci sunt EJB-uri. Controllerele le primesc cu `@EJB` (de exemplu `@EJB private GameService gameService;`).

**Unde folosești JPA?**
Entitățile din `model/` (`@Entity`, `@Table`, `@Column`, `@NamedQuery`) și `EntityManager`-ul din repository-uri (`persist`, `find`, `merge`, `remove`, `createNamedQuery`). Hibernate e implementarea JPA din WildFly.

**Unde folosești servleturi și JSP?**
Servleturile sunt în `controller/`, declarate în `web.xml`. Paginile JSP sunt în `WEB-INF/jsp/` și folosesc JSTL (`<c:forEach>`, `<c:if>`, `<c:out>`).

**Cum se leagă tabelele între ele?**
`reservations.member_id` → `members.id` și `reservations.game_id` → `games.id`. Legăturile le verifică codul (capitolul 8), pentru că o cheie străină nu poate trece de pe un server pe altul.

**Unde e pagina cu date din toate 3 bazele?**
Reservations: `ReservationService.listReservations()` + `reservations.jsp`.

**Unde e configurarea bazelor?**
`config/DatabaseConfig.java` (adresă, utilizator, parolă, cu `@DataSourceDefinition`) + `META-INF/persistence.xml` (ce entitate merge în ce bază) + `docker-compose.yml` (containerele cu bazele).

**Cum ai instalat bazele?**
Ca imagini Docker oficiale: `postgres:16-alpine`, `mcr.microsoft.com/mssql/server:2022-latest`, `gvenzl/oracle-free:23-slim`, configurate în `docker-compose.yml` (baza `dicecoffee`, utilizatori, parole, porturi).

**Ce se întâmplă dacă o bază pică?**
Pagina care are nevoie de ea arată „Database error”. Celelalte merg în continuare, pentru că fiecare bază are tranzacțiile ei.

**Ce teste ai?**
6 teste JUnit în `src/test/java/.../ReservationValidatorTest.java` (programul, mesele, câmpurile text), rulate automat la `deploy.ps1`. Plus testele manuale din documentație (capitolul 8).

---

## 13. Exemplu complet: o rezervare, cap-coadă (cu termenii tehnici)

**Scenariul:** membrul **Ana Popescu** (tabelul `members`, **SQL Server**) rezervă jocul **Catan** (tabelul `games`, **PostgreSQL**) la **masa 8**, mâine, **18:00–20:00**, pentru **4 jucători**. Rezervarea se salvează în tabelul `reservations` din **Oracle** și leagă cele două rânduri prin `member_id` și `game_id`.

Datele de pornire (id-urile sunt de exemplu):

```
SQL Server · members                 PostgreSQL · games
 id | full_name   | points            id | name  | min_players | max_players | copies
  1 | Ana Popescu | 40                 3 | Catan |      3      |      4      |   2

Oracle · reservations   (gol pentru intervalul ăsta)
 id | member_id | game_id | table_no | start_at | end_at | players | status
```

### Cine participă

| Componentă | Tehnologie | Fișier |
|---|---|---|
| server de aplicații | **WildFly** (Jakarta EE 10): container web + container EJB + JPA (Hibernate) + JTA | containerul `tema2-wildfly`, aplicația `dicecoffee.war` |
| maparea URL → servlet | descriptorul de deployment **`web.xml`** | `WEB-INF/web.xml` |
| **servlet** (controller) | `HttpServlet`, metodele `doGet` / `doPost` | `BaseController`, `ReservationController` |
| **EJB-uri de business** | `@Stateless`, `@TransactionAttribute(NOT_SUPPORTED)` | `ReservationService`, `MemberService`, `GameService` |
| **EJB-uri de acces la date** | `@Stateless` (tranzacție JTA `REQUIRED`, implicită) + `@PersistenceContext` | `ReservationRepository`, `MemberRepository`, `GameRepository` |
| **entități JPA** | `@Entity`, `@Table`, `@Column`, `@NamedQuery` | `Reservation`, `Member`, `Game` |
| **unități de persistență** | `persistence.xml`: `gamesPU`, `membersPU`, `reservationsPU` | `META-INF/persistence.xml` |
| **datasource-uri JTA** | `@DataSourceDefinition`: pool de conexiuni JDBC | `config/DatabaseConfig.java` |
| **JSP** (view) | JSP + **EL** (`${...}`) + **JSTL** (`<c:forEach>`, `<c:if>`, `<c:out>`) | `reservation-form.jsp`, `reservations.jsp` |

---

### Etapa 1 – Formularul de rezervare nouă (cerere HTTP GET)

**1.1 Cererea HTTP.** Click pe „+ New reservation”. Browserul trimite:
```
GET http://localhost:8090/dicecoffee/reservations?action=new
```

**1.2 WildFly primește cererea.** Containerul web din WildFly (Undertow) vede *context path*-ul `/dicecoffee`, deci aplicația `dicecoffee.war`. Apoi caută în **`web.xml`** servletul mapat pe `/reservations`:
```xml
<servlet-mapping>
    <servlet-name>reservations</servlet-name>
    <url-pattern>/reservations</url-pattern>
</servlet-mapping>
```
→ **servletul `ReservationController`**. WildFly creează **o singură instanță** a servletului, folosită de toate cererile, și apelează metoda corespunzătoare metodei HTTP: **`doGet(HttpServletRequest req, HttpServletResponse resp)`**.

**1.3 Servletul.** `doGet` e moștenit din **`BaseController`** și citește parametrul `action` din `HttpServletRequest`:
```java
String action = req.getParameter("action");      // "new"
if ("new".equals(action)) showForm(req, resp, null);
```

**1.4 Injectarea EJB-urilor.** Servletul are câmpuri adnotate cu **`@EJB`**. La pornire, WildFly a injectat în ele **proxy-uri** spre EJB-urile `@Stateless`, iar fiecare apel prin proxy primește o instanță din *pool*-ul de EJB-uri:
```java
@EJB
private ReservationService reservationService;
@EJB
private MemberService memberService;
@EJB
private GameService gameService;
```

> **Ce e un EJB?** *Enterprise JavaBean* = o clasă Java normală pe care o **administrează containerul EJB din WildFly**, nu codul tău. Tu nu scrii niciodată `new ReservationService()`. WildFly:
> - **creează** obiectele când e nevoie de ele;
> - le **injectează** acolo unde scrie `@EJB` (*dependency injection*);
> - le dă **servicii gata făcute**: **tranzacții** (`@TransactionAttribute`), **`EntityManager`** prin `@PersistenceContext`, resurse prin `@Resource`, siguranță la acces din mai multe fire de execuție.
>
> **Ce înseamnă `@Stateless`?** Bean-ul **nu ține stare între apeluri**: nu păstrează în câmpuri nimic legat de un anumit utilizator sau de o anumită cerere. Câmpurile lui sunt doar alte componente injectate (`@EJB`, `@PersistenceContext`). De aceea **orice instanță poate servi orice apel**, iar WildFly ține un **pool de instanțe** (de ex. 20 de `ReservationService`) pe care le împarte între cereri. Două cereri simultane primesc două instanțe diferite din pool. După apel, instanța se întoarce în pool pentru următoarea cerere.
> Celelalte tipuri de session bean: **`@Stateful`** (ține stare pentru *un* client, de ex. un coș de cumpărături) și **`@Singleton`** (o singură instanță pentru toată aplicația). La noi sunt doar `@Stateless`.
>
> **Ce e proxy-ul?** În câmpul `reservationService` **nu** e direct un obiect `ReservationService`, ci un **obiect intermediar (proxy)** generat de WildFly, cu aceleași metode. Când servletul apelează `reservationService.saveReservation(r)`, proxy-ul:
> 1. ia o instanță liberă din **pool**;
> 2. aplică regulile de **tranzacție** (aici `NOT_SUPPORTED`: suspendă orice tranzacție; la repository-uri `REQUIRED`: pornește una);
> 3. apelează metoda reală pe instanță;
> 4. la final face **commit** (sau **rollback**, dacă a apărut o excepție de sistem ori o `CafeException` marcată `rollback = true`);
> 5. pune instanța înapoi în pool și întoarce rezultatul.
>
> Asta e motivul pentru care un EJB „știe” singur de tranzacții: le face proxy-ul, înainte și după metoda ta.

**1.5 Datele pentru drop-down-uri (citire din 2 baze).** `ReservationController.showFormAgain`:
```java
req.setAttribute("members", memberService.listMembers(null));   // EJB → SQL Server
req.setAttribute("games",   gameService.listGames(null));       // EJB → PostgreSQL
```
Ce se întâmplă la `memberService.listMembers(null)`:

| # | Componentă | Ce face |
|---|---|---|
| a | **EJB `MemberService`** (`NOT_SUPPORTED`) | metoda rulează **fără tranzacție**; apelează `members.findAll(null)` |
| b | **EJB `MemberRepository`** (`REQUIRED`) | containerul EJB **pornește o tranzacție JTA** înaintea metodei |
| c | **`EntityManager`** (`@PersistenceContext(unitName = "membersPU")`) | `em.createNamedQuery("Member.all", Member.class).getResultList()` |
| d | **JPA / Hibernate** | traduce JPQL-ul `SELECT m FROM Member m ORDER BY m.fullName` în SQL pentru dialectul SQL Server |
| e | **datasource `java:app/jdbc/MembersDS`** | ia o conexiune JDBC din *pool* (driverul `mssql-jdbc`) |
| f | **SQL Server** | execută `SELECT ... FROM members ORDER BY full_name` |
| g | **Hibernate** | transformă fiecare rând într-un obiect **entitate** `Member` |
| h | **containerul EJB** | la ieșirea din metodă face **commit**; entitățile devin *detached* (simple obiecte Java) |

Pentru jocuri e la fel: `GameService` → `GameRepository` → `EntityManager` din **`gamesPU`** → datasource **`GamesDS`** → **PostgreSQL**.

> **Ce e un pool de conexiuni la baza de date?** Deschiderea unei conexiuni JDBC e lentă: rețea, autentificare cu utilizator și parolă, pregătirea sesiunii în bază. De aceea WildFly **nu deschide o conexiune nouă la fiecare cerere**. Fiecare **datasource** ține un **pool** (o rezervă) de conexiuni **deja deschise**:
> 1. când `EntityManager`-ul are nevoie să trimită SQL, **împrumută** o conexiune liberă din pool;
> 2. trimite SQL-ul pe ea;
> 3. la sfârșitul tranzacției o **dă înapoi în pool**, fără să o închidă, ca s-o folosească următoarea cerere.
>
> Dimensiunea pool-ului e setată în `config/DatabaseConfig.java`: **`minPoolSize = 1`** (măcar o conexiune ținută deschisă) și **`maxPoolSize = 10`** (cel mult 10 conexiuni simultane spre baza aceea; o a 11-a cerere așteaptă până se eliberează una). Fiecare din cele 3 baze are pool-ul ei: `GamesDS`, `MembersDS`, `ReservationsDS`.
>
> Pe scurt, sunt **două pool-uri diferite**: pool-ul de **EJB-uri** (instanțe de `ReservationService` gata create) și pool-ul de **conexiuni la bază** (conexiuni JDBC deja deschise).

**1.6 Forward la JSP.** Servletul pune obiectele ca **atribute pe request** (`req.setAttribute`) și face **forward** intern, nu redirect:
```java
req.getRequestDispatcher("/WEB-INF/jsp/reservation-form.jsp").forward(req, resp);
```

**1.7 JSP-ul.** La prima folosire, WildFly **compilează JSP-ul într-un servlet**. Pagina citește atributele cu **EL** și construiește HTML-ul cu **JSTL**:
```jsp
<select name="memberId">
    <c:forEach var="m" items="${members}">                       <%-- lista de entități Member --%>
        <option value="${m.id}">${m.fullName} (${m.email})</option>   <%-- ${m.id} → m.getId() --%>
    </c:forEach>
</select>
<select name="gameId">
    <c:forEach var="g" items="${games}">
        <option value="${g.id}">${g.name} · ${g.playersText} players</option>
    </c:forEach>
</select>
<c:if test="${not empty reservation.id}">  <%-- Status apare doar la Edit --%> ... </c:if>
```
Fiecare `<option>` afișează **numele**, dar are ca `value` **cheia primară** (`id`). Formularul va trimite deci `memberId=1` și `gameId=3`, valorile cheilor din SQL Server și PostgreSQL.

**1.8 Răspunsul HTTP.** WildFly trimite HTML-ul generat (`200 OK`), iar browserul afișează formularul.

---

### Etapa 2 – Trimiterea formularului (cerere HTTP POST)

**2.1 Cererea HTTP.** Click pe **Save**. Formularul (`<form method="post" action="reservations">`) trimite parametrii ca `application/x-www-form-urlencoded`:
```
POST /dicecoffee/reservations
action=save&memberId=1&gameId=3&date=2026-11-19&tableNo=8&start=18:00&end=20:00&players=4&notes=
```

**2.2 Servletul.** `web.xml` → `ReservationController` → **`doPost`** (din `BaseController`):
```java
req.setCharacterEncoding("UTF-8");
FormUtil.setFlash(req, save(req));     // salvez, apoi pun mesajul de succes în HttpSession
resp.sendRedirect(listUrl(req));       // răspuns 302 → /dicecoffee/reservations
```

**2.3 Din parametri în entitate.** `ReservationController.save` construiește o **entitate JPA nouă**, încă **neatașată** de niciun `EntityManager` (stare *new / transient*):
```java
Reservation r = new Reservation();
r.setMemberId(FormUtil.readId(req, "memberId"));     // 1   (cheia din SQL Server)
r.setGameId(FormUtil.readId(req, "gameId"));         // 3   (cheia din PostgreSQL)
r.setTableNo(FormUtil.readInt(req, "tableNo", "Table"));
r.setPlayers(FormUtil.readInt(req, "players", "Players"));
r.setStartAt(day.atTime(FormUtil.readTime(req, "start", "Start")));   // LocalDateTime
r.setEndAt(day.atTime(FormUtil.readTime(req, "end", "End")));
r.setStatus(ReservationStatus.CONFIRMED);            // o rezervare nouă e mereu CONFIRMED
Reservation saved = reservationService.saveReservation(r);   // apel prin proxy-ul EJB
```

---

### Etapa 3 – Logica de business: EJB-ul `ReservationService`

```java
@Stateless
@TransactionAttribute(TransactionAttributeType.NOT_SUPPORTED)
public class ReservationService {
    @EJB private GameRepository games;                 // EntityManager gamesPU        → PostgreSQL
    @EJB private MemberRepository members;             // EntityManager membersPU      → SQL Server
    @EJB private ReservationRepository reservations;   // EntityManager reservationsPU → Oracle
```
**`NOT_SUPPORTED`**: metoda `saveReservation` rulează **fără tranzacție JTA**. Fiecare apel către un repository (`REQUIRED`) deschide **o tranzacție nouă, pe o singură bază**, și o închide la ieșire. Așa nu e nevoie de **XA / two-phase commit** între trei servere de baze de date diferite.

| Pas | Apel | EJB + `EntityManager` | SQL generat de Hibernate | Bază | Excepție dacă pică |
|---|---|---|---|---|---|
| 1 | `members.findById(1)` | `MemberRepository` → `em.find(Member.class, 1)` | `SELECT ... FROM members WHERE id=1` | **SQL Server** | `BadRequestException` (400) |
| 2 | `games.findById(3)` | `GameRepository` → `em.find(Game.class, 3)` | `SELECT ... FROM games WHERE id=3` | **PostgreSQL** | `BadRequestException` (400) |
| 3 | `ReservationValidator.checkInterval`, `checkSeats`, `game.supportsPlayers(4)` | – (Java simplu) | – | – | `BadRequestException` (400) |
| 4 | `reservations.findOverlappingByTable(8, start, end, -1)` | `ReservationRepository` → `@NamedQuery "Reservation.overlappingTable"` | `SELECT ... WHERE table_no=8 AND status='CONFIRMED' AND start_at < 20:00 AND end_at > 18:00` | **Oracle** | `ConflictException` (409) |
| 5 | `reservations.findOverlappingByGame(3, ...).size()` vs `game.getCopies()` | `ReservationRepository` → `@NamedQuery "Reservation.overlappingGame"` | `SELECT ... WHERE game_id=3 AND status='CONFIRMED' AND ...` | **Oracle** | `ConflictException` (409) |
| 6 | `reservations.insert(r)` | `ReservationRepository` → **`em.persist(r)`** | `INSERT INTO reservations (member_id, game_id, ...) VALUES (1, 3, 8, ...)` | **Oracle** | – |

**Legătura dintre baze, la pașii 1–2:** nu există `FOREIGN KEY` între Oracle și celelalte servere. **Integritatea referențială e verificată de EJB**: `member_id = 1` și `game_id = 3` se salvează doar după ce entitățile `Member` (SQL Server) și `Game` (PostgreSQL) au fost găsite.

**Pasul 6, în detaliu:**
1. Containerul EJB pornește o **tranzacție JTA** pe datasource-ul `ReservationsDS`.
2. **`em.persist(r)`** atașează entitatea la *persistence context* (stare **managed**).
3. Pentru că `@GeneratedValue(strategy = IDENTITY)`, Hibernate trimite imediat `INSERT`-ul, iar **Oracle generează cheia primară** (de ex. `id = 4`), pe care Hibernate o pune în `r.id`.
4. La ieșirea din metodă containerul face **commit**, iar rândul e definitiv în Oracle.

Dacă oricare pas aruncă o **`CafeException`**, ea e o **application exception** (`@ApplicationException(rollback = true)`): ajunge nemodificată la servlet, iar tranzacția curentă, dacă există, face **rollback**.

**Rezultatul în Oracle:**
```
 id | member_id | game_id | table_no | start_at         | end_at           | players | status
  4 |     1 ────┼──▶ members.id (SQL Server)
    |           |     3 ──┼──▶ games.id (PostgreSQL)
    |           |         |    8     | 2026-11-19 18:00 | 2026-11-19 20:00 |    4    | CONFIRMED
```

---

### Etapa 4 – Răspunsul: Post/Redirect/Get

**4.1** `BaseController` pune mesajul „Reservation #4 created” în **`HttpSession`** (`FormUtil.setFlash`) și răspunde cu **`302 Found`** spre `/dicecoffee/reservations`. Așa, un refresh în browser **nu retrimite POST-ul** (pattern-ul **Post/Redirect/Get**).

**4.2** Dacă o validare a eșuat, servletul prinde `CafeException`, pune mesajul ca atribut `error` pe request și face **forward** înapoi la `reservation-form.jsp`, fără redirect, ca să rămână valorile introduse.

---

### Etapa 5 – Lista cu date din toate cele 3 baze (GET)

**5.1** Browserul urmează redirect-ul: `GET /dicecoffee/reservations`. `web.xml` → `ReservationController.doGet` → `showList` → **`reservationService.listReservations()`**.

**5.2 „Join”-ul între baze, în EJB:**
```java
Map<Long, String> memberNames = ...;   // members.findAll(null)  → EntityManager membersPU      → SQL Server
Map<Long, String> gameNames   = ...;   // games.findAll(null)    → EntityManager gamesPU        → PostgreSQL
for (Reservation r : reservations.findAll())  // EntityManager reservationsPU → Oracle
    result.add(new ReservationView(r,
            memberNames.get(r.getMemberId()),   // 1 → "Ana Popescu"
            gameNames.get(r.getGameId())));     // 3 → "Catan"
```
- **3 interogări**, câte una pe fiecare bază (nu câte una pentru fiecare rând).
- Unirea se face în memorie, după cheile `member_id` / `game_id`, pentru că SQL nu poate face `JOIN` între servere diferite.
- **`ReservationView`** e un **DTO** (`dto/`): un obiect doar pentru afișare, care ține entitatea `Reservation` + numele membrului + numele jocului.

**5.3 JSP-ul** `reservations.jsp` (forward din servlet, EL + JSTL):
```jsp
<c:forEach var="v" items="${reservations}">          <%-- List<ReservationView> --%>
    <c:set var="r" value="${v.reservation}"/>
    <td>${r.dayText}</td>                 <%-- Oracle      --%>
    <td>${r.startText}-${r.endText}</td>  <%-- Oracle      --%>
    <td><c:out value="${v.memberName}"/></td>   <%-- SQL Server --%>
    <td><c:out value="${v.gameName}"/></td>     <%-- PostgreSQL --%>
    <td>Table ${r.tableNo}</td>           <%-- Oracle      --%>
</c:forEach>
```
`header.jspf` (inclus static cu `<%@ include %>`) afișează mesajul din sesiune; `FormUtil.moveFlashToRequest` îl mută din `HttpSession` pe request, ca să apară o singură dată.

**Rezultat în browser:**
```
#  Date        Time         Member       Game   Table    Players  Status
4  2026-11-19  18:00-20:00  Ana Popescu  Catan  Table 8  4        CONFIRMED
```

---

### Etapa 6 – UPDATE pe două baze: rezervarea devine COMPLETED

**Edit** → se schimbă Status în **COMPLETED** → **Save**: `POST /reservations` cu `id=4&status=COMPLETED&...`. În `saveReservation`, pasul 6:
```java
Reservation saved = reservations.update(r);                    // em.merge(r) → UPDATE reservations ... WHERE id=4      → Oracle
if (saved.getStatus() == COMPLETED && !wasCompleted)
    members.addPoints(saved.getMemberId(), BookingRules.POINTS_PER_VISIT);   // em.find + setPoints → UPDATE members SET points=50 WHERE id=1 → SQL Server
```
- **`em.merge`** copiază starea entității *detached* venite din formular peste entitatea din *persistence context* → `UPDATE`.
- În `addPoints`, entitatea `Member` e **managed**. Modificarea cu `setPoints` e detectată de Hibernate la commit (**dirty checking**), care trimite singur `UPDATE`-ul, fără `merge` explicit.
- Sunt **două tranzacții JTA separate**: una pe `ReservationsDS` (Oracle) și una pe `MembersDS` (SQL Server).

---

### Etapa 7 – DELETE refuzat: integritate referențială verificată de EJB

**Delete** la Ana în pagina Members: `POST /members` cu `action=delete&id=1` → `MemberController` (servlet) → **`MemberService.deleteMember(1)`** (EJB):
```java
long used = reservations.countByMember(1);   // @NamedQuery "Reservation.countByMember" → SELECT COUNT(r) ... → Oracle → 1
if (used > 0)
    throw new ConflictException("Cannot delete Ana Popescu: 1 reservation(s) belong to this member. ...");  // 409
members.delete(1);                            // em.remove → DELETE FROM members ... → SQL Server (nu se ajunge aici)
```
Ca să șteargă un rând din **SQL Server**, EJB-ul verifică întâi **Oracle**. Asta ține locul unui `FOREIGN KEY ... ON DELETE RESTRICT`, care nu poate exista între servere diferite.

---

### Tot drumul, pe o singură diagramă

```
Browser
  │ HTTP POST /dicecoffee/reservations
  ▼
WildFly ─ container web (Undertow)
  │ web.xml: /reservations → servlet ReservationController
  ▼
Servlet  ReservationController.doPost  (BaseController)
  │ HttpServletRequest → entitate Reservation (transient)
  │ apel prin proxy @EJB
  ▼
EJB  ReservationService (@Stateless, NOT_SUPPORTED)
  ├─▶ EJB MemberRepository      (REQUIRED, tranzacție JTA) → EntityManager membersPU      → Hibernate → JDBC (MembersDS)      → SQL Server
  ├─▶ EJB GameRepository        (REQUIRED, tranzacție JTA) → EntityManager gamesPU        → Hibernate → JDBC (GamesDS)        → PostgreSQL
  └─▶ EJB ReservationRepository (REQUIRED, tranzacție JTA) → EntityManager reservationsPU → Hibernate → JDBC (ReservationsDS) → Oracle
  │ return Reservation (detached) / throw CafeException
  ▼
Servlet ─ 302 redirect (Post/Redirect/Get), mesaj în HttpSession
  │ GET /dicecoffee/reservations → showList → EJB listReservations (3 baze) → List<ReservationView> (DTO)
  ▼
RequestDispatcher.forward → JSP reservations.jsp (compilat de WildFly) → EL + JSTL → HTML
  ▼
Browser
```
