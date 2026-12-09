package ro.tpjad.cafe.catalog.model;

// dificultatea unui joc
public enum Difficulty {
    EASY, MEDIUM, HARD;

    // din text (ex. "easy") in EASY / MEDIUM / HARD; null daca textul e gol
    public static Difficulty parse(String text) {
        if (text == null || text.isBlank()) {
            return null;
        }
        try {
            return Difficulty.valueOf(text.trim().toUpperCase());
        } catch (IllegalArgumentException e) {
            throw new IllegalArgumentException("Unknown difficulty '" + text + "' (use EASY, MEDIUM or HARD)");
        }
    }
}
