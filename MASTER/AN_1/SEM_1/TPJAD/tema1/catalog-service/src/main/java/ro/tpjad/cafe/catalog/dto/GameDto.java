package ro.tpjad.cafe.catalog.dto;

import ro.tpjad.cafe.catalog.model.Difficulty;
import ro.tpjad.cafe.catalog.model.Game;

// ce trimit in json pt un joc (ajunge in pagina prin tomcat, sau la wildfly)
public record GameDto(int id, String name, String category, int minPlayers, int maxPlayers, int playTime,
                      Difficulty difficulty, int minAge, int copies, int availableCopies, String description) {
    // fac dto-ul din obiectul Game + cate exemplare sunt libere
    public static GameDto from(Game g, int availableCopies) {
        return new GameDto(g.getId(), g.getName(), g.getCategory(), g.getMinPlayers(), g.getMaxPlayers(),
                g.getPlayTime(), g.getDifficulty(), g.getMinAge(), g.getCopies(), availableCopies,
                g.getDescription());
    }
}
