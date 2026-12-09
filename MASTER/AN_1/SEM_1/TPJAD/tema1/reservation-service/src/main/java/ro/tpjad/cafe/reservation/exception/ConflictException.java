package ro.tpjad.cafe.reservation.exception;

// eroare 409: masa e deja ocupata in intervalul ales
public class ConflictException extends ReservationException {
    public ConflictException(String message) {
        super(409, message);
    }
}
