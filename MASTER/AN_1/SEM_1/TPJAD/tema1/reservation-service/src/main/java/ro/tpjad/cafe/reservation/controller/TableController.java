package ro.tpjad.cafe.reservation.controller;

import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import ro.tpjad.cafe.reservation.config.ReservationContextListener;
import ro.tpjad.cafe.reservation.service.TableService;
import ro.tpjad.cafe.reservation.util.JsonUtil;

import java.io.IOException;

// servlet pe /api/tables: mesele si programul cafenelei
public class TableController extends BaseController {
    // fara data: toate mesele; cu data si ore: care mese sunt libere atunci
    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws IOException {
        TableService service = ReservationContextListener.getTableService(getServletContext());
        runAndHandleErrors(resp, () -> {
            String date = req.getParameter("date");
            if (date == null) {
                JsonUtil.writeJson(resp, 200, service.getAllTables());
            } else {
                JsonUtil.writeJson(resp, 200, service.getTableAvailability(date, req.getParameter("start"), req.getParameter("end")));
            }
        });
    }
}
