package ro.tpjad.cafe.catalog.model;

// un joc din catalog (un rand din tabelul catalog.games)
public class Game {
    private final int id;
    private final String name;
    private final String category;
    private final String icon;
    private final int minPlayers;
    private final int maxPlayers;
    private final int playTime;
    private final Difficulty difficulty;
    private final int minAge;
    private final int copies;
    private final String description;

    // creez jocul cu toate datele lui
    public Game(int id, String name, String category, String icon, int minPlayers, int maxPlayers,
                int playTime, Difficulty difficulty, int minAge, int copies, String description) {
        this.id = id;
        this.name = name;
        this.category = category;
        this.icon = icon;
        this.minPlayers = minPlayers;
        this.maxPlayers = maxPlayers;
        this.playTime = playTime;
        this.difficulty = difficulty;
        this.minAge = minAge;
        this.copies = copies;
        this.description = description;
    }

    // true daca jocul merge pt atatia jucatori
    public boolean supportsPlayers(int players) {
        return players >= minPlayers && players <= maxPlayers;
    }

    // getteri
    public int getId() { return id; }
    public String getName() { return name; }
    public String getCategory() { return category; }
    public String getIcon() { return icon; }
    public int getMinPlayers() { return minPlayers; }
    public int getMaxPlayers() { return maxPlayers; }
    public int getPlayTime() { return playTime; }
    public Difficulty getDifficulty() { return difficulty; }
    public int getMinAge() { return minAge; }
    public int getCopies() { return copies; }
    public String getDescription() { return description; }
}
