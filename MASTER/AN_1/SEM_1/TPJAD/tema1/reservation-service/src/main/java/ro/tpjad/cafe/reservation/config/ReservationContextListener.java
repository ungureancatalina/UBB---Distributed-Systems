package ro.tpjad.cafe.reservation.config;

import jakarta.servlet.ServletContext;
import jakarta.servlet.ServletContextEvent;
import jakarta.servlet.ServletContextListener;
import ro.tpjad.cafe.reservation.client.CatalogClient;
import ro.tpjad.cafe.reservation.repository.ReservationRepository;
import ro.tpjad.cafe.reservation.repository.TableRepository;
import ro.tpjad.cafe.reservation.service.ReservationService;
import ro.tpjad.cafe.reservation.service.TableService;

import java.sql.SQLException;

// porneste o singura data cand wildfly incarca reservations.war (e declarat in web.xml ca listener)
public class ReservationContextListener implements ServletContextListener {
    private static final String RESERVATION_SERVICE = "reservationService";
    private static final String TABLE_SERVICE = "tableService";

    // la pornire: setari, conexiune la postgres, tabele, repository-uri, CatalogClient (pt jetty) si servicii
    @Override
    public void contextInitialized(ServletContextEvent event) {
        ServletContext ctx = event.getServletContext();
        String catalogUrl = AppConfig.readSetting(ctx, "catalog.url", "CATALOG_URL");
        DatabaseConnection db = new DatabaseConnection(AppConfig.readSetting(ctx, "db.url", "DB_URL"),
                AppConfig.readSetting(ctx, "db.user", "DB_USER"), AppConfig.readSetting(ctx, "db.password", "DB_PASSWORD"));
        TableRepository tableRepository = new TableRepository();
        ReservationRepository reservationRepository = new ReservationRepository();
        try {
            db.waitUntilReady(30, 2000);
            DatabaseInitializer.createTablesAndSeedData(db, tableRepository, reservationRepository);
        } catch (SQLException e) {
            throw new IllegalStateException("Cannot use the database at " + db.getUrl() + ": " + e.getMessage(), e);
        }

        ctx.setAttribute(RESERVATION_SERVICE, new ReservationService(db, tableRepository, reservationRepository,
                new CatalogClient(catalogUrl)));
        ctx.setAttribute(TABLE_SERVICE, new TableService(db, tableRepository, reservationRepository));
        ctx.log("Reservation service started; catalog service at " + catalogUrl + ", database " + db.getUrl());
    }

    // de aici iau controllerele serviciile (din contextul aplicatiei)
    public static ReservationService getReservationService(ServletContext ctx) {
        return (ReservationService) ctx.getAttribute(RESERVATION_SERVICE);
    }

    public static TableService getTableService(ServletContext ctx) {
        return (TableService) ctx.getAttribute(TABLE_SERVICE);
    }
}
