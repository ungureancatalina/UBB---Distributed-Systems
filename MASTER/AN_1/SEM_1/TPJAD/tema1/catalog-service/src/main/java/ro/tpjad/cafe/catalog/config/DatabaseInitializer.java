package ro.tpjad.cafe.catalog.config;

import ro.tpjad.cafe.catalog.model.Difficulty;
import ro.tpjad.cafe.catalog.model.Game;
import ro.tpjad.cafe.catalog.repository.GameRepository;
import ro.tpjad.cafe.catalog.repository.HoldRepository;

import java.sql.Connection;
import java.sql.SQLException;
import java.sql.Statement;
import java.util.List;

// la prima pornire creeaza schema catalog, tabelele si pune cele 16 jocuri
public final class DatabaseInitializer {
    private static final List<Game> GAMES = List.of(
            new Game(1, "Catan", "Strategy", "", 3, 4, 90, Difficulty.MEDIUM, 10, 2,
                    "Trade, build and settle the island of Catan."),
            new Game(2, "Ticket to Ride", "Family", "", 2, 5, 60, Difficulty.EASY, 8, 2,
                    "Collect train cards and claim railway routes across the map."),
            new Game(3, "Codenames", "Party", "", 4, 8, 15, Difficulty.EASY, 10, 3,
                    "Two rival spymasters give one-word clues to find their agents."),
            new Game(4, "Azul", "Abstract", "", 2, 4, 40, Difficulty.EASY, 8, 2,
                    "Draft colourful tiles to decorate the walls of the royal palace."),
            new Game(5, "Carcassonne", "Family", "", 2, 5, 45, Difficulty.EASY, 7, 2,
                    "Lay tiles to build cities, roads and monasteries."),
            new Game(6, "Pandemic", "Cooperative", "", 2, 4, 45, Difficulty.MEDIUM, 8, 1,
                    "Work together to stop four diseases from spreading worldwide."),
            new Game(7, "Splendor", "Strategy", "", 2, 4, 30, Difficulty.EASY, 10, 2,
                    "Collect gems and buy developments as a Renaissance merchant."),
            new Game(8, "7 Wonders", "Strategy", "", 3, 7, 30, Difficulty.MEDIUM, 10, 1,
                    "Draft cards to grow an ancient civilisation over three ages."),
            new Game(9, "Dixit", "Party", "", 3, 8, 30, Difficulty.EASY, 8, 1,
                    "Tell stories about dreamlike pictures and guess the right one."),
            new Game(10, "Wingspan", "Strategy", "", 1, 5, 70, Difficulty.MEDIUM, 10, 1,
                    "Attract birds to your wildlife preserves in this engine builder."),
            new Game(11, "Terraforming Mars", "Strategy", "", 1, 5, 120, Difficulty.HARD, 12, 1,
                    "Compete as corporations to make Mars habitable."),
            new Game(12, "Gloomhaven: Jaws of the Lion", "Cooperative", "", 1, 4, 120, Difficulty.HARD, 14, 1,
                    "Tactical dungeon-crawling campaign with legacy elements."),
            new Game(13, "Exploding Kittens", "Party", "", 2, 5, 15, Difficulty.EASY, 7, 3,
                    "Russian roulette with cards - and kittens."),
            new Game(14, "King of Tokyo", "Family", "", 2, 6, 30, Difficulty.EASY, 8, 2,
                    "Roll dice as giant monsters fighting to rule Tokyo."),
            new Game(15, "Chess", "Abstract", "", 2, 2, 45, Difficulty.HARD, 6, 4,
                    "The classic game of kings and checkmates."),
            new Game(16, "Patchwork", "Abstract", "", 2, 2, 30, Difficulty.EASY, 8, 1,
                    "Two-player puzzle duel to sew the most beautiful quilt."));

    private DatabaseInitializer() {
    }

    // apelat din CatalogContextListener; tabelele le creeaza GameRepository si HoldRepository
    public static void createTablesAndSeedData(DatabaseConnection db, GameRepository games, HoldRepository holds) throws SQLException {
        try (Connection c = db.openConnection(); Statement st = c.createStatement()) {
            st.execute("CREATE SCHEMA IF NOT EXISTS catalog");
            games.createTable(c);
            holds.createTable(c);
            if (games.count(c) == 0) {
                games.insertAll(c, GAMES);
            }
        }
    }
}
