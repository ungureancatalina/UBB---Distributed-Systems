package ro.tpjad.cafe.util;

import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpSession;
import ro.tpjad.cafe.exception.BadRequestException;

import java.time.LocalDate;
import java.time.LocalTime;
import java.time.format.DateTimeParseException;

// citeste campurile din formularele html si le transforma in numere, date, ore; il folosesc controllerele
// o valoare gresita devine BadRequestException cu un mesaj clar pt utilizator
public final class FormUtil {
    // cheile din sesiune pt mesajul verde (succes) si rosu (eroare) afisat dupa redirect
    public static final String FLASH = "flash";
    public static final String FLASH_ERROR = "flashError";

    private FormUtil() {
    }

    // valoarea campului fara spatii la capete, sau null daca lipseste / e gol
    public static String readText(HttpServletRequest req, String name) {
        String value = req.getParameter(name);
        if (value == null || value.isBlank()) {
            return null;
        }
        return value.trim();
    }

    // numar intreg obligatoriu
    public static int readInt(HttpServletRequest req, String name, String label) throws BadRequestException {
        String value = readText(req, name);
        if (value == null) {
            throw new BadRequestException(label + " is required");
        }

        try {
            return Integer.parseInt(value);
        } catch (NumberFormatException e) {
            throw new BadRequestException(label + " must be a whole number");
        }
    }

    // id-ul unui rand, sau null daca lipseste (= rand nou)
    public static Long readId(HttpServletRequest req, String name) throws BadRequestException {
        String value = readText(req, name);
        if (value == null) {
            return null;
        }

        try {
            return Long.parseLong(value);
        } catch (NumberFormatException e) {
            throw new BadRequestException("Invalid id: " + value);
        }
    }

    // data yyyy-MM-dd, sau null daca e gol
    public static LocalDate readDate(HttpServletRequest req, String name, String label) throws BadRequestException {
        String value = readText(req, name);
        if (value == null) {
            return null;
        }

        try {
            return LocalDate.parse(value);
        } catch (DateTimeParseException e) {
            throw new BadRequestException(label + " must have the format yyyy-MM-dd");
        }
    }

    // ora HH:mm obligatorie
    public static LocalTime readTime(HttpServletRequest req, String name, String label) throws BadRequestException {
        String value = readText(req, name);
        if (value == null) {
            throw new BadRequestException(label + " is required");
        }

        try {
            return LocalTime.parse(value);
        } catch (DateTimeParseException e) {
            throw new BadRequestException(label + " must have the format HH:mm");
        }
    }

    // o valoare dintr-un enum (ex. EASY, CONFIRMED)
    public static <E extends Enum<E>> E readEnum(HttpServletRequest req, String name, Class<E> type, String label)
            throws BadRequestException {
        String value = readText(req, name);
        if (value == null) {
            throw new BadRequestException(label + " is required");
        }

        try {
            return Enum.valueOf(type, value);
        } catch (IllegalArgumentException e) {
            throw new BadRequestException("Unknown " + label.toLowerCase() + ": " + value);
        }
    }

    // mesajul verde pt pagina urmatoare (dupa redirect)
    public static void setFlash(HttpServletRequest req, String message) {
        req.getSession().setAttribute(FLASH, message);
    }

    // mesajul rosu pt pagina urmatoare (dupa redirect)
    public static void setFlashError(HttpServletRequest req, String message) {
        req.getSession().setAttribute(FLASH_ERROR, message);
    }

    // mut mesajele din sesiune in request, ca sa apara o singura data (le afiseaza header.jspf)
    public static void moveFlashToRequest(HttpServletRequest req) {
        HttpSession session = req.getSession(false);
        if (session == null) {
            return;
        }

        Object success = session.getAttribute(FLASH);
        if (success != null) {
            req.setAttribute(FLASH, success);
            session.removeAttribute(FLASH);
        }

        Object error = session.getAttribute(FLASH_ERROR);
        if (error != null) {
            req.setAttribute(FLASH_ERROR, error);
            session.removeAttribute(FLASH_ERROR);
        }
    }

    // mesajul erorii de la baza, scos din exceptia impachetata de wildfly (EJBException)
    public static String rootMessage(Throwable error) {
        // merg pana la prima cauza (eroarea originala de la baza de date)
        Throwable cause = error;
        while (cause.getCause() != null && cause.getCause() != cause) {
            cause = cause.getCause();
        }

        if (cause.getMessage() == null) {
            return cause.getClass().getSimpleName();
        }
        return cause.getMessage();
    }
}
