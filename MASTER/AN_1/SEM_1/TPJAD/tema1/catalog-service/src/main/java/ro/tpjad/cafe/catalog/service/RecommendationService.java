package ro.tpjad.cafe.catalog.service;

import ro.tpjad.cafe.catalog.exception.BadRequestException;
import ro.tpjad.cafe.catalog.exception.CatalogException;
import ro.tpjad.cafe.catalog.model.Difficulty;
import ro.tpjad.cafe.catalog.model.Game;
import ro.tpjad.cafe.catalog.model.Recommendation;
import ro.tpjad.cafe.catalog.model.TimeSlot;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

// calculeaza recomandarile: scor din 100 pt fiecare joc potrivit
public class RecommendationService {
    private static final int DEFAULT_LIMIT = 5;

    private final GameService games;

    // foloseste GameService ca sa caute jocurile
    public RecommendationService(GameService games) {
        this.games = games;
    }

    // verific datele, apoi dau scor: 50 jucatori + pana la 30 durata + pana la 20 dificultate, si sortez
    public List<Recommendation> recommendGames(Integer players, Integer time, Difficulty difficulty, TimeSlot slot,
                                          Integer limit) throws CatalogException {
        if (players == null || time == null) {
            throw new BadRequestException("Parameters 'players' and 'time' are required");
        }
        if (players < 1 || players > 12) {
            throw new BadRequestException("'players' must be between 1 and 12");
        }
        if (time < 5 || time > 300) {
            throw new BadRequestException("'time' must be between 5 and 300 minutes");
        }

        List<Recommendation> result = new ArrayList<>();
        for (Game g : games.search(players, null, null, null)) {
            if (slot != null && games.countFreeCopies(g, slot) <= 0) continue;

            List<String> reasons = new ArrayList<>();
            int score = 50;
            reasons.add("Works for " + players + " players");

            int diff = Math.abs(g.getPlayTime() - time);
            score += Math.max(0, 30 - diff / 3);
            if (diff <= 15) reasons.add("Fits your " + time + " min (" + g.getPlayTime() + " min)");
            else if (g.getPlayTime() > time) reasons.add("Longer than wanted (" + g.getPlayTime() + " min)");
            else reasons.add("Quick game (" + g.getPlayTime() + " min)");

            if (difficulty == null) {
                score += 10;
            } else if (difficulty == g.getDifficulty()) {
                score += 20;
                reasons.add("Exactly " + difficulty.name().toLowerCase());
            } else if (Math.abs(difficulty.ordinal() - g.getDifficulty().ordinal()) == 1) {
                score += 10;
                reasons.add("Close difficulty (" + g.getDifficulty().name().toLowerCase() + ")");
            }
            result.add(new Recommendation(g, score, reasons));
        }
        result.sort(Comparator.comparingInt(Recommendation::getScore).reversed()
                .thenComparing(r -> r.getGame().getName()));
        int max = limit == null ? DEFAULT_LIMIT : limit;
        return result.size() > max ? result.subList(0, max) : result;
    }
}
