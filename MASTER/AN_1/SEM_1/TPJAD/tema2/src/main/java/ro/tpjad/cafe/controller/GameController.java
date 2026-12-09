package ro.tpjad.cafe.controller;

import jakarta.ejb.EJB;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import ro.tpjad.cafe.exception.CafeException;
import ro.tpjad.cafe.model.Difficulty;
import ro.tpjad.cafe.model.Game;
import ro.tpjad.cafe.service.GameService;
import ro.tpjad.cafe.util.FormUtil;

import java.io.IOException;

// servlet pe /games (vezi web.xml): CRUD pt jocurile din POSTGRESQL; paginile games.jsp si game-form.jsp
public class GameController extends BaseController {

    // ejb-ul cu logica jocurilor, il injecteaza wildfly
    @EJB
    private GameService gameService;

    // lista de jocuri, cu cautare dupa ?q=
    @Override
    protected void showList(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        String q = FormUtil.readText(req, "q");
        req.setAttribute("q", q);
        req.setAttribute("games", gameService.listGames(q));
        render(req, resp, "games.jsp");
    }

    // formular gol (joc nou) sau completat cu jocul din baza
    @Override
    protected void showForm(HttpServletRequest req, HttpServletResponse resp, Long id)
            throws CafeException, ServletException, IOException {
        Game game;
        if (id == null) {
            // joc nou: formular cu cateva valori de pornire
            game = new Game("", "", 2, 4, 60, Difficulty.EASY, 1, "");
        } else {
            // joc existent: il iau din baza
            game = gameService.getGame(id);
        }
        req.setAttribute("game", game);
        showFormAgain(req, resp);
    }

    // citesc campurile din game-form.jsp si salvez jocul
    @Override
    protected String save(HttpServletRequest req) throws CafeException {
        Game game = new Game();
        req.setAttribute("game", game);       // daca salvarea esueaza, formularul arata ce a scris utilizatorul
        game.setId(FormUtil.readId(req, "id"));
        game.setName(FormUtil.readText(req, "name"));
        game.setCategory(FormUtil.readText(req, "category"));
        game.setDescription(FormUtil.readText(req, "description"));
        game.setDifficulty(FormUtil.readEnum(req, "difficulty", Difficulty.class, "Difficulty"));
        game.setMinPlayers(FormUtil.readInt(req, "minPlayers", "Min. players"));
        game.setMaxPlayers(FormUtil.readInt(req, "maxPlayers", "Max. players"));
        game.setPlayTime(FormUtil.readInt(req, "playTime", "Play time"));
        game.setCopies(FormUtil.readInt(req, "copies", "Copies"));

        boolean isNew = game.getId() == null;
        Game saved = gameService.saveGame(game);

        String whatHappened;
        if (isNew) {
            whatHappened = "added";
        } else {
            whatHappened = "updated";
        }
        return "Game \"" + saved.getName() + "\" " + whatHappened + " (id " + saved.getId() + ")";
    }

    // sterg jocul (GameService refuza daca are rezervari)
    @Override
    protected String delete(long id) throws CafeException {
        Game game = gameService.getGame(id);
        String name = game.getName();
        gameService.deleteGame(id);
        return "Game \"" + name + "\" deleted";
    }

    // afisez game-form.jsp
    @Override
    protected void showFormAgain(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        req.setAttribute("difficulties", Difficulty.values());
        render(req, resp, "game-form.jsp");
    }
}
