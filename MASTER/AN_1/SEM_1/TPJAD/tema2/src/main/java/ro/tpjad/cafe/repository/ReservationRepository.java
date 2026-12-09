package ro.tpjad.cafe.repository;

import jakarta.ejb.Stateless;
import jakarta.persistence.EntityManager;
import jakarta.persistence.PersistenceContext;
import ro.tpjad.cafe.model.Reservation;
import ro.tpjad.cafe.model.ReservationStatus;

import java.time.LocalDateTime;
import java.util.List;

// operatiile pe tabelul reservations din ORACLE; il folosesc toate serviciile
// ejb @Stateless: fiecare metoda ruleaza in tranzactia ei (REQUIRED), doar pe baza oracle
@Stateless
public class ReservationRepository {

    // EntityManager-ul unitatii reservationsPU (persistence.xml) -> datasource-ul ReservationsDS (config/DatabaseConfig)
    @PersistenceContext(unitName = "reservationsPU")
    private EntityManager em;

    // toate rezervarile, cele mai noi primele
    public List<Reservation> findAll() {
        return em.createNamedQuery("Reservation.all", Reservation.class).getResultList();
    }

    // rezervarea cu id-ul dat sau null
    public Reservation findById(long id) {
        return em.find(Reservation.class, id);
    }

    // INSERT; baza genereaza id-ul si il pune in obiect
    public Reservation insert(Reservation reservation) {
        reservation.setId(null);
        em.persist(reservation);
        return reservation;
    }

    // UPDATE pe toate coloanele
    public Reservation update(Reservation reservation) {
        return em.merge(reservation);
    }

    // DELETE; false daca rezervarea nu exista
    public boolean delete(long id) {
        Reservation reservation = em.find(Reservation.class, id);
        if (reservation == null) {
            return false;
        }
        em.remove(reservation);
        return true;
    }

    // cate rezervari (orice stare) are un membru; MemberService nu sterge membrul daca e > 0
    public long countByMember(long memberId) {
        return em.createNamedQuery("Reservation.countByMember", Long.class)
                .setParameter("id", memberId).getSingleResult();
    }

    // cate rezervari (orice stare) folosesc un joc; GameService nu sterge jocul daca e > 0
    public long countByGame(long gameId) {
        return em.createNamedQuery("Reservation.countByGame", Long.class)
                .setParameter("id", gameId).getSingleResult();
    }

    // rezervarile CONFIRMED ale aceleiasi mese care se suprapun cu [start, end)
    // selfId = rezervarea pe care o modific (o sar), sau -1 pt una noua
    public List<Reservation> findOverlappingByTable(int tableNo, LocalDateTime start, LocalDateTime end, long selfId) {
        return em.createNamedQuery("Reservation.overlappingTable", Reservation.class)
                .setParameter("tableNo", tableNo)
                .setParameter("status", ReservationStatus.CONFIRMED)
                .setParameter("startAt", start)
                .setParameter("endAt", end)
                .setParameter("self", selfId)
                .getResultList();
    }

    // la fel, pt acelasi joc (fiecare rezervare gasita foloseste un exemplar)
    public List<Reservation> findOverlappingByGame(long gameId, LocalDateTime start, LocalDateTime end, long selfId) {
        return em.createNamedQuery("Reservation.overlappingGame", Reservation.class)
                .setParameter("gameId", gameId)
                .setParameter("status", ReservationStatus.CONFIRMED)
                .setParameter("startAt", start)
                .setParameter("endAt", end)
                .setParameter("self", selfId)
                .getResultList();
    }
}
