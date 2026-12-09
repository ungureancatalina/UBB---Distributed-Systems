package ro.tpjad.cafe.controller;

import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import ro.tpjad.cafe.exception.BadRequestException;
import ro.tpjad.cafe.exception.CafeException;
import ro.tpjad.cafe.util.FormUtil;

import java.io.IOException;

// clasa parinte pt GameController, MemberController si ReservationController (servleti, declarati in web.xml)
// aici e tot ce au comun cele 3 pagini CRUD, ca sa nu repet codul:
//   GET  /x                      -> lista            GET  /x?action=new        -> formular gol
//   GET  /x?action=edit&id=N     -> formular plin    POST /x  action=save       -> create / update
//   POST /x  action=delete&id=N  -> delete
// dupa un POST reusit fac redirect la lista (Post/Redirect/Get) si afisez un mesaj verde
public abstract class BaseController extends HttpServlet {

    // pagina cu lista (READ)
    protected abstract void showList(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException;

    // pagina cu formularul; id == null inseamna rand nou
    protected abstract void showForm(HttpServletRequest req, HttpServletResponse resp, Long id)
            throws CafeException, ServletException, IOException;

    // citesc formularul si salvez (CREATE / UPDATE); intorc mesajul verde
    protected abstract String save(HttpServletRequest req) throws CafeException;

    // sterg randul (DELETE); intorc mesajul verde
    protected abstract String delete(long id) throws CafeException;

    // reafisez formularul cu valorile scrise de utilizator, dupa o salvare esuata
    protected abstract void showFormAgain(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException;

    // GET: lista sau formularul, dupa parametrul action
    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        String action = req.getParameter("action");
        try {
            if ("new".equals(action)) {
                showForm(req, resp, null);
            } else if ("edit".equals(action)) {
                Long id = FormUtil.readId(req, "id");
                if (id == null) {
                    throw new BadRequestException("Missing id");
                }
                showForm(req, resp, id);
            } else {
                showList(req, resp);
            }
        } catch (CafeException e) {
            log("REJECTED (" + e.getStatus() + "): " + e.getMessage());
            FormUtil.setFlashError(req, e.getMessage());
            resp.sendRedirect(listUrl(req));
        }
    }

    // POST: salvare (action=save) sau stergere (action=delete)
    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        req.setCharacterEncoding("UTF-8");
        if ("delete".equals(req.getParameter("action"))) {
            try {
                Long id = FormUtil.readId(req, "id");
                if (id == null) {
                    throw new BadRequestException("Missing id");
                }
                String message = delete(id);
                FormUtil.setFlash(req, message);
            } catch (CafeException e) {
                log("REJECTED (" + e.getStatus() + "): " + e.getMessage());
                FormUtil.setFlashError(req, e.getMessage());
            } catch (RuntimeException e) {
                // eroare de la baza de date, impachetata de wildfly
                FormUtil.setFlashError(req, "Database error: " + FormUtil.rootMessage(e));
            }
            resp.sendRedirect(listUrl(req));
            return;
        }
        try {
            String message = save(req);
            FormUtil.setFlash(req, message);
            resp.sendRedirect(listUrl(req));
        } catch (CafeException e) {
            log("REJECTED (" + e.getStatus() + "): " + e.getMessage());
            req.setAttribute("error", e.getMessage());
            showFormAgain(req, resp);
        } catch (RuntimeException e) {
            req.setAttribute("error", "Database error: " + FormUtil.rootMessage(e));
            showFormAgain(req, resp);
        }
    }

    // trimit la pagina jsp din WEB-INF/jsp (de acolo nu se pot deschide direct din browser)
    protected void render(HttpServletRequest req, HttpServletResponse resp, String page)
            throws ServletException, IOException {
        FormUtil.moveFlashToRequest(req);
        req.getRequestDispatcher("/WEB-INF/jsp/" + page).forward(req, resp);
    }

    // adresa listei, ex. /dicecoffee/games
    private static String listUrl(HttpServletRequest req) {
        return req.getContextPath() + req.getServletPath();
    }
}
