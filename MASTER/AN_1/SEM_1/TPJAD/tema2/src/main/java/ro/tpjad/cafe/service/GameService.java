package ro.tpjad.cafe.service;

import jakarta.ejb.EJB;
import jakarta.ejb.Stateless;
import jakarta.ejb.TransactionAttribute;
import jakarta.ejb.TransactionAttributeType;
import ro.tpjad.cafe.exception.BadRequestException;
import ro.tpjad.cafe.exception.CafeException;
import ro.tpjad.cafe.exception.ConflictException;
import ro.tpjad.cafe.exception.NotFoundException;
import ro.tpjad.cafe.model.Game;
import ro.tpjad.cafe.repository.GameRepository;
import ro.tpjad.cafe.repository.ReservationRepository;

import java.util.List;

// logica pt jocuri (postgres); o foloseste GameController
// NOT_SUPPORTED: serviciul nu are tranzactie, fiecare apel de repository are tranzactia lui pe o singura baza
@Stateless
@TransactionAttribute(TransactionAttributeType.NOT_SUPPORTED)
public class GameService {

    @EJB
    private GameRepository games;
    @EJB
    private ReservationRepository reservations;

    // lista de jocuri, cu filtru optional pe nume sau categorie
    public List<Game> listGames(String text) {
        return games.findAll(text);
    }

    // jocul cu id-ul dat; 404 daca nu exista
    public Game getGame(long id) throws CafeException {
        Game game = games.findById(id);
        if (game == null) {
            throw new NotFoundException("Game " + id + " does not exist");
        }
        return game;
    }

    // verific campurile si adaug jocul (id == null) sau il modific
    public Game saveGame(Game game) throws CafeException {
        // campurile text
        String name = FieldValidator.required(game.getName(), "Name", 2, 80);
        String category = FieldValidator.required(game.getCategory(), "Category", 2, 30);
        String description = FieldValidator.optional(game.getDescription(), "Description", 255);
        game.setName(name);
        game.setCategory(category);
        game.setDescription(description);

        // dificultatea
        if (game.getDifficulty() == null) {
            throw new BadRequestException("Difficulty is required");
        }

        // numarul de jucatori: 1 <= min <= max <= 20
        int min = game.getMinPlayers();
        int max = game.getMaxPlayers();
        if (min < 1 || max > 20 || min > max) {
            throw new BadRequestException("Players must satisfy 1 <= min <= max <= 20");
        }

        // durata: 5-600 minute
        int playTime = game.getPlayTime();
        if (playTime < 5 || playTime > 600) {
            throw new BadRequestException("Play time must be between 5 and 600 minutes");
        }

        // exemplare: 0-50
        int copies = game.getCopies();
        if (copies < 0 || copies > 50) {
            throw new BadRequestException("Copies must be between 0 and 50");
        }

        // fara id = joc nou (INSERT); cu id = joc existent (UPDATE)
        if (game.getId() == null) {
            return games.insert(game);
        } else {
            getGame(game.getId());       // verific ca jocul exista (altfel 404)
            return games.update(game);
        }
    }

    // sterg jocul; refuz (409) daca mai sunt rezervari in oracle care il folosesc
    public void deleteGame(long id) throws CafeException {
        Game game = getGame(id);
        long usedBy = reservations.countByGame(id);
        if (usedBy > 0) {
            throw new ConflictException("Cannot delete " + game.getName() + ": " + usedBy
                    + " reservation(s) use this game. Delete those first.");
        }
        games.delete(id);
    }
}
