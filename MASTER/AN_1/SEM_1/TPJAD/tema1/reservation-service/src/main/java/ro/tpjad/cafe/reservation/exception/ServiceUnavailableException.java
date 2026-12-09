package ro.tpjad.cafe.reservation.exception;

// eroare 503: baza de date sau jetty nu raspunde
public class ServiceUnavailableException extends ReservationException {
    public ServiceUnavailableException(String message, Throwable cause) {
        super(503, message, cause);
    }
}
