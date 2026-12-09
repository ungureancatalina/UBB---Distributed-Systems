package ro.tpjad.cafe.exception;

// eroare 409: masa e ocupata, nu mai e niciun exemplar liber, e-mail deja folosit,
// sau stergere refuzata pt ca mai sunt rezervari legate de rand
public class ConflictException extends CafeException {
    public ConflictException(String message) {
        super(409, message);
    }
}
