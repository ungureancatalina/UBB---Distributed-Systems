package ro.tpjad.cafe.catalog.controller;

import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import ro.tpjad.cafe.catalog.exception.BadRequestException;
import ro.tpjad.cafe.catalog.exception.CatalogException;
import ro.tpjad.cafe.catalog.util.JsonUtil;

import java.io.IOException;

// clasa parinte pt controllere (servleti); aici prind erorile ca sa nu repet try/catch peste tot
public abstract class BaseController extends HttpServlet {
    // codul unui request, il scriu ca lambda in controllere
    @FunctionalInterface
    protected interface RequestAction {
        void run() throws CatalogException, IOException;
    }

    // rulez codul requestului; daca apare o eroare trimit inapoi json cu mesajul si codul http (400, 404, 409, 503)
    protected void runAndHandleErrors(HttpServletResponse resp, RequestAction action) throws IOException {
        try {
            action.run();
        } catch (CatalogException e) {
            JsonUtil.writeError(resp, e.getStatus(), e.getMessage());
        } catch (IllegalArgumentException e) {
            JsonUtil.writeError(resp, 400, e.getMessage());
        }
    }

    // imparte calea de dupa servlet in bucati, ex. /3/holds -> [3, holds]
    protected static String[] splitPath(HttpServletRequest req) {
        String path = req.getPathInfo();
        if (path == null || path.equals("/")) {
            return new String[0];
        }
        return path.substring(1).split("/");
    }

    // transforma id-ul din cale in numar, altfel eroare 400
    protected static int parseGameId(String text) throws BadRequestException {
        try {
            return Integer.parseInt(text);
        } catch (NumberFormatException e) {
            throw new BadRequestException("Game id must be a number: " + text);
        }
    }
}
