package ro.tpjad.cafe.reservation.controller;

import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletResponse;
import ro.tpjad.cafe.reservation.exception.ReservationException;
import ro.tpjad.cafe.reservation.util.JsonUtil;

import java.io.IOException;

// clasa parinte pt controllere (servleti); aici prind erorile ca sa nu repet try/catch peste tot
public abstract class BaseController extends HttpServlet {
    // codul unui request, il scriu ca lambda in controllere
    @FunctionalInterface
    protected interface RequestAction {
        void run() throws ReservationException, IOException;
    }

    // rulez codul requestului; daca apare o eroare o scriu in log si trimit json cu mesajul si codul http
    protected void runAndHandleErrors(HttpServletResponse resp, RequestAction action) throws IOException {
        try {
            action.run();
        } catch (ReservationException e) {
            log("REJECTED (" + e.getStatus() + "): " + e.getMessage());
            JsonUtil.writeError(resp, e.getStatus(), e.getMessage());
        }
    }
}
