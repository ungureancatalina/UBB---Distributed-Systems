package ro.tpjad.cafe.catalog.controller;

import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import ro.tpjad.cafe.catalog.config.CatalogContextListener;
import ro.tpjad.cafe.catalog.exception.CatalogException;
import ro.tpjad.cafe.catalog.util.JsonUtil;

import java.io.IOException;
import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.Map;

// servlet pe /api/health: spune daca merge serviciul si baza de date (il intreaba tomcat)
public class HealthController extends HttpServlet {
    // numar jocurile si exemplarele tinute; daca baza nu raspunde intorc 503
    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws IOException {
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("service", "catalog-service");
        body.put("server", getServletContext().getServerInfo());
        int status = 200;
        try {
            body.put("games", CatalogContextListener.getGameService(getServletContext()).findAll().size());
            body.put("activeHolds", CatalogContextListener.getHoldService(getServletContext()).countActiveHolds());
            body.put("status", "UP");
            body.put("database", "UP");
        } catch (CatalogException e) {
            status = 503;
            body.put("status", "DOWN");
            body.put("database", "DOWN");
        }
        body.put("time", Instant.now().toString());
        JsonUtil.writeJson(resp, status, body);
    }
}
