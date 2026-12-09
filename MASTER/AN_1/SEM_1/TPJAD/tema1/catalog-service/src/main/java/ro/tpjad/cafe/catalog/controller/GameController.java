package ro.tpjad.cafe.catalog.controller;

import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import ro.tpjad.cafe.catalog.config.CatalogContextListener;
import ro.tpjad.cafe.catalog.dto.GameDto;
import ro.tpjad.cafe.catalog.dto.HoldRequest;
import ro.tpjad.cafe.catalog.dto.HoldResponse;
import ro.tpjad.cafe.catalog.exception.NotFoundException;
import ro.tpjad.cafe.catalog.model.Difficulty;
import ro.tpjad.cafe.catalog.model.Game;
import ro.tpjad.cafe.catalog.model.TimeSlot;
import ro.tpjad.cafe.catalog.service.GameService;
import ro.tpjad.cafe.catalog.service.HoldService;
import ro.tpjad.cafe.catalog.util.JsonUtil;

import java.io.IOException;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

// servlet pe /api/games/* (vezi web.xml); aici vin requesturile pt jocuri de la tomcat si de la wildfly
public class GameController extends BaseController {
    // GET: lista de jocuri cu filtre sau un singur joc; cere datele de la GameService
    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws IOException {
        GameService games = CatalogContextListener.getGameService(getServletContext());
        runAndHandleErrors(resp, () -> {
            String[] parts = splitPath(req);
            TimeSlot slot = TimeSlot.parse(req.getParameter("slot"));
            if (parts.length == 0) {
                List<GameDto> body = new ArrayList<>();
                for (Game g : games.search(JsonUtil.readIntParam(req, "players"), JsonUtil.readIntParam(req, "maxTime"),
                        Difficulty.parse(req.getParameter("difficulty")), JsonUtil.readStringParam(req, "q"))) {
                    body.add(GameDto.from(g, games.countFreeCopies(g, slot)));
                }
                JsonUtil.writeJson(resp, 200, body);
            } else if (parts.length == 1) {
                Game game = games.getById(parseGameId(parts[0]));
                JsonUtil.writeJson(resp, 200, GameDto.from(game, games.countFreeCopies(game, slot)));
            } else {
                throw new NotFoundException("Unknown resource");
            }
        });
    }

    // POST /api/games/{id}/holds: wildfly cere un exemplar pt o rezervare; il da HoldService
    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp) throws IOException {
        HoldService holds = CatalogContextListener.getHoldService(getServletContext());
        runAndHandleErrors(resp, () -> {
            String[] parts = splitPath(req);
            if (parts.length != 2 || !"holds".equals(parts[1])) {
                throw new NotFoundException("Use POST /api/games/{id}/holds");
            }
            int gameId = parseGameId(parts[0]);
            HoldRequest request = HoldRequest.fromJson(JsonUtil.readJsonObject(req));
            HoldResponse result = holds.holdCopy(gameId, request.slot(), request.code());
            log("HOLD game=" + gameId + " slot=" + request.slot() + " code=" + request.code()
                    + " remaining=" + result.remainingCopies());
            JsonUtil.writeJson(resp, 201, result);
        });
    }

    // DELETE /api/games/{id}/holds/{cod}: wildfly da exemplarul inapoi (la anulare)
    @Override
    protected void doDelete(HttpServletRequest req, HttpServletResponse resp) throws IOException {
        HoldService holds = CatalogContextListener.getHoldService(getServletContext());
        runAndHandleErrors(resp, () -> {
            String[] parts = splitPath(req);
            if (parts.length != 3 || !"holds".equals(parts[1])) {
                throw new NotFoundException("Use DELETE /api/games/{id}/holds/{code}");
            }
            int gameId = parseGameId(parts[0]);
            holds.releaseCopy(gameId, parts[2]);
            log("RELEASE game=" + gameId + " code=" + parts[2]);
            JsonUtil.writeJson(resp, 200, Map.of("released", true, "gameId", gameId, "code", parts[2]));
        });
    }
}
