package ro.tpjad.cafe.reservation.repository;

import ro.tpjad.cafe.reservation.model.CafeTable;

import java.sql.Connection;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Statement;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;

// sql pe tabelul booking.cafe_tables; conexiunea o primeste de la servicii
public class TableRepository {
    // creez tabelul cafe_tables daca nu exista
    public void createTable(Connection c) throws SQLException {
        try (Statement st = c.createStatement()) {
            st.execute("CREATE TABLE IF NOT EXISTS booking.cafe_tables ("
                    + "id INT PRIMARY KEY, name VARCHAR(30) NOT NULL, seats INT NOT NULL CHECK (seats > 0))");
        }
    }

    // cate mese sunt in tabel
    public int count(Connection c) throws SQLException {
        try (Statement st = c.createStatement();
             ResultSet rs = st.executeQuery("SELECT COUNT(*) FROM booking.cafe_tables")) {
            rs.next();
            return rs.getInt(1);
        }
    }

    // pun mesele in tabel (doar la prima pornire)
    public void insertAll(Connection c, List<CafeTable> tables) throws SQLException {
        try (PreparedStatement ps = c.prepareStatement("INSERT INTO booking.cafe_tables (id, name, seats) VALUES (?,?,?)")) {
            for (CafeTable t : tables) {
                ps.setInt(1, t.getId());
                ps.setString(2, t.getName());
                ps.setInt(3, t.getSeats());
                ps.addBatch();
            }
            ps.executeBatch();
        }
    }

    // toate mesele
    public List<CafeTable> findAll(Connection c) throws SQLException {
        try (Statement st = c.createStatement();
             ResultSet rs = st.executeQuery("SELECT id, name, seats FROM booking.cafe_tables ORDER BY id")) {
            List<CafeTable> result = new ArrayList<>();
            while (rs.next()) result.add(new CafeTable(rs.getInt(1), rs.getString(2), rs.getInt(3)));
            return result;
        }
    }

    // o masa dupa id + blochez randul (FOR UPDATE), ca doua rezervari pe aceeasi masa sa nu se faca deodata
    public Optional<CafeTable> findByIdAndLock(Connection c, int id) throws SQLException {
        try (PreparedStatement ps = c.prepareStatement(
                "SELECT id, name, seats FROM booking.cafe_tables WHERE id = ? FOR UPDATE")) {
            ps.setInt(1, id);
            try (ResultSet rs = ps.executeQuery()) {
                return rs.next() ? Optional.of(new CafeTable(rs.getInt(1), rs.getString(2), rs.getInt(3)))
                        : Optional.empty();
            }
        }
    }
}
