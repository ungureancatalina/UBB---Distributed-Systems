# Manual deployment guide: Tomcat, Jetty and WildFly

This guide covers doing by hand what `scripts/deploy.ps1` does automatically. It runs all three
servers **at the same time** on one machine, without an IDE.

| Server  | Role                        | WAR                | Port (local) | URL                                        |
|---------|-----------------------------|--------------------|--------------|--------------------------------------------|
| Tomcat  | Gateway + UI                | `cafe.war`         | 8081         | http://localhost:8081/cafe/                |
| Jetty   | Catalog service             | `catalog.war`      | 8082         | http://localhost:8082/catalog/api/games    |
| WildFly | Reservation service         | `reservations.war` | 8083 (+9993) | http://localhost:8083/reservations/api/tables |

> **Why different ports?** All three servers listen on **8080** by default. Two programs cannot
> listen on the same port, so we move each one. Inside Docker this isn't needed: every container
> has its own network interface, and we only map the ports on the host.

---

## 0. Prerequisites

1. **JDK 17+** (you have Corretto 21): check it with `java -version`.
2. **JAVA_HOME** set (Tomcat and WildFly read it).
   *Windows:* System Properties → Environment Variables → New → `JAVA_HOME = C:\Program Files\Amazon Corretto\jdk21.x.x`
   (the folder that contains `bin\java.exe`).
3. **Maven** for building. Either install it (`winget install Apache.Maven` or unzip it from
   maven.apache.org and add `bin` to PATH), or build with Docker (see step 1).

## 1. Build the WARs

From the `tema1` folder:

```bash
mvn clean package
```

Without Maven installed:

```bash
docker run --rm -v "%cd%:/app" -w /app maven:3.9-eclipse-temurin-21 mvn -B clean package
```

The result is three files:
`gateway-ui/target/cafe.war`, `catalog-service/target/catalog.war`, `reservation-service/target/reservations.war`.

A **WAR** (Web ARchive) is a zip with a fixed layout: `WEB-INF/web.xml` (the deployment descriptor),
`WEB-INF/classes` (compiled servlets) and `WEB-INF/lib` (libraries such as Gson). Any servlet
container knows how to run it. The servlet API itself is *not* inside the WAR (`provided` scope),
because every container brings its own.

## 2. Install the servers

You only have to unzip them. `scripts/install-servers.ps1` does the same thing into `tema1/servers/`.

| Server  | Download                                                                   | Version |
|---------|----------------------------------------------------------------------------|---------|
| Tomcat  | https://tomcat.apache.org/download-10.cgi → *Core: zip*                    | 10.1.x  |
| Jetty   | https://jetty.org/download.html → *jetty-home-12.0.x.zip*                  | 12.0.x  |
| WildFly | https://www.wildfly.org/downloads/ → *WildFly Distribution zip*             | 35+     |

All three implement **Jakarta Servlet 6.0** (`jakarta.servlet.*` packages). Older versions
(Tomcat 9, Jetty 10/11 with `javax.*`) would **not** run these WARs.

---

## 2b. Start the database (PostgreSQL, port 5433)

Jetty and WildFly store their data in PostgreSQL (database `rollplay`, user and password `rollplay`).
The simplest option is to run only the database container from the project:

```bash
docker compose up -d postgres
```

It listens on **5433** so it does not clash with a PostgreSQL already installed on Windows (5432).
Each service creates its own tables on first start: schema `catalog` (Jetty) and schema `booking` (WildFly).
To look inside it: `docker exec -it cafe-postgres psql -U rollplay -d rollplay`, then `\dt catalog.*` or
`select * from booking.reservations;`.

## 3. Jetty: catalog service (port 8082)

Jetty separates **JETTY_HOME** (the unpacked distribution, never modified) from **JETTY_BASE**
(a folder with *your* configuration and webapps). One home can serve many bases.

```powershell
# 1) create a base and enable the needed modules (only once)
mkdir C:\servers\jetty-base
cd C:\servers\jetty-base
java -jar C:\servers\jetty-home-12.0.16\start.jar --add-modules=server,http,ee10-deploy
```

`ee10-deploy` turns on the deployer for Jakarta EE 10 webapps, so it scans `webapps/` for WARs.
The command creates `start.d/*.ini` files and an empty `webapps/` folder.

```powershell
# 2) deploy: copy the WAR (file name = context path -> /catalog)
copy ...\catalog-service\target\catalog.war C:\servers\jetty-base\webapps\

# 3) start on port 8082 (run from inside the base folder)
java -jar C:\servers\jetty-home-12.0.16\start.jar jetty.http.port=8082
```

To make the port permanent, edit `start.d/http.ini` → `jetty.http.port=8082`.
**Check it:** open http://localhost:8082/catalog/api/health. It should return `"server":"jetty/12.0.x"`.
**Stop it:** Ctrl+C in that window.

## 4. WildFly: reservation service (port 8083)

```powershell
# 1) deploy: copy the WAR into the deployment scanner folder
copy ...\reservation-service\target\reservations.war C:\servers\wildfly-35.0.0.Final\standalone\deployments\

# 2) start with all ports shifted by 3 (8080 -> 8083, management 9990 -> 9993)
cd C:\servers\wildfly-35.0.0.Final\bin
standalone.bat -Djboss.socket.binding.port-offset=3
```

WildFly's **deployment scanner** watches `standalone/deployments`. For each WAR it creates a
marker file: `reservations.war.deployed` (OK) or `reservations.war.failed` (open it to see the error).
Deleting the `.deployed` marker undeploys the application.

**Alternative ways to deploy on WildFly:**

* **Admin console:** first create a user with `bin\add-user.bat` (Management User). Then open
  http://localhost:9993 → *Deployments* → *Add* → *Upload deployment* → choose the WAR.
* **CLI:**
  ```powershell
  bin\jboss-cli.bat --connect --controller=localhost:9993
  deploy C:\path\to\reservations.war
  deployment-info
  undeploy reservations.war
  ```

**Check it:** http://localhost:8083/reservations/api/health shows `"server":"WildFly ..."` and
`"catalogReachable":true`, which means WildFly can talk to Jetty.
**Stop it:** Ctrl+C, or `jboss-cli.bat --connect --controller=localhost:9993 --command=:shutdown`.

## 5. Tomcat: gateway + UI (port 8081)

```powershell
# 1) change the HTTP port: in conf\server.xml find
#      <Connector port="8080" protocol="HTTP/1.1" ...
#    and change it to port="8081"

# 2) deploy: copy the WAR (cafe.war -> /cafe)
copy ...\gateway-ui\target\cafe.war C:\servers\apache-tomcat-10.1.34\webapps\

# 3) start (needs JAVA_HOME)
cd C:\servers\apache-tomcat-10.1.34\bin
startup.bat          # opens a new window with the log
```

Tomcat unpacks `cafe.war` into `webapps/cafe/` automatically (*autoDeploy*). To redeploy, copy the
new WAR over the old one.

**Alternative: Tomcat Manager.** Add this to `conf/tomcat-users.xml`:
`<user username="admin" password="admin" roles="manager-gui"/>`, restart Tomcat, open
http://localhost:8081/manager/html → *WAR file to deploy* → upload.

**Check it:** http://localhost:8081/cafe/ shows the UI. The three dots at the top right must be green.
**Stop it:** `shutdown.bat`.

## 6. How the services find each other

The URLs of the backends are **not hard-coded in Java**. They are read in this order:

1. JVM system property: `-Dcatalog.url=...`, `-Dreservation.url=...`
2. environment variable: `CATALOG_URL`, `RESERVATION_URL`
3. `<context-param>` in `WEB-INF/web.xml`: the defaults for a local run (`localhost:8082` / `localhost:8083`)

That's why the same WAR works locally (3) and in Docker, where `docker-compose.yml` sets
`CATALOG_URL=http://jetty:8080/catalog` (2). Here `jetty` is the container name, resolved by Docker's internal DNS.

## 7. Same thing with Docker, by hand

```bash
mvn clean package                        # or the docker maven command above
docker compose up -d --build             # builds 3 images, starts 3 containers
docker compose ps                        # are they running?
docker compose logs -f wildfly           # follow a server log
docker compose down                      # stop and remove the containers
```

Each `docker/<server>/Dockerfile` starts from the official server image and just **copies the WAR
into the deploy folder**. That's the same thing you did by hand in steps 3–5:

| Image                                  | Deploy folder in the image                         |
|----------------------------------------|----------------------------------------------------|
| `tomcat:10.1-jdk21-temurin`            | `/usr/local/tomcat/webapps/`                       |
| `jetty:12.0-jdk21`                     | `/var/lib/jetty/webapps/` (JETTY_BASE)             |
| `quay.io/wildfly/wildfly:latest-jdk21` | `/opt/jboss/wildfly/standalone/deployments/`       |

## 8. Testing the communication without the UI

```bash
# Jetty directly
curl "http://localhost:8082/catalog/api/games?players=4&maxTime=60"
curl "http://localhost:8082/catalog/api/recommend?players=4&time=60&difficulty=EASY"

# WildFly directly (it will call Jetty to hold a game copy)
curl -X POST http://localhost:8083/reservations/api/reservations -H "Content-Type: application/json" -d "{\"customerName\":\"Ana\",\"date\":\"2026-11-05\",\"slot\":\"18:00\",\"players\":4,\"tableId\":2,\"gameId\":1}"

# Through the Tomcat gateway
curl http://localhost:8081/cafe/api/status
curl http://localhost:8081/cafe/api/booking/reservations
```

## Common problems

| Symptom                                  | Cause / fix                                                              |
|------------------------------------------|--------------------------------------------------------------------------|
| `Address already in use` / `BindException` | Another server is already on that port: check the port changes above, or `netstat -ano \| findstr :8081` |
| Tomcat: "Neither JAVA_HOME nor JRE_HOME…" | Set `JAVA_HOME`                                                          |
| 404 on `/catalog` in Jetty               | `ee10-deploy` module missing, or the WAR is not in `JETTY_BASE/webapps`   |
| `reservations.war.failed` in WildFly     | Open the file: it contains the stack trace                                 |
| UI shows Jetty/WildFly as DOWN           | That server is not started, or its port differs from the URLs in section 6 |
| `ClassNotFoundException: javax.servlet…` | Server too old (javax). Use Tomcat 10.1+, Jetty 12 (ee10), WildFly 27+    |
