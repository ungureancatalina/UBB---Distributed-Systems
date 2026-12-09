package ro.tpjad.cafe.reservation.repository;

import ro.tpjad.cafe.reservation.model.Reservation;
import ro.tpjad.cafe.reservation.model.TimeRange;

import java.sql.Connection;
import java.sql.Date;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Statement;
import java.sql.Time;
import java.sql.Timestamp;
import java.time.LocalDateTime;
import java.time.LocalTime;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Optional;
import java.util.Set;

// sql pe tabelul booking.reservations; conexiunea o primeste de la servicii
public class ReservationRepository {
    private static final String SELECT =
            "SELECT r.code, r.customer_name, r.day, r.start_time, r.end_time, r.players, r.table_id, t.name,"
            + " r.game_id, r.game_name, r.created_at, r.owner_id"
            + " FROM booking.reservations r JOIN booking.cafe_tables t ON t.id = r.table_id";

    // creez tabelul reservations daca nu exista
    public void createTable(Connection c) throws SQLException {
        try (Statement st = c.createStatement()) {
            st.execute("CREATE TABLE IF NOT EXISTS booking.reservations ("
                    + "code VARCHAR(20) PRIMARY KEY, owner_id VARCHAR(64) NOT NULL, customer_name VARCHAR(60) NOT NULL,"
                    + " day DATE NOT NULL, start_time TIME NOT NULL, end_time TIME NOT NULL, players INT NOT NULL,"
                    + " table_id INT NOT NULL REFERENCES booking.cafe_tables(id), game_id INT NOT NULL,"
                    + " game_name VARCHAR(80) NOT NULL, created_at TIMESTAMP NOT NULL DEFAULT now())");
            st.execute("CREATE INDEX IF NOT EXISTS reservations_owner ON booking.reservations (owner_id)");
            st.execute("CREATE INDEX IF NOT EXISTS reservations_table_day ON booking.reservations (table_id, day)");
        }
    }

    // o rezervare a mesei care se suprapune cu intervalul (daca exista, masa e ocupata)
    public Optional<TimeRange> findOverlappingReservation(Connection c, int tableId, TimeRange range) throws SQLException {
        // doua intervale se suprapun cand fiecare incepe inainte sa se termine celalalt
        try (PreparedStatement ps = c.prepareStatement("SELECT start_time, end_time FROM booking.reservations"
                + " WHERE table_id = ? AND day = ? AND start_time < ? AND end_time > ? LIMIT 1")) {
            ps.setInt(1, tableId);
            ps.setDate(2, Date.valueOf(range.day()));
            ps.setTime(3, Time.valueOf(range.end()));
            ps.setTime(4, Time.valueOf(range.start()));
            try (ResultSet rs = ps.executeQuery()) {
                return rs.next()
                        ? Optional.of(new TimeRange(range.day(), rs.getTime(1).toLocalTime(), rs.getTime(2).toLocalTime()))
                        : Optional.empty();
            }
        }
    }

    // id-urile meselor ocupate in interval (pt pagina de rezervare)
    public Set<Integer> findBusyTableIds(Connection c, TimeRange range) throws SQLException {
        Set<Integer> busy = new HashSet<>();
        try (PreparedStatement ps = c.prepareStatement(
                "SELECT DISTINCT table_id FROM booking.reservations WHERE day = ? AND start_time < ? AND end_time > ?")) {
            ps.setDate(1, Date.valueOf(range.day()));
            ps.setTime(2, Time.valueOf(range.end()));
            ps.setTime(3, Time.valueOf(range.start()));
            try (ResultSet rs = ps.executeQuery()) {
                while (rs.next()) busy.add(rs.getInt(1));
            }
        }
        return busy;
    }

    // salvez rezervarea
    public void insert(Connection c, Reservation r) throws SQLException {
        try (PreparedStatement ps = c.prepareStatement("INSERT INTO booking.reservations (code, owner_id,"
                + " customer_name, day, start_time, end_time, players, table_id, game_id, game_name, created_at)"
                + " VALUES (?,?,?,?,?,?,?,?,?,?,?)")) {
            ps.setString(1, r.getCode());
            ps.setString(2, r.getOwnerId());
            ps.setString(3, r.getCustomerName());
            ps.setDate(4, Date.valueOf(r.getDate()));
            ps.setTime(5, Time.valueOf(LocalTime.parse(r.getStart())));
            ps.setTime(6, Time.valueOf(LocalTime.parse(r.getEnd())));
            ps.setInt(7, r.getPlayers());
            ps.setInt(8, r.getTableId());
            ps.setInt(9, r.getGameId());
            ps.setString(10, r.getGameName());
            ps.setTimestamp(11, Timestamp.valueOf(LocalDateTime.parse(r.getCreatedAt())));
            ps.executeUpdate();
        }
    }

    // o rezervare dupa cod
    public Optional<Reservation> findByCode(Connection c, String code) throws SQLException {
        try (PreparedStatement ps = c.prepareStatement(SELECT + " WHERE r.code = ?")) {
            ps.setString(1, code.toUpperCase());
            try (ResultSet rs = ps.executeQuery()) {
                return rs.next() ? Optional.of(map(rs)) : Optional.empty();
            }
        }
    }

    // rezervarile unui browser (sau toate, daca ownerId e null)
    public List<Reservation> findByOwner(Connection c, String ownerId) throws SQLException {
        String sql = SELECT + (ownerId == null ? "" : " WHERE r.owner_id = ?") + " ORDER BY r.day, r.start_time";
        try (PreparedStatement ps = c.prepareStatement(sql)) {
            if (ownerId != null) ps.setString(1, ownerId);
            List<Reservation> result = new ArrayList<>();
            try (ResultSet rs = ps.executeQuery()) {
                while (rs.next()) result.add(map(rs));
            }
            return result;
        }
    }

    // sterg rezervarea
    public void delete(Connection c, String code) throws SQLException {
        try (PreparedStatement ps = c.prepareStatement("DELETE FROM booking.reservations WHERE code = ?")) {
            ps.setString(1, code);
            ps.executeUpdate();
        }
    }

    // cate rezervari sunt (pt health)
    public int count(Connection c) throws SQLException {
        try (Statement st = c.createStatement();
             ResultSet rs = st.executeQuery("SELECT COUNT(*) FROM booking.reservations")) {
            rs.next();
            return rs.getInt(1);
        }
    }

    // transform un rand din baza in Reservation
    private static Reservation map(ResultSet rs) throws SQLException {
        return new Reservation(rs.getString(1), rs.getString(2), rs.getDate(3).toString(),
                hhmm(rs.getTime(4)), hhmm(rs.getTime(5)), rs.getInt(6), rs.getInt(7), rs.getString(8),
                rs.getInt(9), rs.getString(10), rs.getTimestamp(11).toLocalDateTime().toString(), rs.getString(12));
    }

    // ora fara secunde, ex. 18:00
    private static String hhmm(Time t) {
        return t.toLocalTime().toString();
    }
}
