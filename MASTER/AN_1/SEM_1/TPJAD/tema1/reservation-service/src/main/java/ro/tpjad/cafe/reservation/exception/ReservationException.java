package ro.tpjad.cafe.reservation.exception;

// clasa de baza pt erorile din rezervari; tine codul http pe care il trimite BaseController
public class ReservationException extends Exception {
    private final int status;

    // eroare cu cod http si mesaj
    public ReservationException(int status, String message) {
        super(message);
        this.status = status;
    }

    // la fel, dar pastreaza si eroarea originala
    public ReservationException(int status, String message, Throwable cause) {
        super(message, cause);
        this.status = status;
    }

    // codul http al erorii, il foloseste controllerul cand trimite raspunsul
    public int getStatus() {
        return status;
    }
}
