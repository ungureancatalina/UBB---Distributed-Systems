package ro.tpjad.cafe.exception;

// eroare 400: date gresite in formular (camp gol, format gresit, regula a cafenelei incalcata)
public class BadRequestException extends CafeException {
    public BadRequestException(String message) {
        super(400, message);
    }
}
