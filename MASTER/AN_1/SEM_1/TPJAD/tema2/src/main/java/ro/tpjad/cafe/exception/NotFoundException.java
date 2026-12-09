package ro.tpjad.cafe.exception;

// eroare 404: jocul, membrul sau rezervarea cu id-ul cerut nu exista
public class NotFoundException extends CafeException {
    public NotFoundException(String message) {
        super(404, message);
    }
}
