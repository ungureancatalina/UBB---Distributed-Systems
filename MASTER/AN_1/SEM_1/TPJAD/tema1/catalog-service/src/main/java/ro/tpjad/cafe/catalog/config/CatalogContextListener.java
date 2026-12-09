package ro.tpjad.cafe.catalog.config;

import jakarta.servlet.ServletContext;
import jakarta.servlet.ServletContextEvent;
import jakarta.servlet.ServletContextListener;
import ro.tpjad.cafe.catalog.repository.GameRepository;
import ro.tpjad.cafe.catalog.repository.HoldRepository;
import ro.tpjad.cafe.catalog.service.GameService;
import ro.tpjad.cafe.catalog.service.HoldService;
import ro.tpjad.cafe.catalog.service.RecommendationService;

import java.sql.SQLException;

// porneste o singura data cand jetty incarca catalog.war (e declarat in web.xml ca listener)
public class CatalogContextListener implements ServletContextListener {
    private static final String GAME_SERVICE = "gameService";
    private static final String HOLD_SERVICE = "holdService";
    private static final String RECOMMENDATION_SERVICE = "recommendationService";

    // la pornire: citesc setarile, ma conectez la postgres, creez tabelele si fac
    // repository-urile si serviciile, apoi le pun in context ca sa le gaseasca controllerele
    @Override
    public void contextInitialized(ServletContextEvent event) {
        ServletContext ctx = event.getServletContext();
        DatabaseConnection db = new DatabaseConnection(AppConfig.readSetting(ctx, "db.url", "DB_URL"),
                AppConfig.readSetting(ctx, "db.user", "DB_USER"), AppConfig.readSetting(ctx, "db.password", "DB_PASSWORD"));
        GameRepository gameRepository = new GameRepository();
        HoldRepository holdRepository = new HoldRepository();
        try {
            db.waitUntilReady(30, 2000);
            DatabaseInitializer.createTablesAndSeedData(db, gameRepository, holdRepository);
        } catch (SQLException e) {
            throw new IllegalStateException("Cannot use the database at " + db.getUrl() + ": " + e.getMessage(), e);
        }

        GameService gameService = new GameService(db, gameRepository, holdRepository);
        ctx.setAttribute(GAME_SERVICE, gameService);
        ctx.setAttribute(HOLD_SERVICE, new HoldService(db, gameRepository, holdRepository));
        ctx.setAttribute(RECOMMENDATION_SERVICE, new RecommendationService(gameService));
        ctx.log("Catalog service started; database " + db.getUrl());
    }

    // de aici iau controllerele serviciile (din contextul aplicatiei)
    public static GameService getGameService(ServletContext ctx) {
        return (GameService) ctx.getAttribute(GAME_SERVICE);
    }

    public static HoldService getHoldService(ServletContext ctx) {
        return (HoldService) ctx.getAttribute(HOLD_SERVICE);
    }

    public static RecommendationService getRecommendationService(ServletContext ctx) {
        return (RecommendationService) ctx.getAttribute(RECOMMENDATION_SERVICE);
    }
}
