package ro.tpjad.cafe.dto;

import ro.tpjad.cafe.model.Reservation;

// o rezervare (oracle) + numele membrului (sql server) + numele jocului (postgres), pt lista din reservations.jsp
// e rezultatul "join-ului" facut de ReservationService intre cele 3 baze
public class ReservationView {
    private final Reservation reservation;
    private final String memberName;
    private final String gameName;

    // il creeaza ReservationService.listReservations
    public ReservationView(Reservation reservation, String memberName, String gameName) {
        this.reservation = reservation;
        this.memberName = memberName;
        this.gameName = gameName;
    }

    // getteri (jsp-ul ii cheama prin ${v.reservation}, ${v.memberName}, ${v.gameName})

    public Reservation getReservation() {
        return reservation;
    }

    public String getMemberName() {
        return memberName;
    }

    public String getGameName() {
        return gameName;
    }
}
