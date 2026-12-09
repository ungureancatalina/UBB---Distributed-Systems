package ro.tpjad.cafe.reservation.config;

import ro.tpjad.cafe.reservation.model.CafeTable;
import ro.tpjad.cafe.reservation.repository.ReservationRepository;
import ro.tpjad.cafe.reservation.repository.TableRepository;

import java.sql.Connection;
import java.sql.SQLException;
import java.sql.Statement;
import java.util.ArrayList;
import java.util.List;

// la prima pornire creeaza schema booking, tabelele si cele 20 de mese
public final class DatabaseInitializer {
    private DatabaseInitializer() {
    }

    // apelat din ReservationContextListener; tabelele le creeaza TableRepository si ReservationRepository
    public static void createTablesAndSeedData(DatabaseConnection db, TableRepository tables, ReservationRepository reservations)
            throws SQLException {
        try (Connection c = db.openConnection(); Statement st = c.createStatement()) {
            st.execute("CREATE SCHEMA IF NOT EXISTS booking");
            tables.createTable(c);
            reservations.createTable(c);
            if (tables.count(c) == 0) {
                List<CafeTable> seed = new ArrayList<>();
                for (int i = 1; i <= BookingRules.TABLE_COUNT; i++) {
                    seed.add(new CafeTable(i, "Table " + i, BookingRules.seatsOfTable(i)));
                }
                tables.insertAll(c, seed);
            }
        }
    }
}
