package ro.tpjad.cafe.gateway.exception;

// eroare a gateway-ului: cale gresita (404) sau metoda nepermisa (405)
public class GatewayException extends Exception {
    private final int status;

    // eroare cu cod http si mesaj
    public GatewayException(int status, String message) {
        super(message);
        this.status = status;
    }

    // la fel, dar pastreaza si eroarea originala
    public GatewayException(int status, String message, Throwable cause) {
        super(message, cause);
        this.status = status;
    }

    // codul http al erorii, il foloseste controllerul cand trimite raspunsul
    public int getStatus() {
        return status;
    }
}
