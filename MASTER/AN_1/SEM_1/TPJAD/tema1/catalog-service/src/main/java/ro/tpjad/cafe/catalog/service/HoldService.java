package ro.tpjad.cafe.catalog.service;

import ro.tpjad.cafe.catalog.config.DatabaseConnection;
import ro.tpjad.cafe.catalog.dto.HoldResponse;
import ro.tpjad.cafe.catalog.exception.CatalogException;
import ro.tpjad.cafe.catalog.exception.ConflictException;
import ro.tpjad.cafe.catalog.exception.DatabaseException;
import ro.tpjad.cafe.catalog.exception.NotFoundException;
import ro.tpjad.cafe.catalog.model.Game;
import ro.tpjad.cafe.catalog.model.Hold;
import ro.tpjad.cafe.catalog.model.TimeSlot;
import ro.tpjad.cafe.catalog.repository.GameRepository;
import ro.tpjad.cafe.catalog.repository.HoldRepository;

import java.sql.Connection;
import java.sql.SQLException;

// tine si elibereaza exemplare pt rezervari; aici ajung requesturile de la wildfly
public class HoldService {
    private final DatabaseConnection db;
    private final GameRepository games;
    private final HoldRepository holds;

    // primeste conexiunea si repository-urile (din CatalogContextListener)
    public HoldService(DatabaseConnection db, GameRepository games, HoldRepository holds) {
        this.db = db;
        this.games = games;
        this.holds = holds;
    }

    // tin un exemplar: intr-o tranzactie blochez jocul, vad daca mai e unul liber si il salvez
    public HoldResponse holdCopy(int gameId, TimeSlot slot, String code) throws CatalogException {
        try (Connection c = db.openConnection()) {
            c.setAutoCommit(false);
            try {
                // FOR UPDATE: daca vine alt request pt acelasi joc, asteapta aici pana se termina tranzactia asta
                Game game = games.findByIdAndLock(c, gameId)
                        .orElseThrow(() -> new NotFoundException("Game " + gameId + " does not exist"));
                int free = game.getCopies()
                        - AvailabilityCalculator.maxHoldsAtSameTime(holds.findOverlappingHolds(c, gameId, slot), slot);
                if (free <= 0) {
                    throw new ConflictException("No free copy of " + game.getName() + " for " + slot);
                }
                try {
                    holds.insert(c, new Hold(code, gameId, slot));
                } catch (SQLException e) {
                    if (HoldRepository.isDuplicateKeyError(e)) {
                        throw new ConflictException("Reservation " + code + " already holds a copy");
                    }
                    throw e;
                }
                c.commit();
                return new HoldResponse(gameId, game.getName(), slot.toString(), code, free - 1);
            } catch (CatalogException | SQLException e) {
                c.rollback();
                throw e;
            }
        } catch (SQLException e) {
            throw new DatabaseException(e);
        }
    }

    // eliberez exemplarul; daca nu exista, eroare 404
    public void releaseCopy(int gameId, String code) throws CatalogException {
        try (Connection c = db.openConnection()) {
            if (!holds.delete(c, gameId, code)) {
                throw new NotFoundException("No hold " + code + " on game " + gameId);
            }
        } catch (SQLException e) {
            throw new DatabaseException(e);
        }
    }

    // cate exemplare sunt tinute acum (pt health)
    public int countActiveHolds() throws CatalogException {
        try (Connection c = db.openConnection()) {
            return holds.count(c);
        } catch (SQLException e) {
            throw new DatabaseException(e);
        }
    }
}
