package ro.tpjad.cafe.catalog.exception;

// clasa de baza pt erorile din catalog; tine codul http pe care il trimite BaseController
public class CatalogException extends Exception {
    private final int status;

    // eroare cu cod http si mesaj
    public CatalogException(int status, String message) {
        super(message);
        this.status = status;
    }

    // la fel, dar pastreaza si eroarea originala
    public CatalogException(int status, String message, Throwable cause) {
        super(message, cause);
        this.status = status;
    }

    // codul http al erorii, il foloseste controllerul cand trimite raspunsul
    public int getStatus() {
        return status;
    }
}
