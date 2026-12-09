package ro.tpjad.cafe.catalog.dto;

import ro.tpjad.cafe.catalog.model.Difficulty;
import ro.tpjad.cafe.catalog.model.Recommendation;

import java.util.List;

// ce trimit in json pt un joc recomandat
public record RecommendationDto(int gameId, String name, int playTime, Difficulty difficulty, int score,
                                List<String> reasons) {
    // fac dto-ul din Recommendation
    public static RecommendationDto from(Recommendation r) {
        return new RecommendationDto(r.getGame().getId(), r.getGame().getName(), r.getGame().getPlayTime(),
                r.getGame().getDifficulty(), r.getScore(), r.getReasons());
    }
}
