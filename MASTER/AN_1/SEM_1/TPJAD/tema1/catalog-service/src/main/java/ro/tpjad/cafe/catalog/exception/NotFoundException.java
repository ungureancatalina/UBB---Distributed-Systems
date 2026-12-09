package ro.tpjad.cafe.catalog.exception;

// eroare 404: nu exista jocul sau exemplarul tinut
public class NotFoundException extends CatalogException {
    public NotFoundException(String message) {
        super(404, message);
    }
}
