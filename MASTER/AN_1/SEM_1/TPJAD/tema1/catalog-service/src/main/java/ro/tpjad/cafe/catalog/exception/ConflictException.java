package ro.tpjad.cafe.catalog.exception;

// eroare 409: nu se poate acum (ex. nu mai e niciun exemplar liber)
public class ConflictException extends CatalogException {
    public ConflictException(String message) {
        super(409, message);
    }
}
