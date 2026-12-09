package ro.tpjad.cafe.reservation.exception;

// eroare 404: rezervarea nu exista
public class NotFoundException extends ReservationException {
    public NotFoundException(String message) {
        super(404, message);
    }
}
