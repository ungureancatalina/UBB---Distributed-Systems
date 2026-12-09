package ro.tpjad.cafe.exception;

import jakarta.ejb.ApplicationException;

// clasa de baza pt erorile aplicatiei; tine codul http si mesajul pe care il afiseaza BaseController
// @ApplicationException: ejb-ul o trimite nemodificata la controller si anuleaza tranzactia (rollback)
@ApplicationException(rollback = true)
public class CafeException extends Exception {
    private final int status;

    // eroare cu cod http si mesaj
    public CafeException(int status, String message) {
        super(message);
        this.status = status;
    }

    // codul http al erorii (400, 404, 409), il scrie BaseController in log
    public int getStatus() {
        return status;
    }
}
