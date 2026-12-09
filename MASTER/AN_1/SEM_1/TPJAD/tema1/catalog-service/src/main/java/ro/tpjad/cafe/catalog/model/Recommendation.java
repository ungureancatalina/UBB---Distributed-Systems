package ro.tpjad.cafe.catalog.model;

import java.util.List;

// un joc recomandat, cu scorul si motivele (calculat in RecommendationService)
public class Recommendation {
    private final Game game;
    private final int score;
    private final List<String> reasons;

    // creez recomandarea
    public Recommendation(Game game, int score, List<String> reasons) {
        this.game = game;
        this.score = score;
        this.reasons = reasons;
    }

    // getteri
    public Game getGame() { return game; }
    public int getScore() { return score; }
    public List<String> getReasons() { return reasons; }
}
