package ro.tpjad.cafe.catalog.repository;

import ro.tpjad.cafe.catalog.model.Difficulty;
import ro.tpjad.cafe.catalog.model.Game;

import java.sql.Connection;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Statement;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;

// sql pe tabelul catalog.games; conexiunea o primeste de la servicii
public class GameRepository {
    private static final String COLUMNS =
            "id, name, category, icon, min_players, max_players, play_time, difficulty, min_age, copies, description";

    // creez tabelul games daca nu exista (apelat din DatabaseInitializer)
    public void createTable(Connection c) throws SQLException {
        try (Statement st = c.createStatement()) {
            st.execute("CREATE TABLE IF NOT EXISTS catalog.games ("
                    + "id INT PRIMARY KEY, name VARCHAR(80) NOT NULL, category VARCHAR(30) NOT NULL,"
                    + " icon VARCHAR(16) NOT NULL DEFAULT '', min_players INT NOT NULL, max_players INT NOT NULL,"
                    + " play_time INT NOT NULL, difficulty VARCHAR(10) NOT NULL, min_age INT NOT NULL,"
                    + " copies INT NOT NULL CHECK (copies >= 0), description VARCHAR(255) NOT NULL)");
        }
    }

    // cate jocuri sunt in tabel
    public int count(Connection c) throws SQLException {
        try (Statement st = c.createStatement(); ResultSet rs = st.executeQuery("SELECT COUNT(*) FROM catalog.games")) {
            rs.next();
            return rs.getInt(1);
        }
    }

    // pun jocurile in tabel (doar la prima pornire)
    public void insertAll(Connection c, List<Game> games) throws SQLException {
        try (PreparedStatement ps = c.prepareStatement(
                "INSERT INTO catalog.games (" + COLUMNS + ") VALUES (?,?,?,?,?,?,?,?,?,?,?)")) {
            for (Game g : games) {
                ps.setInt(1, g.getId());
                ps.setString(2, g.getName());
                ps.setString(3, g.getCategory());
                ps.setString(4, g.getIcon());
                ps.setInt(5, g.getMinPlayers());
                ps.setInt(6, g.getMaxPlayers());
                ps.setInt(7, g.getPlayTime());
                ps.setString(8, g.getDifficulty().name());
                ps.setInt(9, g.getMinAge());
                ps.setInt(10, g.getCopies());
                ps.setString(11, g.getDescription());
                ps.addBatch();
            }
            ps.executeBatch();
        }
    }

    // un joc dupa id
    public Optional<Game> findById(Connection c, int id) throws SQLException {
        return findOne(c, "SELECT " + COLUMNS + " FROM catalog.games WHERE id = ?", id);
    }

    // un joc dupa id + blochez randul (FOR UPDATE) pana se termina tranzactia; folosit in HoldService
    public Optional<Game> findByIdAndLock(Connection c, int id) throws SQLException {
        return findOne(c, "SELECT " + COLUMNS + " FROM catalog.games WHERE id = ? FOR UPDATE", id);
    }

    // caut jocuri dupa filtre; filtrele null nu intra in sql
    public List<Game> search(Connection c, Integer players, Integer maxTime, Difficulty difficulty, String text)
            throws SQLException {
        StringBuilder sql = new StringBuilder("SELECT " + COLUMNS + " FROM catalog.games WHERE TRUE");
        List<Object> params = new ArrayList<>();
        if (players != null) {
            sql.append(" AND min_players <= ? AND max_players >= ?");
            params.add(players);
            params.add(players);
        }
        if (maxTime != null) {
            sql.append(" AND play_time <= ?");
            params.add(maxTime);
        }
        if (difficulty != null) {
            sql.append(" AND difficulty = ?");
            params.add(difficulty.name());
        }
        if (text != null && !text.isBlank()) {
            sql.append(" AND (name ILIKE ? OR category ILIKE ?)");
            params.add("%" + text.trim() + "%");
            params.add("%" + text.trim() + "%");
        }
        sql.append(" ORDER BY id");
        try (PreparedStatement ps = c.prepareStatement(sql.toString())) {
            for (int i = 0; i < params.size(); i++) {
                ps.setObject(i + 1, params.get(i));
            }
            List<Game> result = new ArrayList<>();
            try (ResultSet rs = ps.executeQuery()) {
                while (rs.next()) result.add(map(rs));
            }
            return result;
        }
    }

    // rulez un select care intoarce un singur joc
    private Optional<Game> findOne(Connection c, String sql, int id) throws SQLException {
        try (PreparedStatement ps = c.prepareStatement(sql)) {
            ps.setInt(1, id);
            try (ResultSet rs = ps.executeQuery()) {
                return rs.next() ? Optional.of(map(rs)) : Optional.empty();
            }
        }
    }

    // transform un rand din baza in obiect Game
    private static Game map(ResultSet rs) throws SQLException {
        return new Game(rs.getInt("id"), rs.getString("name"), rs.getString("category"), rs.getString("icon"),
                rs.getInt("min_players"), rs.getInt("max_players"), rs.getInt("play_time"),
                Difficulty.valueOf(rs.getString("difficulty")), rs.getInt("min_age"), rs.getInt("copies"),
                rs.getString("description"));
    }
}
