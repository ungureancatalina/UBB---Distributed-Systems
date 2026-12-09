package ro.tpjad.cafe.repository;

import jakarta.ejb.Stateless;
import jakarta.persistence.EntityManager;
import jakarta.persistence.PersistenceContext;
import ro.tpjad.cafe.model.Game;

import java.util.List;

// operatiile pe tabelul games din POSTGRESQL; il folosesc GameService si ReservationService
// ejb @Stateless: fiecare metoda ruleaza in tranzactia ei (REQUIRED), doar pe baza postgres
@Stateless
public class GameRepository {

    // EntityManager-ul unitatii gamesPU (persistence.xml) -> datasource-ul GamesDS (config/DatabaseConfig)
    @PersistenceContext(unitName = "gamesPU")
    private EntityManager em;

    // toate jocurile, sau doar cele care contin text in nume sau categorie (fara diferenta mari/mici)
    public List<Game> findAll(String text) {
        if (text == null || text.isBlank()) {
            return em.createNamedQuery("Game.all", Game.class).getResultList();
        }
        String pattern = "%" + text.trim().toLowerCase() + "%";
        return em.createNamedQuery("Game.search", Game.class)
                .setParameter("text", pattern)
                .getResultList();
    }

    // jocul cu id-ul dat sau null
    public Game findById(long id) {
        return em.find(Game.class, id);
    }

    // INSERT; baza genereaza id-ul si il pune in obiect
    public Game insert(Game game) {
        game.setId(null);
        em.persist(game);
        return game;
    }

    // UPDATE pe toate coloanele
    public Game update(Game game) {
        return em.merge(game);
    }

    // DELETE; false daca jocul nu exista
    public boolean delete(long id) {
        Game game = em.find(Game.class, id);
        if (game == null) {
            return false;
        }
        em.remove(game);
        return true;
    }
}
