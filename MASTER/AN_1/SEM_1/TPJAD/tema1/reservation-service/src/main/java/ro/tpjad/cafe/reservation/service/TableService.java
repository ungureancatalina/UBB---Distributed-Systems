package ro.tpjad.cafe.reservation.service;

import ro.tpjad.cafe.reservation.config.BookingRules;
import ro.tpjad.cafe.reservation.config.DatabaseConnection;
import ro.tpjad.cafe.reservation.dto.TableAvailability;
import ro.tpjad.cafe.reservation.dto.TablesResponse;
import ro.tpjad.cafe.reservation.exception.ReservationException;
import ro.tpjad.cafe.reservation.exception.ServiceUnavailableException;
import ro.tpjad.cafe.reservation.model.CafeTable;
import ro.tpjad.cafe.reservation.model.TimeRange;
import ro.tpjad.cafe.reservation.repository.ReservationRepository;
import ro.tpjad.cafe.reservation.repository.TableRepository;

import java.sql.Connection;
import java.sql.SQLException;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;

// logica pt mese; o foloseste TableController
public class TableService {
    private final DatabaseConnection db;
    private final TableRepository tables;
    private final ReservationRepository reservations;

    // primeste conexiunea si repository-urile (din ReservationContextListener)
    public TableService(DatabaseConnection db, TableRepository tables, ReservationRepository reservations) {
        this.db = db;
        this.tables = tables;
        this.reservations = reservations;
    }

    // toate mesele + regulile
    public TablesResponse getAllTables() throws ReservationException {
        try (Connection c = db.openConnection()) {
            return response(null, null, null, tables.findAll(c));
        } catch (SQLException e) {
            throw new ServiceUnavailableException("Database error: " + e.getMessage(), e);
        }
    }

    // pt fiecare masa: e libera in interval sau nu
    public TablesResponse getTableAvailability(String date, String start, String end) throws ReservationException {
        TimeRange range = ReservationValidator.validateTimeRange(date, start, end);
        try (Connection c = db.openConnection()) {
            Set<Integer> busy = reservations.findBusyTableIds(c, range);
            List<TableAvailability> result = new ArrayList<>();
            for (CafeTable t : tables.findAll(c)) {
                result.add(new TableAvailability(t.getId(), t.getName(), t.getSeats(), !busy.contains(t.getId())));
            }
            return response(date, start, end, result);
        } catch (SQLException e) {
            throw new ServiceUnavailableException("Database error: " + e.getMessage(), e);
        }
    }

    // pun mesele si regulile intr-un singur raspuns
    private static TablesResponse response(String date, String start, String end, List<?> tables) {
        LocalDate today = LocalDate.now();
        return new TablesResponse(date, start, end, tables,
                BookingRules.OPENS.toString(), BookingRules.CLOSES.toString(),
                BookingRules.STEP_MINUTES, BookingRules.MAX_MINUTES,
                today.toString(), today.plusDays(BookingRules.MAX_DAYS_AHEAD).toString());
    }
}
