# Tema 2 explicată foarte simplu

> Citește de sus în jos, în ordine. Fiecare parte se bazează pe cea de dinainte.
> În IntelliJ apasă pe iconița **Preview** (sus în dreapta), ca să vezi fișierul frumos.

---

## Partea 0. Ce face aplicația (în 3 rânduri)

Aplicația e un **site** pentru o cafenea cu jocuri de societate. Din el poți:
- ține **jocurile** cafenelei (Catan, Azul…),
- ține **membrii** clubului (Ana, Mihai…),
- face **rezervări**: „Ana vine mâine la 18:00 la masa 8 să joace Catan”.

Pentru fiecare din ele poți **adăuga, vedea, modifica, șterge**. Asta se numește **CRUD** (Create, Read, Update, Delete).

Particularitatea temei: fiecare lucru stă **în altă bază de date**:

| Ce | Unde se salvează |
|---|---|
| jocurile | baza **PostgreSQL** |
| membrii | baza **SQL Server** |
| rezervările | baza **Oracle** |

---

## Partea 1. Cuvintele, explicate unul câte unul

Citește-le o dată pe toate. Apoi, când apar mai jos, știi ce înseamnă.

### Cuvinte despre internet și pagini

| Cuvânt | Ce înseamnă, simplu |
|---|---|
| **Browser** | programul cu care deschizi site-uri (Chrome, Edge). |
| **Server** | un program care **așteaptă cereri** și **răspunde** la ele. Al nostru e WildFly. |
| **Cerere (request)** | ce trimite browserul la server: „dă-mi pagina X” sau „salvează datele astea”. |
| **Răspuns (response)** | ce trimite serverul înapoi: de obicei o pagină HTML. |
| **HTTP** | „limba” în care vorbesc browserul și serverul. |
| **GET** | tipul de cerere pentru **a cere/vedea** ceva (deschizi o pagină, apeși un link). |
| **POST** | tipul de cerere pentru **a trimite date** (apeși *Save* într-un formular). |
| **URL** | adresa, de ex. `http://localhost:8090/dicecoffee/games`. |
| **localhost** | „calculatorul meu”. |
| **Port** | „ușa” prin care intri la un program pe calculator. 8090 = aplicația, 5434 = PostgreSQL etc. |
| **HTML** | limbajul din care sunt făcute paginile (titluri, tabele, butoane). |
| **CSS** | culorile și aspectul paginii (`style.css`). |
| **Formular** | partea de pagină unde scrii date și apeși un buton (`<form>` în HTML). |
| **Redirect** | serverul îi spune browserului „du-te la altă adresă”. Îl folosim după *Save*, ca să te ducă înapoi la listă. |
| **Sesiune** | o „cutiuță” pe server, legată de browserul tău, unde se pot ține lucruri între două cereri. Acolo ținem mesajul verde/roșu. |

### Cuvinte despre baze de date

| Cuvânt | Ce înseamnă, simplu |
|---|---|
| **Bază de date** | un program care **păstrează date** în tabele. Avem 3: PostgreSQL, SQL Server, Oracle. |
| **Tabel** | ca un tabel din Excel: `games`, `members`, `reservations`. |
| **Rând** | o înregistrare: un joc, un membru, o rezervare. |
| **Coloană** | o informație: `name`, `email`, `table_no`… |
| **Cheie primară (id)** | numărul unic al fiecărui rând. Îl dă baza singură: 1, 2, 3… |
| **Legătură** | o coloană care ține **id-ul unui rând din alt tabel**. `reservations.member_id = 1` înseamnă „rezervarea e a membrului cu id 1”. |
| **SQL** | limbajul în care vorbești cu baza: `SELECT` (citește), `INSERT` (adaugă), `UPDATE` (modifică), `DELETE` (șterge). |
| **Driver JDBC** | o bibliotecă Java care „știe să vorbească” cu o anumită bază. Fiecare bază are driverul ei. |
| **Conexiune** | „firul” deschis între aplicație și o bază, prin care trimiți SQL. |
| **Pool de conexiuni** | câteva conexiuni **deja deschise**, ținute gata. Aplicația împrumută una, o folosește și o dă înapoi. E mai rapid decât să deschizi una nouă de fiecare dată. |
| **Datasource** | „setul de date de conectare” la o bază: adresa, utilizatorul, parola + pool-ul ei de conexiuni. Avem 3: `GamesDS`, `MembersDS`, `ReservationsDS`. |
| **Tranzacție** | un grup de operații pe bază care se fac **ori toate, ori niciuna**. |
| **Commit** | „gata, salvează definitiv” (la final de tranzacție). |
| **Rollback** | „a apărut o problemă, anulează tot ce s-a făcut în tranzacția asta”. |

### Cuvinte despre Java și tehnologiile temei

| Cuvânt | Ce înseamnă, simplu |
|---|---|
| **Clasă** | un „șablon” în Java, de ex. `Game`. |
| **Obiect** | un lucru concret făcut după șablon, de ex. jocul Catan. |
| **Metodă** | o „funcție” a clasei, de ex. `saveGame(...)`. |
| **Câmp** | o variabilă a clasei, de ex. `name`, `copies`. |
| **Adnotare** | eticheta cu `@` pusă deasupra unei clase/câmp/metode, care îi spune serverului ceva: `@Entity`, `@EJB`, `@Stateless`… |
| **Excepție** | o eroare pe care codul o „aruncă” (`throw`) ca să oprească tot și să spună ce nu e bine. |
| **WildFly** | **serverul** care rulează aplicația noastră. Știe servleturi, JSP, EJB și JPA. |
| **Servlet** | o clasă Java care **primește cererile din browser**. La noi: `GameController`, `MemberController`, `ReservationController`. |
| **web.xml** | fișierul care spune **ce adresă duce la ce servlet** (`/games` → `GameController`). |
| **JSP** | o **pagină HTML în care poți pune date din Java**. La noi: `games.jsp`, `game-form.jsp` etc. |
| **EL** (`${...}`) | felul în care JSP-ul ia o valoare: `${game.name}` = „numele jocului”. |
| **JSTL** (`<c:...>`) | taguri gata făcute pentru JSP: `<c:forEach>` (repetă), `<c:if>` (dacă), `<c:out>` (afișează în siguranță). |
| **EJB** | o clasă Java **administrată de WildFly**: serverul o creează singur, ți-o dă unde ai nevoie și îi face singur tranzacțiile. La noi: toate din `service/` și `repository/`. |
| **@Stateless** | „EJB-ul ăsta nu ține minte nimic între apeluri”, deci WildFly poate folosi orice copie a lui pentru oricine. |
| **@EJB** | „WildFly, pune-mi aici un EJB gata făcut”. Nu scrii `new`. |
| **Proxy** | un „intermediar” pus de WildFly în câmpul cu `@EJB`. Când chemi metoda, proxy-ul pornește tranzacția, cheamă metoda ta, apoi face commit sau rollback. |
| **Pool de EJB-uri** | câteva copii gata făcute ale fiecărui EJB, pe care WildFly le împarte între cereri. |
| **JPA** | felul în care lucrezi cu baza **prin obiecte Java**, fără să scrii SQL de mână. |
| **Hibernate** | programul din WildFly care **face JPA să meargă**: transformă obiectele în SQL și înapoi. |
| **Entitate** (`@Entity`) | o clasă Java care **corespunde unui tabel**. `Game` ↔ tabelul `games`. Un obiect = un rând. |
| **EntityManager** | „telecomanda” spre o bază: `persist` (adaugă), `find` (caută după id), `merge` (modifică), `remove` (șterge). |
| **Persistence unit** | „pachetul” care spune: **clasa asta se salvează în baza asta**. Avem 3: `gamesPU`, `membersPU`, `reservationsPU`. |
| **persistence.xml** | fișierul în care sunt scrise cele 3 persistence unit-uri. |
| **JPQL / NamedQuery** | o interogare scrisă în stil SQL, dar cu numele claselor Java. E pusă deasupra entității cu `@NamedQuery`. |
| **DTO** | un obiect **doar pentru afișare**, care adună date din mai multe locuri. La noi: `ReservationView`. |
| **Maven** | programul care **compilează** proiectul și face fișierul WAR. Lista de biblioteci e în `pom.xml`. |
| **WAR** | „arhiva” aplicației (cod + pagini + biblioteci), pe care o încarcă WildFly. La noi: `dicecoffee.war`. |
| **Docker** | pornește programe (bazele de date, WildFly) în „cutii” separate, numite **containere**, fără să le instalezi în Windows. |
| **docker-compose.yml** | fișierul care spune **ce containere pornim** și cu ce setări. |

---

## Partea 2. Ce rulează când pornești aplicația

Când rulezi `.\scripts\deploy.ps1` (din folderul `tema2`, cu **Docker Desktop pornit**), se întâmplă asta:

1. **Maven** compilează codul Java, rulează cele 6 teste și face `target/dicecoffee.war`.
2. **Docker** pornește 4 containere:

```
   ┌──────────────── Docker ───────────────────────────────┐
   │                                                       │
   │   tema2-wildfly    ← serverul, rulează dicecoffee.war │  port 8090
   │       │                                               │
   │       ├──▶ tema2-postgres  (PostgreSQL) → games       │  port 5434
   │       ├──▶ tema2-mssql     (SQL Server) → members     │  port 1435
   │       └──▶ tema2-oracle    (Oracle)     → reservations│  port 1522
   └───────────────────────────────────────────────────────┘
```

3. **WildFly** încarcă `dicecoffee.war` și, la pornire:
   - creează cele 3 **datasource-uri** (conexiunile la baze), din `DatabaseConfig.java`;
   - **Hibernate** creează tabelele, dacă nu există deja, din clasele `Game`, `Member`, `Reservation`;
4. Deschizi **http://localhost:8090/dicecoffee/** și te duce la pagina Reservations.

Datele **rămân** salvate și după oprire (`-Mode stop`). Doar `-Mode reset` le șterge.

---

## Partea 3. Cum e împărțit codul (harta)

Codul Java e în `src/main/java/ro/tpjad/cafe/`, împărțit în **„sertare”** (pachete). Fiecare sertar are o singură treabă:

```
 BROWSER
    │  cerere (GET / POST)
    ▼
 controller/   ← primește cererea, citește formularul, alege pagina        (SERVLETURI)
    │  cheamă
    ▼
 service/      ← verifică regulile, leagă cele 3 baze între ele             (EJB)
    │  cheamă
    ▼
 repository/   ← vorbește cu baza de date                                   (EJB + JPA)
    │  folosește
    ▼
 model/        ← clasele care sunt tabelele (Game, Member, Reservation)     (JPA)
    │
    ▼
 BAZA DE DATE

 și înapoi:  controller/ ──▶ pagina JSP (webapp/WEB-INF/jsp/) ──▶ BROWSER
```

Sertarele ajutătoare:

| Sertar | Ce e acolo |
|---|---|
| `config/` | conexiunile la baze (`DatabaseConfig`) și regulile cafenelei (`BookingRules`) |
| `dto/` | `ReservationView` = rezervare + nume membru + nume joc, pentru afișare |
| `exception/` | erorile cu mesaj pentru utilizator (`BadRequestException`, `NotFoundException`, `ConflictException`) |
| `util/` | `FormUtil` = citește ce ai scris în formular |

**Regula de aur:** fiecare strat vorbește **doar cu cel de sub el**. Controllerul nu vorbește direct cu baza. Baza nu știe de pagini.

---

## Partea 4. Cum se leagă codul de baze (lanțul de 4 verigi)

Asta e partea care pare grea, dar e doar un lanț de nume. Exemplu pentru **jocuri / PostgreSQL**:

**Veriga 1 – `config/DatabaseConfig.java`: „unde e baza și cum intru”**
```java
@DataSourceDefinition(
        name = "java:app/jdbc/GamesDS",                                  // numele conexiunii
        className = "org.postgresql.ds.PGSimpleDataSource",              // driverul PostgreSQL
        properties = {"URL=jdbc:postgresql://postgres:5432/dicecoffee"}, // adresa bazei
        user = "dicecoffee",                                             // utilizatorul
        password = "dicecoffee",                                         // parola
        minPoolSize = 1,                                                 // minim 1 conexiune deschisă
        maxPoolSize = 10)                                                // maxim 10 deodată
```
→ WildFly face o conexiune numită **`GamesDS`** spre PostgreSQL.

**Veriga 2 – `META-INF/persistence.xml`: „clasa Game se salvează prin GamesDS”**
```xml
<persistence-unit name="gamesPU">
    <jta-data-source>java:app/jdbc/GamesDS</jta-data-source>   <!-- veriga 1 -->
    <class>ro.tpjad.cafe.model.Game</class>                     <!-- veriga 4 -->
</persistence-unit>
```
→ pachetul se numește **`gamesPU`**.

**Veriga 3 – `repository/GameRepository.java`: „folosesc pachetul gamesPU”**
```java
@PersistenceContext(unitName = "gamesPU")   // veriga 2
private EntityManager em;                    // telecomanda spre PostgreSQL
```

**Veriga 4 – `model/Game.java`: „clasa asta e tabelul games”**
```java
@Entity
@Table(name = "games")
public class Game { ... }
```

Toate 3 bazele, una sub alta:

| Baza | Veriga 1 (conexiune) | Veriga 2 (pachet) | Veriga 3 (repository) | Veriga 4 (tabel) |
|---|---|---|---|---|
| PostgreSQL | `GamesDS` | `gamesPU` | `GameRepository` | `Game` → `games` |
| SQL Server | `MembersDS` | `membersPU` | `MemberRepository` | `Member` → `members` |
| Oracle | `ReservationsDS` | `reservationsPU` | `ReservationRepository` | `Reservation` → `reservations` |

---

## Partea 5. Fiecare fișier, explicat (pe jocuri)

Iau **jocurile** de la cap la coadă, pentru că sunt cel mai simplu exemplu. Membrii sunt făcuți **exact la fel**. Rezervările sunt la fel, plus legăturile, explicate în Partea 6.

### 5.1 `model/Game.java`: tabelul `games`

```java
@Entity                       // „clasa asta e un tabel în baza de date”
@Table(name = "games")        // „tabelul se numește games”
@NamedQuery(name = "Game.all", query = "SELECT g FROM Game g ORDER BY g.name")
                              // o interogare cu nume: „toate jocurile, după nume”
public class Game {

    @Id                                                   // „ăsta e id-ul (cheia primară)”
    @GeneratedValue(strategy = GenerationType.IDENTITY)   // „id-ul îl dă baza singură”
    private Long id;

    @Column(nullable = false, length = 80)   // coloana name: obligatorie, maxim 80 de caractere
    private String name;

    @Column(nullable = false)
    private int copies;                      // câte exemplare are cafeneaua
    ...
    // „merge jocul pentru atâția oameni?”
    public boolean supportsPlayers(int players) {
        ...
    }

    // getteri și setteri: citesc / schimbă câmpurile
    public String getName() {
        return name;
    }
    ...
}
```
- **Fiecare câmp = o coloană** în tabel.
- **Un obiect `Game` = un rând** din tabel.
- Din clasa asta, **Hibernate face singur tabelul** la prima pornire.

### 5.2 `repository/GameRepository.java`: vorbește cu PostgreSQL

```java
@Stateless                                    // e un EJB (WildFly îl administrează)
public class GameRepository {

    @PersistenceContext(unitName = "gamesPU") // WildFly îmi dă telecomanda spre PostgreSQL
    private EntityManager em;

    public List<Game> findAll(String text) {  // SELECT: toate jocurile
        return em.createNamedQuery("Game.all", Game.class).getResultList();
    }
    public Game findById(long id) {           // SELECT ... WHERE id = ?
        return em.find(Game.class, id);
    }
    public Game insert(Game game) {           // INSERT
        em.persist(game);
        return game;
    }
    public Game update(Game game) {           // UPDATE
        return em.merge(game);
    }
    public boolean delete(long id) {          // DELETE
        Game game = em.find(Game.class, id);
        em.remove(game);
        ...
    }
}
```
- **Nu scriem SQL de mână.** Chemăm `persist`, `find`, `merge`, `remove`, iar **Hibernate scrie SQL-ul** și îl trimite la PostgreSQL.
- Fiecare metodă are **tranzacția ei**, pornită și terminată automat de WildFly, pentru că e EJB.

### 5.3 `service/GameService.java`: regulile

```java
@Stateless                                                  // e un EJB
@TransactionAttribute(TransactionAttributeType.NOT_SUPPORTED) // serviciul n-are tranzacție proprie (vezi Partea 7)
public class GameService {

    @EJB
    private GameRepository games;            // WildFly îmi dă repository-ul de jocuri
    @EJB
    private ReservationRepository reservations;  // și pe cel de rezervări (pentru ștergere)

    public Game saveGame(Game game) throws CafeException {
        String name = FieldValidator.required(game.getName(), "Name", 2, 80);   // numele: 2-80 caractere
        game.setName(name);
        ...
        int copies = game.getCopies();
        if (copies < 0 || copies > 50) {
            throw new BadRequestException("Copies must be between 0 and 50");   // oprește tot, cu mesaj
        }

        if (game.getId() == null) {          // nu are id → e joc nou
            return games.insert(game);       // → INSERT
        } else {                             // are id → joc existent
            getGame(game.getId());
            return games.update(game);       // → UPDATE
        }
    }

    public void deleteGame(long id) throws CafeException {
        Game game = getGame(id);
        long usedBy = reservations.countByGame(id);     // câte rezervări (în Oracle) folosesc jocul?
        if (usedBy > 0) {
            throw new ConflictException("Cannot delete ...");   // nu-l las șters
        }
        games.delete(id);
    }
}
```
- Aici sunt **verificările**: „numele are lungimea bună?”, „exemplarele sunt între 0 și 50?”.
- Dacă ceva nu e bine, **aruncă o excepție** cu un mesaj. Mesajul ajunge, roșu, pe pagină.

### 5.4 `controller/GameController.java`: servletul jocurilor

```java
public class GameController extends BaseController {   // e servlet (BaseController e HttpServlet)

    @EJB
    private GameService gameService;            // WildFly îmi dă serviciul de jocuri

    // LISTA: cheamă serviciul, pune lista pentru pagină, arată games.jsp
    protected void showList(HttpServletRequest req, HttpServletResponse resp) ... {
        String q = FormUtil.readText(req, "q");                 // ce ai scris la Search
        req.setAttribute("games", gameService.listGames(q));    // „pune lista sub numele games”
        render(req, resp, "games.jsp");                         // „arată pagina games.jsp”
    }

    // SALVAREA: ia ce ai scris în formular, face un obiect Game, îl dă la serviciu
    protected String save(HttpServletRequest req) throws CafeException {
        Game game = new Game();
        game.setName(FormUtil.readText(req, "name"));              // câmpul name din formular
        game.setCopies(FormUtil.readInt(req, "copies", "Copies")); // câmpul copies, ca număr
        ...
        Game saved = gameService.saveGame(game);                   // → serviciul verifică și salvează
        return "Game \"" + saved.getName() + "\" added ...";       // mesajul verde
    }
}
```
- Servletul **nu verifică reguli** și **nu vorbește cu baza**. Doar citește din formular, cheamă serviciul și alege pagina.

### 5.5 `controller/BaseController.java`: partea comună a celor 3 servleturi

Toate cele 3 pagini (jocuri, membri, rezervări) se comportă la fel, așa că logica comună e scrisă **o singură dată**, aici:

```java
protected void doGet(...) {                       // se cheamă la cereri GET (linkuri)
    String action = req.getParameter("action");
    if ("new".equals(action)) {                   // ?action=new  → formular gol
        showForm(req, resp, null);
    } else if ("edit".equals(action)) {           // ?action=edit&id=5 → formular cu jocul 5
        showForm(req, resp, id);
    } else {                                      // fără action → lista
        showList(req, resp);
    }
}

protected void doPost(...) {                      // se cheamă la cereri POST (butoane Save / Delete)
    if ("delete".equals(action)) {
        String message = delete(id);              // șterge
        FormUtil.setFlash(req, message);          // pune mesajul verde în sesiune
        resp.sendRedirect(...);                   // te trimite înapoi la listă
    } else {
        try {
            String message = save(req);           // salvează
            FormUtil.setFlash(req, message);
            resp.sendRedirect(...);               // înapoi la listă, cu mesaj verde
        } catch (CafeException e) {
            req.setAttribute("error", e.getMessage());   // mesaj roșu
            showFormAgain(req, resp);                     // arată iar formularul, cu ce ai scris
        }
    }
}
```

### 5.6 `webapp/WEB-INF/web.xml`: ce adresă duce la ce servlet

```xml
<servlet>
    <servlet-name>games</servlet-name>
    <servlet-class>ro.tpjad.cafe.controller.GameController</servlet-class>  <!-- clasa -->
</servlet>
<servlet-mapping>
    <servlet-name>games</servlet-name>
    <url-pattern>/games</url-pattern>       <!-- adresa: http://localhost:8090/dicecoffee/games -->
</servlet-mapping>
```

### 5.7 `webapp/WEB-INF/jsp/games.jsp`: pagina cu lista

```jsp
<c:forEach var="g" items="${games}">      <%-- „pentru fiecare joc g din lista games” (pusă de servlet) --%>
    <tr>
        <td>${g.id}</td>                    <%-- id-ul jocului --%>
        <td><c:out value="${g.name}"/></td>  <%-- numele (c:out = afișat în siguranță) --%>
        <td>${g.copies}</td>                <%-- exemplarele --%>
        <td>
            <a href="?action=edit&amp;id=${g.id}">Edit</a>        <%-- link → GET ?action=edit&id=... --%>
            <form method="post">                                  <%-- butonul Delete e un formular mic --%>
                <input type="hidden" name="action" value="delete">
                <input type="hidden" name="id" value="${g.id}">
                <button>Delete</button>
            </form>
        </td>
    </tr>
</c:forEach>
```
`${games}` e **exact lista** pusă de servlet cu `req.setAttribute("games", ...)`.

### 5.8 `webapp/WEB-INF/jsp/game-form.jsp`: formularul

```jsp
<form method="post" action="games">                      <%-- la Save: POST spre /games --%>
    <input type="hidden" name="action" value="save">      <%-- „vreau să salvez” --%>
    <input name="name" value="${game.name}">              <%-- câmpul name --%>
    <input name="copies" type="number" value="${game.copies}">
    <button type="submit">Save</button>
</form>
```
**Important:** `name="copies"` din pagină trebuie să fie **la fel** ca `"copies"` din `FormUtil.readInt(req, "copies", ...)` din servlet. Așa se leagă pagina de cod.

### 5.9 `util/FormUtil.java`: cititorul de formulare

- `readText(req, "name")`: ia textul scris, fără spații la capete.
- `readInt(req, "copies", "Copies")`: ia textul și îl face număr. Dacă nu e număr, aruncă eroare: „Copies must be a whole number”.
- `readDate`, `readTime`, `readEnum`, `readId`: la fel, pentru dată, oră, listă de opțiuni, id.
- `setFlash` / `setFlashError`: pun mesajul verde/roșu în sesiune.

### 5.10 `exception/`: erorile

| Clasă | Cod | Când |
|---|---|---|
| `CafeException` | – | „mama” tuturor erorilor de mai jos |
| `BadRequestException` | 400 | ai scris ceva greșit (nume prea scurt, oră greșită…) |
| `NotFoundException` | 404 | nu există jocul/membrul/rezervarea cu id-ul ăla |
| `ConflictException` | 409 | ceva e ocupat (masa, exemplarele) sau folosit (nu poți șterge) |

Toate au un **mesaj**, care apare roșu pe pagină.

### 5.11 `config/`: setările

| Fișier | Ce face |
|---|---|
| `DatabaseConfig.java` | cele 3 conexiuni la baze (Partea 4, veriga 1) |
| `BookingRules.java` | regulile cafenelei: deschis 10:00–23:00, pas de 30 de minute, maxim 4 ore, 20 de mese, 10 puncte pe vizită |

### 5.12 Membrii

`Member`, `MemberRepository`, `MemberService`, `MemberController`, `members.jsp`, `member-form.jsp` sunt **exact ca la jocuri**, doar că:
- salvează în **SQL Server** (`membersPU`);
- au în plus verificarea că **e-mailul e unic** (`MemberService.saveMember` caută cu `findByEmail`).

---

## Partea 6. Rezervările: unde se leagă cele 3 baze

Rezervarea **leagă** un membru (SQL Server) de un joc (PostgreSQL):

```
 members (SQL Server)          reservations (Oracle)             games (PostgreSQL)
 ┌────┬─────────────┐          ┌────┬───────────┬─────────┐       ┌────┬───────┐
 │ id │ full_name   │          │ id │ member_id │ game_id │       │ id │ name  │
 │ 1  │ Ana Popescu │◀─────────│ 4  │     1     │    3    │──────▶│ 3  │ Catan │
 └────┴─────────────┘          └────┴───────────┴─────────┘       └────┴───────┘
```

**Problema:** o bază **nu poate verifica** o altă bază. Oracle nu vede în SQL Server. Deci baza nu ne apără de o rezervare cu un membru inexistent.

**Soluția:** **verifică codul**, în `ReservationService` (EJB-ul care are acces la toate 3 repository-urile):

```java
@EJB private GameRepository games;                 // → PostgreSQL
@EJB private MemberRepository members;             // → SQL Server
@EJB private ReservationRepository reservations;   // → Oracle
```

### Ce se întâmplă când salvezi o rezervare, pas cu pas

Ana rezervă Catan, mâine, 18:00–20:00, la masa 8, pentru 4 oameni.

**A. În browser:** completezi formularul `reservation-form.jsp`. La „Member” vezi „Ana Popescu”, dar formularul trimite **id-ul ei** (`memberId=1`). La „Game” vezi „Catan”, dar trimite **id-ul lui** (`gameId=3`). Apeși **Save**, iar browserul trimite un **POST** la `/reservations`.

**B. Servletul** (`web.xml` → `ReservationController` → `doPost` → `save`):
- face un obiect `Reservation` din ce ai scris: `memberId=1`, `gameId=3`, masa 8, 18:00–20:00, 4 oameni;
- o rezervare nouă primește **mereu** starea `CONFIRMED`;
- cheamă `reservationService.saveReservation(reservation)`.

**C. Serviciul** `ReservationService.saveReservation` verifică, pe rând:

| Pas | Ce verifică | Unde se uită | Dacă nu e bine |
|---|---|---|---|
| 1 | există membrul 1? | **SQL Server** (`members.findById(1)`) | „Member 1 does not exist” |
| 2 | există jocul 3? | **PostgreSQL** (`games.findById(3)`) | „Game 3 does not exist” |
| 3 | 18–20 e în program? masa 8 are 4 locuri? Catan e pentru 3–4 oameni? | regulile din `BookingRules` | mesaj cu regula |
| 4 | masa 8 e liberă 18–20? | **Oracle** (caută rezervări care se suprapun) | „Table 8 is already booked…” |
| 5 | mai e un exemplar de Catan liber? | **Oracle** (numără) + **PostgreSQL** (câte exemplare are) | „No free copy of Catan…” |
| 6 | salvează rezervarea | **Oracle** (`reservations.insert`) | – |

**Pașii 1 și 2 sunt „legătura” dintre baze:** se salvează `member_id = 1` și `game_id = 3` doar după ce codul a văzut că ele chiar există.

**D. Înapoi:** servletul pune mesajul verde „Reservation #4 created” și face **redirect** la lista de rezervări.

### Pagina cu date din toate cele 3 baze (lista de rezervări)

`ReservationService.listReservations()`:
1. ia **toți membrii** din SQL Server și face o listă „id → nume” (1 → „Ana Popescu”);
2. ia **toate jocurile** din PostgreSQL și face o listă „id → nume” (3 → „Catan”);
3. ia **toate rezervările** din Oracle;
4. pentru fiecare rezervare pune lângă ea numele membrului și numele jocului, într-un `ReservationView` (DTO).

Pagina `reservations.jsp` afișează:
```
#  Date        Time         Member       Game   Table    Status
4  2026-11-19  18:00-20:00  Ana Popescu  Catan  Table 8  CONFIRMED
   (Oracle)    (Oracle)     (SQL Server) (Postgres) (Oracle)
```
**Un singur rând de pe pagină, cu date din 3 baze.**

### Încă două legături

- **Puncte:** când o rezervare devine **COMPLETED** (o schimbi la *Edit*), membrul primește **+10 puncte**. Rezervarea se modifică în **Oracle**, punctele în **SQL Server**.
- **Ștergere:** când vrei să ștergi pe Ana, `MemberService.deleteMember` **întreabă întâi Oracle** câte rezervări are. Dacă are măcar una, **refuză**: „Cannot delete Ana Popescu: 1 reservation(s) belong to this member”. La fel la jocuri.

---

## Partea 7. EJB, tranzacții și pool-uri, pe scurt

### Ce face WildFly pentru un EJB

Când în servlet scrii:
```java
@EJB
private GameService gameService;
```
WildFly:
1. **creează** singur câteva copii de `GameService` și le ține într-un **pool**;
2. pune în câmpul `gameService` un **proxy** (un intermediar);
3. când chemi `gameService.saveGame(...)`, proxy-ul:
   - ia o copie liberă din pool;
   - pornește tranzacția, dacă trebuie;
   - cheamă metoda ta;
   - face **commit** (sau **rollback**, dacă a apărut o eroare);
   - pune copia înapoi în pool.

Tu doar chemi metoda. **Restul îl face WildFly.**

### De ce `NOT_SUPPORTED` la servicii

- Repository-urile au fiecare **tranzacția lor, pe o singură bază**. E setarea implicită, `REQUIRED`.
- Serviciile au `NOT_SUPPORTED`, adică **n-au tranzacție proprie**. Ele doar cheamă repository-urile, una după alta.
- **De ce:** o tranzacție care să cuprindă **3 baze diferite deodată** ar avea nevoie de ceva complicat, numit **XA**. Așa evităm asta: fiecare bază are tranzacțiile ei mici.

### Cele două pool-uri (să nu le încurci)

| Pool | Ce ține | Cine decide câte |
|---|---|---|
| pool de **EJB-uri** | copii gata făcute de `GameService`, `ReservationService`… | **WildFly** (după procesoare) |
| pool de **conexiuni** | conexiuni deschise spre o bază, câte unul pentru fiecare bază | **tu**, în `DatabaseConfig.java`: `minPoolSize = 1`, `maxPoolSize = 10` |

---

## Partea 8. Restul fișierelor

| Fișier | Ce face |
|---|---|
| `pom.xml` | lista de biblioteci pentru Maven: Jakarta EE (servlet, EJB, JPA, JSP), cele 3 drivere de baze, JUnit pentru teste |
| `docker-compose.yml` | cele 4 containere: imaginile bazelor, porturile (5434, 1435, 1522, 8090), parolele |
| `docker/wildfly/Dockerfile` | cum se face containerul WildFly: ia WildFly și copiază `dicecoffee.war` în el |
| `scripts/deploy.ps1` | scriptul de pornire/oprire: compilează, pornește containerele, verifică dacă merge |
| `webapp/index.jsp` | pagina de start: te trimite la `/reservations` |
| `webapp/WEB-INF/jsp/header.jspf` | partea de sus, comună tuturor paginilor: titlul, meniul, mesajele verde/roșu |
| `webapp/WEB-INF/jsp/footer.jspf` | partea de jos: întrebarea „Delete…?” înainte de ștergere |
| `webapp/css/style.css` | culorile și aspectul |
| `src/test/.../ReservationValidatorTest.java` | 6 teste automate pentru reguli (program, mese, câmpuri text) |
| `sql/` | SQL-ul tabelelor scris de mână, doar ca model (tabelele le face Hibernate) |

---

## Partea 9. Rezumatul rezumatului

1. **Browserul** cere o pagină sau trimite un formular.
2. **WildFly** primește cererea; **`web.xml`** spune ce **servlet** răspunde.
3. **Servletul** (`controller/`) citește formularul și cheamă un **EJB**.
4. **EJB-ul de serviciu** (`service/`) verifică regulile și leagă bazele între ele.
5. **EJB-ul repository** (`repository/`) folosește **`EntityManager`** (JPA).
6. **Hibernate** transformă obiectele (`model/`) în **SQL** și îl trimite prin **conexiunea** din **datasource** (`DatabaseConfig`) la **baza** potrivită.
7. Înapoi: servletul pune datele pe request și trimite la **JSP**, care face pagina HTML cu **EL** (`${...}`) și **JSTL** (`<c:forEach>`).
8. **Browserul** arată pagina.

Pentru „ce schimb dacă mi se cere X”, vezi `EXPLICATIE.md`, capitolul 9.
