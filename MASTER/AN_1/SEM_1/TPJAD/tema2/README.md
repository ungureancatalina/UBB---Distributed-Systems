# Dice & Coffee: Board Game Café admin (TPJAD, Tema 2: EJB + JPA + Servlets + JSP, 3 databases)

The board game café from Tema 1, now as **one Jakarta EE application on WildFly** that keeps its data in
**three different database servers**, with full CRUD from a web UI:

```
 Browser ──HTTP──▶ WildFly :8090 /dicecoffee
                     *Controller servlets (web.xml) ─▶ JSP (views)
                          │ @EJB
                     GameService / MemberService / ReservationService   (EJB, validation + cross-database links)
                       │ @EJB              │ @EJB              │ @EJB
                     GameRepository      MemberRepository    ReservationRepository  (EJB + EntityManager)
                       │ JPA gamesPU       │ JPA membersPU     │ JPA reservationsPU
                     GamesDS             MembersDS           ReservationsDS      (JTA datasources, config/DatabaseConfig)
                       ▼                   ▼                   ▼
                     PostgreSQL :5434    SQL Server :1435    Oracle 23ai :1522
                     table games         table members       table reservations
                                                             member_id ─▶ members.id
                                                             game_id   ─▶ games.id
```

Tema 2 is **fully separate from Tema 1** (folder, Docker project `dicecoffee-tema2`, containers `tema2-*`,
ports and volumes), so the two can be presented independently or even run at the same time.

## Quick start

```powershell
.\scripts\deploy.ps1                 # build WAR + tests, start 3 databases + WildFly -> http://localhost:8090/dicecoffee/
.\scripts\deploy.ps1 -Mode status    # containers + is the app up?
.\scripts\deploy.ps1 -Mode stop      # stop (data is kept)
.\scripts\deploy.ps1 -Mode reset     # stop and delete the data (the tables start empty again)
```

The first start downloads the images and initialises Oracle (1-2 minutes).
Manual installation of every component: [docs/MANUAL_INSTALARE.md](docs/MANUAL_INSTALARE.md).

| Component | Address | Credentials |
|-----------|---------|-------------|
| Application | http://localhost:8090/dicecoffee/ | - |
| WildFly console | http://localhost:9991 | admin / Admin#2026 |
| PostgreSQL 16 | localhost:5434, db `dicecoffee` | dicecoffee / dicecoffee |
| SQL Server 2022 | localhost:1435, db `dicecoffee` | sa / DiceCoffee#2026 |
| Oracle 23ai Free | localhost:1522, service `FREEPDB1` | dicecoffee / dicecoffee |

## Source layout (same packages as Tema 1)

Where to change what, and all the commands: **[COMENZI.md](COMENZI.md)**.
Everything explained step by step (Romanian): **[EXPLICATIE.md](EXPLICATIE.md)**.
The same, in the simplest words (start here): **[EXPLICATIE_SIMPLA.md](EXPLICATIE_SIMPLA.md)**.

| Path `src/main/java/ro/tpjad/cafe/...` | Contents |
|------|----------|
| `controller` | servlets declared in `web.xml`: `GameController`, `MemberController`, `ReservationController`, `BaseController` |
| `service` | EJBs with the logic: `GameService`, `MemberService`, `ReservationService`, `ReservationValidator`, `FieldValidator` |
| `repository` | EJBs with an `EntityManager`, one per database: `GameRepository`, `MemberRepository`, `ReservationRepository` |
| `model` | JPA entities `Game` (PostgreSQL), `Member` (SQL Server), `Reservation` (Oracle) |
| `config` | `DatabaseConfig` (the 3 datasources: address, user, password), `BookingRules` (cafe rules) |
| `dto`, `exception`, `util` | `ReservationView`; `CafeException` + 400/404/409; `FormUtil` |

| Other path | Contents |
|------|----------|
| `src/main/webapp/WEB-INF/jsp` | JSP views (JSTL) |
| `src/main/webapp/WEB-INF/web.xml` | servlet mappings |
| `src/main/resources/META-INF/persistence.xml` | the three persistence units |
| `sql/` | DDL of the three tables, for a manual installation |
| `docs/` | documentation (Romanian, .docx + .pdf) and diagrams |
