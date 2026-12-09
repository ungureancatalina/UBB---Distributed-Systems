# Comenzi pentru rularea manuală

Toate comenzile se scriu în **PowerShell** (în fața promptului scrie `PS`).
Docker Desktop trebuie să fie pornit, pentru că baza de date rulează în Docker.

## Ce e unde

| Server  | Ce face                 | Folder în proiect     | WAR                | Unde se copiază WAR-ul                                   | Port |
|---------|-------------------------|-----------------------|--------------------|----------------------------------------------------------|------|
| Jetty   | catalogul de jocuri     | `catalog-service`     | `catalog.war`      | `servers\jetty-base\webapps\`                            | 8082 |
| WildFly | mesele și rezervările   | `reservation-service` | `reservations.war` | `servers\wildfly-35.0.0.Final\standalone\deployments\`   | 8083 |
| Tomcat  | interfața și gateway-ul | `gateway-ui`          | `cafe.war`         | `servers\apache-tomcat-10.1.34\webapps\`                 | 8081 |

Pagina (HTML, CSS, `app.js`) este în `gateway-ui`, deci o schimbare în interfață înseamnă **Tomcat**.

Aplicația: http://localhost:8081/cafe/
Starea celor 3 servere: http://localhost:8081/cafe/api/status

---

## 0. Înainte de orice: folderul proiectului și baza de date

```powershell
cd C:\Users\ungur\OneDrive\Desktop\facultate_materiale\sem1\tpjad\tema1
```
```powershell
docker compose up -d postgres
```

Oprirea bazei de date (datele rămân salvate):
```powershell
docker compose stop postgres
```

---

## 1. Pornire și oprire

### Pornire
Dublu-click pe fișierul serverului din `tema1\scripts\manual\`:

| Server  | Fișier              | E gata când apare                      |
|---------|---------------------|----------------------------------------|
| Jetty   | `start-jetty.bat`   | `Started Server`                       |
| WildFly | `start-wildfly.bat` | `WildFly ... started in`               |
| Tomcat  | `start-tomcat.bat`  | `Server startup in ... milliseconds`   |

Sau din PowerShell, din folderul `tema1`:
```powershell
Start-Process scripts\manual\start-jetty.bat
```
```powershell
Start-Process scripts\manual\start-wildfly.bat
```
```powershell
Start-Process scripts\manual\start-tomcat.bat
```

Ordinea recomandată: baza de date, Jetty, WildFly, Tomcat.

### Oprire
În fereastra serverului apeși **Ctrl+C**. La `Terminate batch job (Y/N)?` scrii `Y`.
Sau închizi fereastra cu **X**.

---

## 2. Dacă schimb codul: recompilare și deploy

Pentru fiecare server pașii sunt aceiași:

1. **opresc** serverul (Ctrl+C sau X);
2. **recompilez** doar modulul lui (creează WAR-ul nou în `target\`);
3. **copiez** WAR-ul nou în folderul serverului (acesta este deploy-ul);
4. **pornesc** serverul (dublu-click pe `.bat`).

Comenzile de mai jos se rulează din folderul `tema1` (pasul 0).
Recompilarea folosește Maven dintr-un container Docker și durează cam 30–60 de secunde.

### Jetty (am schimbat ceva în `catalog-service`)
```powershell
docker run --rm -v "${PWD}:/app" -v boardgame-cafe-m2:/root/.m2 -w /app maven:3.9-eclipse-temurin-21 mvn -q -B -pl catalog-service clean package
```
```powershell
Copy-Item catalog-service\target\catalog.war servers\jetty-base\webapps\ -Force
```
```powershell
Start-Process scripts\manual\start-jetty.bat
```

### WildFly (am schimbat ceva în `reservation-service`)
```powershell
docker run --rm -v "${PWD}:/app" -v boardgame-cafe-m2:/root/.m2 -w /app maven:3.9-eclipse-temurin-21 mvn -q -B -pl reservation-service clean package
```
```powershell
Copy-Item reservation-service\target\reservations.war servers\wildfly-35.0.0.Final\standalone\deployments\ -Force
```
```powershell
Start-Process scripts\manual\start-wildfly.bat
```

### Tomcat (am schimbat ceva în `gateway-ui`, inclusiv HTML, CSS sau `app.js`)
```powershell
docker run --rm -v "${PWD}:/app" -v boardgame-cafe-m2:/root/.m2 -w /app maven:3.9-eclipse-temurin-21 mvn -q -B -pl gateway-ui clean package
```
```powershell
Copy-Item gateway-ui\target\cafe.war servers\apache-tomcat-10.1.34\webapps\ -Force
```
```powershell
Start-Process scripts\manual\start-tomcat.bat
```
După o schimbare în pagină, apasă **Ctrl+F5** în browser, ca să nu rămână pagina veche în cache.

### Toate odată
Oprești toate 3 serverele, apoi:
```powershell
docker run --rm -v "${PWD}:/app" -v boardgame-cafe-m2:/root/.m2 -w /app maven:3.9-eclipse-temurin-21 mvn -q -B clean package
```
```powershell
Copy-Item catalog-service\target\catalog.war servers\jetty-base\webapps\ -Force
```
```powershell
Copy-Item reservation-service\target\reservations.war servers\wildfly-35.0.0.Final\standalone\deployments\ -Force
```
```powershell
Copy-Item gateway-ui\target\cafe.war servers\apache-tomcat-10.1.34\webapps\ -Force
```
Apoi pornești cele 3 servere (secțiunea 1).

---

## 3. Probleme frecvente

| Problemă | Ce fac |
|---|---|
| `port already in use` / `Address already in use` | Serverul e deja pornit într-o altă fereastră, sau rulează varianta din Docker. Închide fereastra veche sau rulează `docker compose stop tomcat jetty wildfly`. |
| Comanda `docker run ...` dă eroare cu `${PWD}` | Ești în cmd, nu în PowerShell. Deschide PowerShell. |
| Comenzile dau „not found” | Nu ești în folderul `tema1`. Rulează comanda de la pasul 0. |
| Toate serverele dau eroare de bază de date | Docker Desktop nu e pornit sau baza de date e oprită. Rulează `docker compose up -d postgres`. |
| WildFly nu pornește aplicația | Uită-te în `servers\wildfly-35.0.0.Final\standalone\deployments\`. Dacă există `reservations.war.failed`, deschide-l: acolo scrie eroarea. |
| Am schimbat codul, dar nu se vede nimic | Verifică dacă ai copiat WAR-ul nou și ai repornit serverul. La interfață, apasă Ctrl+F5. |

Să verifici fiecare server separat:
- Jetty: http://localhost:8082/catalog/api/health
- WildFly: http://localhost:8083/reservations/api/health
- Tomcat: http://localhost:8081/cafe/api/status
