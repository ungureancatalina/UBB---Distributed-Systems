package ro.tpjad.cafe.reservation.service;

import ro.tpjad.cafe.reservation.client.CatalogClient;
import ro.tpjad.cafe.reservation.config.DatabaseConnection;
import ro.tpjad.cafe.reservation.dto.GameInfo;
import ro.tpjad.cafe.reservation.dto.ReservationRequest;
import ro.tpjad.cafe.reservation.exception.BadRequestException;
import ro.tpjad.cafe.reservation.exception.ConflictException;
import ro.tpjad.cafe.reservation.exception.NotFoundException;
import ro.tpjad.cafe.reservation.exception.ReservationException;
import ro.tpjad.cafe.reservation.exception.ServiceUnavailableException;
import ro.tpjad.cafe.reservation.model.CafeTable;
import ro.tpjad.cafe.reservation.model.Reservation;
import ro.tpjad.cafe.reservation.model.TimeRange;
import ro.tpjad.cafe.reservation.repository.ReservationRepository;
import ro.tpjad.cafe.reservation.repository.TableRepository;

import java.sql.Connection;
import java.sql.SQLException;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;

// logica rezervarilor; o folosesc ReservationController si HealthController; vorbeste cu jetty prin CatalogClient
public class ReservationService {
    private final DatabaseConnection db;
    private final TableRepository tables;
    private final ReservationRepository reservations;
    private final CatalogClient catalog;
    private final CodeGenerator codes = new CodeGenerator();

    // primeste conexiunea, repository-urile si clientul pt jetty (din ReservationContextListener)
    public ReservationService(DatabaseConnection db, TableRepository tables, ReservationRepository reservations,
                              CatalogClient catalog) {
        this.db = db;
        this.tables = tables;
        this.reservations = reservations;
        this.catalog = catalog;
    }

    // clientul pt jetty (il foloseste HealthController)
    public CatalogClient getCatalog() {
        return catalog;
    }

    // fac rezervarea in 4 pasi: blochez masa, intreb jetty de joc, tin un exemplar, salvez
    public Reservation createReservation(ReservationRequest req) throws ReservationException {
        String name = ReservationValidator.validateCustomerName(req.getCustomerName());
        TimeRange range = ReservationValidator.validateTimeRange(req.getDate(), req.getStart(), req.getEnd());

        try (Connection c = db.openConnection()) {
            c.setAutoCommit(false);
            try {
                // 1. blochez randul mesei, ca doua rezervari pe aceeasi masa sa se faca una dupa alta
                CafeTable table = tables.findByIdAndLock(c, req.getTableId())
                        .orElseThrow(() -> new BadRequestException("Table " + req.getTableId() + " does not exist"));
                if (req.getPlayers() < 1 || req.getPlayers() > table.getSeats()) {
                    throw new BadRequestException(table.getName() + " has " + table.getSeats()
                            + " seats, not enough for " + req.getPlayers() + " players");
                }
                Optional<TimeRange> clash = reservations.findOverlappingReservation(c, table.getId(), range);
                if (clash.isPresent()) {
                    throw new ConflictException(table.getName() + " is already booked from "
                            + clash.get().start() + " to " + clash.get().end());
                }

                // 2. intreb jetty daca jocul exista si merge pt grup
                GameInfo game = catalog.getGame(req.getGameId())
                        .orElseThrow(() -> new BadRequestException("Game " + req.getGameId() + " does not exist"));
                if (!game.supportsPlayers(req.getPlayers())) {
                    throw new BadRequestException(game.name() + " is for " + game.playersText()
                            + " players, you are " + req.getPlayers());
                }

                // 3. cer lui jetty sa tina un exemplar pt intervalul asta (409 daca nu mai e liber)
                Reservation r = new Reservation(codes.generateCode(), name, range.day().toString(), range.start().toString(),
                        range.end().toString(), req.getPlayers(), table.getId(), table.getName(), game.id(),
                        game.name(), LocalDateTime.now().withNano(0).toString(), req.getOwnerId());
                catalog.holdGameCopy(game.id(), r.toSlotText(), r.getCode());

                // 4. salvez rezervarea si termin tranzactia
                try {
                    reservations.insert(c, r);
                    c.commit();
                } catch (SQLException e) {
                    // compensare: rezervarea nu s-a salvat, deci dau exemplarul inapoi la jetty
                    catalog.releaseGameCopy(game.id(), r.getCode());
                    throw e;
                }
                return r;

            } catch (ReservationException | SQLException e) {
                c.rollback();
                throw e;
            }
        } catch (SQLException e) {
            throw databaseUnavailable(e);
        }
    }

    // caut rezervarea dupa cod
    public Optional<Reservation> findByCode(String code) throws ReservationException {
        if (code == null) return Optional.empty();
        try (Connection c = db.openConnection()) {
            return reservations.findByCode(c, code);
        } catch (SQLException e) {
            throw databaseUnavailable(e);
        }
    }

    // la fel, dar daca nu exista, eroare 404
    public Reservation getByCode(String code) throws ReservationException {
        return findByCode(code).orElseThrow(() -> new NotFoundException("Reservation " + code + " not found"));
    }

    // rezervarile unui browser
    public List<Reservation> listByOwner(String ownerId) throws ReservationException {
        try (Connection c = db.openConnection()) {
            return reservations.findByOwner(c, ownerId == null || ownerId.isBlank() ? null : ownerId);
        } catch (SQLException e) {
            throw databaseUnavailable(e);
        }
    }

    // anulez: intai dau exemplarul inapoi la jetty, apoi sterg rezervarea
    public Reservation cancelReservation(String code) throws ReservationException {
        Reservation r = getByCode(code);
        catalog.releaseGameCopy(r.getGameId(), r.getCode());
        try (Connection c = db.openConnection()) {
            reservations.delete(c, r.getCode());
        } catch (SQLException e) {
            throw databaseUnavailable(e);
        }
        return r;
    }

    // cate rezervari sunt (pt health)
    public int countReservations() throws ReservationException {
        try (Connection c = db.openConnection()) {
            return reservations.count(c);
        } catch (SQLException e) {
            throw databaseUnavailable(e);
        }
    }

    // transform eroarea sql in eroare 503
    private static ServiceUnavailableException databaseUnavailable(SQLException e) {
        return new ServiceUnavailableException("Database error: " + e.getMessage(), e);
    }
}
