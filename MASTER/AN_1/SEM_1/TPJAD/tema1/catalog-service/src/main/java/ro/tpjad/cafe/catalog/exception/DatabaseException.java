package ro.tpjad.cafe.catalog.exception;

import java.sql.SQLException;

// eroare 503: baza de date nu raspunde sau un sql a dat eroare
public class DatabaseException extends CatalogException {
    public DatabaseException(SQLException cause) {
        super(503, "Database error: " + cause.getMessage(), cause);
    }
}
