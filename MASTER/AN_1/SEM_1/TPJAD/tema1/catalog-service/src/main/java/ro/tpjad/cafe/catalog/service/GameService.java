package ro.tpjad.cafe.catalog.service;

import ro.tpjad.cafe.catalog.config.DatabaseConnection;
import ro.tpjad.cafe.catalog.exception.CatalogException;
import ro.tpjad.cafe.catalog.exception.DatabaseException;
import ro.tpjad.cafe.catalog.exception.NotFoundException;
import ro.tpjad.cafe.catalog.model.Difficulty;
import ro.tpjad.cafe.catalog.model.Game;
import ro.tpjad.cafe.catalog.model.TimeSlot;
import ro.tpjad.cafe.catalog.repository.GameRepository;
import ro.tpjad.cafe.catalog.repository.HoldRepository;

import java.sql.Connection;
import java.sql.SQLException;
import java.util.List;

// logica pt jocuri: cautare, un joc, exemplare libere; il folosesc GameController si RecommendationService
public class GameService {
    private final DatabaseConnection db;
    private final GameRepository games;
    private final HoldRepository holds;

    // primeste conexiunea si repository-urile (din CatalogContextListener)
    public GameService(DatabaseConnection db, GameRepository games, HoldRepository holds) {
        this.db = db;
        this.games = games;
        this.holds = holds;
    }

    // caut jocuri prin GameRepository
    public List<Game> search(Integer players, Integer maxTime, Difficulty difficulty, String text)
            throws CatalogException {
        try (Connection c = db.openConnection()) {
            return games.search(c, players, maxTime, difficulty, text);
        } catch (SQLException e) {
            throw new DatabaseException(e);
        }
    }

    // toate jocurile, fara filtre
    public List<Game> findAll() throws CatalogException {
        return search(null, null, null, null);
    }

    // un joc dupa id; daca nu exista, eroare 404
    public Game getById(int id) throws CatalogException {
        try (Connection c = db.openConnection()) {
            return games.findById(c, id).orElseThrow(() -> new NotFoundException("Game " + id + " does not exist"));
        } catch (SQLException e) {
            throw new DatabaseException(e);
        }
    }

    // cate exemplare sunt libere pe tot intervalul (toate - cele ocupate in momentul cel mai aglomerat)
    public int countFreeCopies(Game game, TimeSlot slot) throws CatalogException {
        if (slot == null) {
            return game.getCopies();
        }
        try (Connection c = db.openConnection()) {
            return game.getCopies()
                    - AvailabilityCalculator.maxHoldsAtSameTime(holds.findOverlappingHolds(c, game.getId(), slot), slot);
        } catch (SQLException e) {
            throw new DatabaseException(e);
        }
    }
}
