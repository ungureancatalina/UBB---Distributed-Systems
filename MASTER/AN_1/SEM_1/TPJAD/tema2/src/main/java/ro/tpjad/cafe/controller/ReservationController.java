package ro.tpjad.cafe.controller;

import jakarta.ejb.EJB;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import ro.tpjad.cafe.config.BookingRules;
import ro.tpjad.cafe.dto.ReservationView;
import ro.tpjad.cafe.exception.BadRequestException;
import ro.tpjad.cafe.exception.CafeException;
import ro.tpjad.cafe.model.Reservation;
import ro.tpjad.cafe.model.ReservationStatus;
import ro.tpjad.cafe.service.GameService;
import ro.tpjad.cafe.service.MemberService;
import ro.tpjad.cafe.service.ReservationService;
import ro.tpjad.cafe.util.FormUtil;

import java.io.IOException;
import java.time.LocalDate;
import java.time.LocalTime;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

// servlet pe /reservations (vezi web.xml): CRUD pt rezervarile din ORACLE; paginile reservations.jsp si
// reservation-form.jsp. lista afiseaza date din toate cele 3 baze (membru din sql server, joc din postgres)
public class ReservationController extends BaseController {

    // ejb-urile cu logica, le injecteaza wildfly
    @EJB
    private ReservationService reservationService;
    @EJB
    private MemberService memberService;
    @EJB
    private GameService gameService;

    // lista de rezervari, cu filtru optional dupa stare (?status=CONFIRMED)
    @Override
    protected void showList(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        String status = FormUtil.readText(req, "status");
        List<ReservationView> all = reservationService.listReservations();
        List<ReservationView> shown = new ArrayList<>();
        for (ReservationView view : all) {
            if (status == null) {
                // fara filtru: le arat pe toate
                shown.add(view);
            } else {
                // cu filtru: doar cele cu starea aleasa
                String reservationStatus = view.getReservation().getStatus().name();
                if (reservationStatus.equals(status)) {
                    shown.add(view);
                }
            }
        }
        req.setAttribute("status", status);
        req.setAttribute("statuses", ReservationStatus.values());
        req.setAttribute("reservations", shown);
        render(req, resp, "reservations.jsp");
    }

    // formular gol (maine 18:00-20:00) sau completat cu rezervarea din baza
    @Override
    protected void showForm(HttpServletRequest req, HttpServletResponse resp, Long id)
            throws CafeException, ServletException, IOException {
        Reservation reservation;
        if (id == null) {
            // rezervare noua: maine 18:00-20:00, masa 1, 2 jucatori
            LocalDate tomorrow = LocalDate.now().plusDays(1);
            reservation = new Reservation(null, null, 1, tomorrow.atTime(18, 0), tomorrow.atTime(20, 0), 2,
                    ReservationStatus.CONFIRMED, null);
        } else {
            // rezervare existenta: o iau din baza
            reservation = reservationService.getReservation(id);
        }
        req.setAttribute("reservation", reservation);
        showFormAgain(req, resp);
    }

    // citesc campurile din reservation-form.jsp si salvez rezervarea
    @Override
    protected String save(HttpServletRequest req) throws CafeException {
        Reservation reservation = new Reservation();
        req.setAttribute("reservation", reservation);   // daca salvarea esueaza, formularul arata ce a scris utilizatorul
        reservation.setId(FormUtil.readId(req, "id"));
        reservation.setMemberId(FormUtil.readId(req, "memberId"));   // id-ul membrului (sql server)
        reservation.setGameId(FormUtil.readId(req, "gameId"));       // id-ul jocului (postgres)
        reservation.setNotes(FormUtil.readText(req, "notes"));
        reservation.setTableNo(FormUtil.readInt(req, "tableNo", "Table"));
        reservation.setPlayers(FormUtil.readInt(req, "players", "Players"));

        boolean isNew = reservation.getId() == null;

        // starea: o rezervare noua e mereu CONFIRMED; starea se schimba doar la Edit
        if (isNew) {
            reservation.setStatus(ReservationStatus.CONFIRMED);
        } else {
            ReservationStatus status = FormUtil.readEnum(req, "status", ReservationStatus.class, "Status");
            reservation.setStatus(status);
        }

        // ziua + ora de inceput si de sfarsit
        LocalDate day = FormUtil.readDate(req, "date", "Date");
        if (day == null) {
            throw new BadRequestException("Date is required");
        }
        LocalTime startTime = FormUtil.readTime(req, "start", "Start");
        LocalTime endTime = FormUtil.readTime(req, "end", "End");
        reservation.setStartAt(day.atTime(startTime));
        reservation.setEndAt(day.atTime(endTime));

        Reservation saved = reservationService.saveReservation(reservation);

        String whatHappened;
        if (isNew) {
            whatHappened = "created";
        } else {
            whatHappened = "updated";
        }
        return "Reservation #" + saved.getId() + " " + whatHappened;
    }

    // sterg rezervarea
    @Override
    protected String delete(long id) throws CafeException {
        reservationService.deleteReservation(id);
        return "Reservation #" + id + " deleted";
    }

    // afisez reservation-form.jsp, cu listele pt drop-down-uri
    @Override
    protected void showFormAgain(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        req.setAttribute("members", memberService.listMembers(null));   // din sql server
        req.setAttribute("games", gameService.listGames(null));         // din postgres
        req.setAttribute("statuses", ReservationStatus.values());

        // nr. mesei -> cate locuri are
        Map<Integer, Integer> tables = new LinkedHashMap<>();
        for (int tableNo = 1; tableNo <= BookingRules.TABLE_COUNT; tableNo++) {
            int seats = BookingRules.seatsOfTable(tableNo);
            tables.put(tableNo, seats);
        }
        req.setAttribute("tables", tables);

        // orele din 30 in 30 de minute, de la deschidere (10:00) la inchidere (23:00)
        List<String> times = new ArrayList<>();
        LocalTime time = BookingRules.OPENS;
        while (!time.isAfter(BookingRules.CLOSES)) {
            times.add(time.toString());
            time = time.plusMinutes(BookingRules.STEP_MINUTES);
        }
        req.setAttribute("times", times);
        render(req, resp, "reservation-form.jsp");
    }
}
