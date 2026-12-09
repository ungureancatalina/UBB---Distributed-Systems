package ro.tpjad.cafe.catalog.controller;

import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import ro.tpjad.cafe.catalog.config.CatalogContextListener;
import ro.tpjad.cafe.catalog.dto.RecommendationDto;
import ro.tpjad.cafe.catalog.model.Difficulty;
import ro.tpjad.cafe.catalog.model.Recommendation;
import ro.tpjad.cafe.catalog.model.TimeSlot;
import ro.tpjad.cafe.catalog.service.RecommendationService;
import ro.tpjad.cafe.catalog.util.JsonUtil;

import java.io.IOException;
import java.util.ArrayList;
import java.util.List;

// servlet pe /api/recommend: recomandari de jocuri
public class RecommendationController extends BaseController {
    // citesc jucatorii, timpul si dificultatea din url si cer recomandarile de la RecommendationService
    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws IOException {
        RecommendationService service = CatalogContextListener.getRecommendationService(getServletContext());
        runAndHandleErrors(resp, () -> {
            List<Recommendation> found = service.recommendGames(JsonUtil.readIntParam(req, "players"), JsonUtil.readIntParam(req, "time"),
                    Difficulty.parse(req.getParameter("difficulty")), TimeSlot.parse(req.getParameter("slot")),
                    JsonUtil.readIntParam(req, "limit"));
            List<RecommendationDto> body = new ArrayList<>();
            for (Recommendation r : found) {
                body.add(RecommendationDto.from(r));
            }
            JsonUtil.writeJson(resp, 200, body);
        });
    }
}
