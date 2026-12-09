package ro.tpjad.cafe.service;

import jakarta.ejb.EJB;
import jakarta.ejb.Stateless;
import jakarta.ejb.TransactionAttribute;
import jakarta.ejb.TransactionAttributeType;
import ro.tpjad.cafe.config.BookingRules;
import ro.tpjad.cafe.dto.ReservationView;
import ro.tpjad.cafe.exception.BadRequestException;
import ro.tpjad.cafe.exception.CafeException;
import ro.tpjad.cafe.exception.ConflictException;
import ro.tpjad.cafe.exception.NotFoundException;
import ro.tpjad.cafe.model.Game;
import ro.tpjad.cafe.model.Member;
import ro.tpjad.cafe.model.Reservation;
import ro.tpjad.cafe.model.ReservationStatus;
import ro.tpjad.cafe.repository.GameRepository;
import ro.tpjad.cafe.repository.MemberRepository;
import ro.tpjad.cafe.repository.ReservationRepository;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

// logica rezervarilor (oracle); o foloseste ReservationController
// aici se verifica legaturile cu celelalte doua baze: membrul (sql server) si jocul (postgres) trebuie sa existe
// NOT_SUPPORTED: serviciul nu are tranzactie, fiecare apel de repository are tranzactia lui pe o singura baza,
// asa nu e nevoie de XA (o tranzactie peste 3 servere diferite)
@Stateless
@TransactionAttribute(TransactionAttributeType.NOT_SUPPORTED)
public class ReservationService {

    @EJB
    private GameRepository games;                 // -> PostgreSQL
    @EJB
    private MemberRepository members;             // -> SQL Server
    @EJB
    private ReservationRepository reservations;   // -> Oracle

    // toate rezervarile cu numele membrului si al jocului
    // fac o singura interogare pe fiecare baza si unesc rezultatele in memorie (join intre cele 3 baze)
    public List<ReservationView> listReservations() {
        // 1. numele membrilor, din sql server: id -> nume
        Map<Long, String> memberNames = new HashMap<>();
        List<Member> allMembers = members.findAll(null);
        for (Member member : allMembers) {
            memberNames.put(member.getId(), member.getFullName());
        }

        // 2. numele jocurilor, din postgres: id -> nume
        Map<Long, String> gameNames = new HashMap<>();
        List<Game> allGames = games.findAll(null);
        for (Game game : allGames) {
            gameNames.put(game.getId(), game.getName());
        }

        // 3. rezervarile din oracle; langa fiecare pun numele membrului si al jocului
        List<ReservationView> result = new ArrayList<>();
        List<Reservation> allReservations = reservations.findAll();
        for (Reservation reservation : allReservations) {
            String memberName = memberNames.get(reservation.getMemberId());
            if (memberName == null) {
                memberName = "? member #" + reservation.getMemberId();
            }

            String gameName = gameNames.get(reservation.getGameId());
            if (gameName == null) {
                gameName = "? game #" + reservation.getGameId();
            }

            result.add(new ReservationView(reservation, memberName, gameName));
        }
        return result;
    }

    // rezervarea cu id-ul dat; 404 daca nu exista
    public Reservation getReservation(long id) throws CafeException {
        Reservation reservation = reservations.findById(id);
        if (reservation == null) {
            throw new NotFoundException("Reservation " + id + " does not exist");
        }
        return reservation;
    }

    // salvez o rezervare noua (id == null) sau modific una, in pasii de mai jos
    public Reservation saveReservation(Reservation reservation) throws CafeException {
        if (reservation.getMemberId() == null) {
            throw new BadRequestException("Choose a member");
        }
        if (reservation.getGameId() == null) {
            throw new BadRequestException("Choose a game");
        }
        if (reservation.getStatus() == null) {
            reservation.setStatus(ReservationStatus.CONFIRMED);
        }
        String notes = FieldValidator.optional(reservation.getNotes(), "Notes", 200);
        reservation.setNotes(notes);

        // 1. membrul trebuie sa existe in sql server
        Member member = members.findById(reservation.getMemberId());
        if (member == null) {
            throw new BadRequestException("Member " + reservation.getMemberId() + " does not exist");
        }

        // 2. jocul trebuie sa existe in postgres
        Game game = games.findById(reservation.getGameId());
        if (game == null) {
            throw new BadRequestException("Game " + reservation.getGameId() + " does not exist");
        }

        // 3. regulile cafenelei: programul, locurile la masa, nr. de jucatori al jocului
        LocalDateTime start = reservation.getStartAt();
        LocalDateTime end = reservation.getEndAt();
        ReservationValidator.checkInterval(start, end);
        ReservationValidator.checkSeats(reservation.getTableNo(), reservation.getPlayers());
        if (!game.supportsPlayers(reservation.getPlayers())) {
            throw new BadRequestException(game.getName() + " is for " + game.getPlayersText()
                    + " players, the group has " + reservation.getPlayers());
        }

        // rezervare noua sau modificare?
        boolean isNew = reservation.getId() == null;
        Reservation previous = null;
        if (isNew) {
            // o rezervare noua nu poate incepe in trecut
            if (start.isBefore(LocalDateTime.now())) {
                throw new BadRequestException("A new reservation cannot start in the past");
            }
        } else {
            // o modificare: iau varianta veche din oracle (si verific ca exista)
            previous = getReservation(reservation.getId());
        }

        // pasii 4 si 5 doar pt rezervari CONFIRMED (cele COMPLETED / CANCELLED nu mai ocupa nimic)
        if (reservation.getStatus() == ReservationStatus.CONFIRMED) {
            // id-ul rezervarii pe care o modific, ca sa nu se "suprapuna cu ea insasi"; -1 pt una noua
            long selfId;
            if (isNew) {
                selfId = -1;
            } else {
                selfId = reservation.getId();
            }

            // 4. masa trebuie sa fie libera in interval (oracle)
            List<Reservation> sameTable = reservations.findOverlappingByTable(
                    reservation.getTableNo(), start, end, selfId);
            if (!sameTable.isEmpty()) {
                Reservation other = sameTable.get(0);
                throw new ConflictException("Table " + reservation.getTableNo() + " is already booked from "
                        + other.getStartText() + " to " + other.getEndText() + " (reservation #" + other.getId() + ")");
            }

            // 5. trebuie sa mai fie un exemplar liber din joc (oracle):
            //    fiecare rezervare confirmata care se suprapune cu intervalul ocupa un exemplar
            List<Reservation> sameGame = reservations.findOverlappingByGame(game.getId(), start, end, selfId);
            int copiesInUse = sameGame.size();
            if (copiesInUse >= game.getCopies()) {
                String copiesText;
                if (game.getCopies() == 1) {
                    copiesText = "1 copy";
                } else {
                    copiesText = game.getCopies() + " copies";
                }
                throw new ConflictException("No free copy of " + game.getName() + " in that interval ("
                        + copiesText + ", all in use)");
            }
        }

        // 6. salvez in oracle
        Reservation saved;
        if (isNew) {
            saved = reservations.insert(reservation);
        } else {
            saved = reservations.update(reservation);
        }

        // daca rezervarea tocmai a devenit COMPLETED, membrul primeste puncte in sql server
        boolean isCompletedNow = saved.getStatus() == ReservationStatus.COMPLETED;
        boolean wasCompletedBefore = false;
        if (previous != null) {
            wasCompletedBefore = previous.getStatus() == ReservationStatus.COMPLETED;
        }
        if (isCompletedNow && !wasCompletedBefore) {
            members.addPoints(saved.getMemberId(), BookingRules.POINTS_PER_VISIT);
        }
        return saved;
    }

    // sterg rezervarea (punctele castigate raman); 404 daca nu exista
    public void deleteReservation(long id) throws CafeException {
        boolean deleted = reservations.delete(id);
        if (!deleted) {
            throw new NotFoundException("Reservation " + id + " does not exist");
        }
    }
}
