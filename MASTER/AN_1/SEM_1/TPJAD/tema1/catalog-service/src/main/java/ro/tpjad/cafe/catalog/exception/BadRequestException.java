package ro.tpjad.cafe.catalog.exception;

// eroare 400: date gresite de la client
public class BadRequestException extends CatalogException {
    public BadRequestException(String message) {
        super(400, message);
    }
}
