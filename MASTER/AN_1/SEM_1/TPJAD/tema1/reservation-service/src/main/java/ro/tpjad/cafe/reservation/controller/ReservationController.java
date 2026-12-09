package ro.tpjad.cafe.reservation.controller;

import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import ro.tpjad.cafe.reservation.config.ReservationContextListener;
import ro.tpjad.cafe.reservation.dto.ReservationRequest;
import ro.tpjad.cafe.reservation.exception.NotFoundException;
import ro.tpjad.cafe.reservation.model.Reservation;
import ro.tpjad.cafe.reservation.service.ReservationService;
import ro.tpjad.cafe.reservation.util.JsonUtil;

import java.io.IOException;

// servlet pe /api/reservations/* (vezi web.xml); aici ajung rezervarile din browser prin tomcat
public class ReservationController extends BaseController {
    // GET ?owner=...: rezervarile unui browser; GET /{cod}: o singura rezervare
    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws IOException {
        ReservationService service = ReservationContextListener.getReservationService(getServletContext());
        runAndHandleErrors(resp, () -> {
            String[] parts = JsonUtil.splitPath(req);
            if (parts.length == 0) {
                JsonUtil.writeJson(resp, 200, service.listByOwner(req.getParameter("owner")));
            } else if (parts.length == 1) {
                JsonUtil.writeJson(resp, 200, service.getByCode(parts[0]));
            } else {
                throw new NotFoundException("Unknown resource");
            }
        });
    }

    // POST: rezervare noua; json-ul il fac ReservationRequest si chem ReservationService
    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp) throws IOException {
        ReservationService service = ReservationContextListener.getReservationService(getServletContext());
        runAndHandleErrors(resp, () -> {
            if (JsonUtil.splitPath(req).length != 0) {
                throw new NotFoundException("Use POST /api/reservations");
            }
            Reservation r = service.createReservation(ReservationRequest.fromJson(JsonUtil.readJsonObject(req)));
            log("CREATED " + r.getCode() + " table=" + r.getTableId() + " game=" + r.getGameId()
                    + " time=" + r.toSlotText());
            resp.setHeader("Location", req.getRequestURI() + "/" + r.getCode());
            JsonUtil.writeJson(resp, 201, r);
        });
    }

    // DELETE /{cod}: anulez rezervarea
    @Override
    protected void doDelete(HttpServletRequest req, HttpServletResponse resp) throws IOException {
        ReservationService service = ReservationContextListener.getReservationService(getServletContext());
        runAndHandleErrors(resp, () -> {
            String[] parts = JsonUtil.splitPath(req);
            if (parts.length != 1) {
                throw new NotFoundException("Use DELETE /api/reservations/{code}");
            }
            Reservation r = service.cancelReservation(parts[0]);
            log("CANCELLED " + r.getCode());
            JsonUtil.writeJson(resp, 200, r);
        });
    }
}
