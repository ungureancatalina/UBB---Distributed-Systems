package ro.tpjad.cafe.catalog.repository;

import ro.tpjad.cafe.catalog.model.Hold;
import ro.tpjad.cafe.catalog.model.TimeSlot;

import java.sql.Connection;
import java.sql.Date;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Statement;
import java.sql.Time;
import java.util.ArrayList;
import java.util.List;

// sql pe tabelul catalog.holds (exemplarele tinute pt rezervari)
public class HoldRepository {
    private static final String UNIQUE_VIOLATION = "23505";

    // creez tabelul holds daca nu exista
    public void createTable(Connection c) throws SQLException {
        try (Statement st = c.createStatement()) {
            st.execute("CREATE TABLE IF NOT EXISTS catalog.holds ("
                    + "code VARCHAR(20) PRIMARY KEY, game_id INT NOT NULL REFERENCES catalog.games(id),"
                    + " day DATE NOT NULL, start_time TIME NOT NULL, end_time TIME NOT NULL)");
            st.execute("CREATE INDEX IF NOT EXISTS holds_game_day ON catalog.holds (game_id, day)");
        }
    }

    // exemplarele tinute din jocul asta care se suprapun cu intervalul
    public List<TimeSlot> findOverlappingHolds(Connection c, int gameId, TimeSlot slot) throws SQLException {
        List<TimeSlot> result = new ArrayList<>();
        // doua intervale se suprapun cand fiecare incepe inainte sa se termine celalalt
        try (PreparedStatement ps = c.prepareStatement("SELECT start_time, end_time FROM catalog.holds"
                + " WHERE game_id = ? AND day = ? AND start_time < ? AND end_time > ?")) {
            ps.setInt(1, gameId);
            ps.setDate(2, Date.valueOf(slot.getDate()));
            ps.setTime(3, Time.valueOf(slot.getEnd()));
            ps.setTime(4, Time.valueOf(slot.getStart()));
            try (ResultSet rs = ps.executeQuery()) {
                while (rs.next()) {
                    result.add(new TimeSlot(slot.getDate(), rs.getTime(1).toLocalTime(), rs.getTime(2).toLocalTime()));
                }
            }
        }
        return result;
    }

    // salvez un exemplar tinut
    public void insert(Connection c, Hold hold) throws SQLException {
        try (PreparedStatement ps = c.prepareStatement(
                "INSERT INTO catalog.holds (code, game_id, day, start_time, end_time) VALUES (?,?,?,?,?)")) {
            ps.setString(1, hold.getCode());
            ps.setInt(2, hold.getGameId());
            ps.setDate(3, Date.valueOf(hold.getSlot().getDate()));
            ps.setTime(4, Time.valueOf(hold.getSlot().getStart()));
            ps.setTime(5, Time.valueOf(hold.getSlot().getEnd()));
            ps.executeUpdate();
        }
    }

    // sterg exemplarul tinut (la anularea rezervarii)
    public boolean delete(Connection c, int gameId, String code) throws SQLException {
        try (PreparedStatement ps = c.prepareStatement("DELETE FROM catalog.holds WHERE game_id = ? AND code = ?")) {
            ps.setInt(1, gameId);
            ps.setString(2, code);
            return ps.executeUpdate() == 1;
        }
    }

    // cate exemplare sunt tinute in total (pt health)
    public int count(Connection c) throws SQLException {
        try (Statement st = c.createStatement(); ResultSet rs = st.executeQuery("SELECT COUNT(*) FROM catalog.holds")) {
            rs.next();
            return rs.getInt(1);
        }
    }

    // true daca eroarea e cod duplicat (rezervarea are deja un exemplar)
    public static boolean isDuplicateKeyError(SQLException e) {
        return UNIQUE_VIOLATION.equals(e.getSQLState());
    }
}
