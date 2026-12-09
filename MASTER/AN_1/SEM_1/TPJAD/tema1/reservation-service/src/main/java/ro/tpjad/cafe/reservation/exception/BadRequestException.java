package ro.tpjad.cafe.reservation.exception;

// eroare 400: date gresite (ora, masa prea mica, jocul nu merge pt grup)
public class BadRequestException extends ReservationException {
    public BadRequestException(String message) {
        super(400, message);
    }
}
