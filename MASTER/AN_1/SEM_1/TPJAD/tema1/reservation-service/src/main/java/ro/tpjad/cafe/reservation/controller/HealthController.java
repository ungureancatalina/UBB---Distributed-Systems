package ro.tpjad.cafe.reservation.controller;

import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import ro.tpjad.cafe.reservation.config.ReservationContextListener;
import ro.tpjad.cafe.reservation.exception.ReservationException;
import ro.tpjad.cafe.reservation.service.ReservationService;
import ro.tpjad.cafe.reservation.util.JsonUtil;

import java.io.IOException;
import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.Map;

// servlet pe /api/health: starea serviciului, a bazei si daca vad jetty-ul
public class HealthController extends HttpServlet {
    // numar rezervarile si incerc sa contactez jetty; daca baza nu merge intorc 503
    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws IOException {
        ReservationService service = ReservationContextListener.getReservationService(getServletContext());
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("service", "reservation-service");
        body.put("server", getServletContext().getServerInfo());
        int status = 200;
        try {
            body.put("reservations", service.countReservations());
            body.put("status", "UP");
            body.put("database", "UP");
        } catch (ReservationException e) {
            status = 503;
            body.put("status", "DOWN");
            body.put("database", "DOWN");
        }
        body.put("catalogUrl", service.getCatalog().getBaseUrl());
        boolean catalogUp;
        try {
            service.getCatalog().checkHealth();
            catalogUp = true;
        } catch (ReservationException e) {
            catalogUp = false;
        }
        body.put("catalogReachable", catalogUp);
        body.put("time", Instant.now().toString());
        JsonUtil.writeJson(resp, status, body);
    }
}
