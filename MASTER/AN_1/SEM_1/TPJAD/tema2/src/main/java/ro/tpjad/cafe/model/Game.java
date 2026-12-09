package ro.tpjad.cafe.model;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.NamedQuery;
import jakarta.persistence.Table;

// un joc de pe raft = un rand din tabelul games din POSTGRESQL (unitatea gamesPU din persistence.xml)
// reservations.game_id (oracle) arata spre id-ul de aici
@Entity
@Table(name = "games")
@NamedQuery(name = "Game.all", query = "SELECT g FROM Game g ORDER BY g.name")
@NamedQuery(name = "Game.search", query = "SELECT g FROM Game g WHERE LOWER(g.name) LIKE :text"
        + " OR LOWER(g.category) LIKE :text ORDER BY g.name")
public class Game {

    // cheia primara, o genereaza baza de date
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false, length = 80)
    private String name;

    @Column(nullable = false, length = 30)
    private String category;

    @Column(name = "min_players", nullable = false)
    private int minPlayers;

    @Column(name = "max_players", nullable = false)
    private int maxPlayers;

    // durata in minute
    @Column(name = "play_time", nullable = false)
    private int playTime;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 10)
    private Difficulty difficulty;

    // cate exemplare are cafeneaua = cate rezervari pot folosi jocul in acelasi timp
    @Column(nullable = false)
    private int copies;

    @Column(length = 255)
    private String description;

    // constructor gol, cerut de jpa
    public Game() {
    }

    // creez un joc nou (id-ul il pune baza la salvare)
    public Game(String name, String category, int minPlayers, int maxPlayers, int playTime,
                Difficulty difficulty, int copies, String description) {
        this.name = name;
        this.category = category;
        this.minPlayers = minPlayers;
        this.maxPlayers = maxPlayers;
        this.playTime = playTime;
        this.difficulty = difficulty;
        this.copies = copies;
        this.description = description;
    }

    // true daca jocul merge pt un grup de players oameni
    public boolean supportsPlayers(int players) {
        boolean enoughPlayers = players >= minPlayers;
        boolean notTooMany = players <= maxPlayers;
        return enoughPlayers && notTooMany;
    }

    // "2-4", sau "2" daca min == max (pt paginile jsp)
    public String getPlayersText() {
        if (minPlayers == maxPlayers) {
            return String.valueOf(minPlayers);
        } else {
            return minPlayers + "-" + maxPlayers;
        }
    }

    // getteri si setteri

    public Long getId() {
        return id;
    }

    public void setId(Long id) {
        this.id = id;
    }

    public String getName() {
        return name;
    }

    public void setName(String name) {
        this.name = name;
    }

    public String getCategory() {
        return category;
    }

    public void setCategory(String category) {
        this.category = category;
    }

    public int getMinPlayers() {
        return minPlayers;
    }

    public void setMinPlayers(int minPlayers) {
        this.minPlayers = minPlayers;
    }

    public int getMaxPlayers() {
        return maxPlayers;
    }

    public void setMaxPlayers(int maxPlayers) {
        this.maxPlayers = maxPlayers;
    }

    public int getPlayTime() {
        return playTime;
    }

    public void setPlayTime(int playTime) {
        this.playTime = playTime;
    }

    public Difficulty getDifficulty() {
        return difficulty;
    }

    public void setDifficulty(Difficulty difficulty) {
        this.difficulty = difficulty;
    }

    public int getCopies() {
        return copies;
    }

    public void setCopies(int copies) {
        this.copies = copies;
    }

    public String getDescription() {
        return description;
    }

    public void setDescription(String description) {
        this.description = description;
    }
}
