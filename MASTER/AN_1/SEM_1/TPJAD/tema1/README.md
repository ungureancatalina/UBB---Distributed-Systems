# Dice & Coffee: Board Game Café (TPJAD, Tema 1: Servlets)

Three servlet applications, each deployed in a **different container**, talking to each other over HTTP/JSON
like microservices, plus a PostgreSQL database:

```
 Browser ──HTTP──▶ Tomcat :8081  /cafe          gateway + UI (ProxyController, StatusController, HTML/JS)
                      │  /api/catalog/*  ─────▶ Jetty   :8082 /catalog       games, filters, recommendations, copy holds
                      │  /api/booking/*  ─────▶ WildFly :8083 /reservations  tables, reservations
                                                    │
                                                    └──HTTP──▶ Jetty (check game, hold/release a copy)

 Jetty and WildFly ──JDBC──▶ PostgreSQL :5433, database rollplay (schemas catalog / booking)
```

## Quick start (automatic)

```powershell
.\scripts\deploy.ps1                 # Docker: build WARs + 3 containers   -> http://localhost:8081/cafe/
.\scripts\deploy.ps1 -Mode status    # health of the 3 services
.\scripts\deploy.ps1 -Mode stop      # stop everything

.\scripts\install-servers.ps1        # download Tomcat/Jetty/WildFly zips into .\servers
.\scripts\deploy.ps1 -Mode local     # deploy into those local servers (no Docker)
```

On Linux, macOS or Git Bash, use `./scripts/deploy.sh [docker|local|build|stop|status]`.

Manual, step-by-step deployment: [docs/MANUAL_DEPLOYMENT.md](docs/MANUAL_DEPLOYMENT.md)

## Modules

| Module                | WAR                | Container | Main classes |
|-----------------------|--------------------|-----------|--------------|
| `catalog-service`     | `catalog.war`      | Jetty 12  | `GameController`, `RecommendationController`, `HealthController`, `GameService`, `HoldService`, `RecommendationService` |
| `reservation-service` | `reservations.war` | WildFly   | `ReservationController`, `TableController`, `HealthController`, `ReservationService`, `TableService`, `CatalogClient` |
| `gateway-ui`          | `cafe.war`         | Tomcat 10.1 | `ProxyController`, `StatusController`, `ProxyService`, `index.html` + `app.js` |
