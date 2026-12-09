package ro.tpjad.cafe.service;

import ro.tpjad.cafe.exception.BadRequestException;

import java.util.regex.Pattern;

// verificari pt campurile text din formulare; le folosesc GameService, MemberService si ReservationService
public final class FieldValidator {
    private static final Pattern EMAIL = Pattern.compile("^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$");
    private static final Pattern PHONE = Pattern.compile("^[+0-9 ()-]{6,20}$");

    private FieldValidator() {
    }

    // camp obligatoriu: il intorc fara spatii la capete; eroare daca nu are intre min si max caractere
    public static String required(String value, String field, int min, int max) throws BadRequestException {
        String text;
        if (value == null) {
            text = "";
        } else {
            text = value.trim();
        }

        if (text.length() < min || text.length() > max) {
            throw new BadRequestException(field + " must have between " + min + " and " + max + " characters");
        }
        return text;
    }

    // camp optional: null daca e gol; eroare daca e mai lung decat max
    public static String optional(String value, String field, int max) throws BadRequestException {
        if (value == null || value.isBlank()) {
            return null;
        }

        String text = value.trim();
        if (text.length() > max) {
            throw new BadRequestException(field + " can have at most " + max + " characters");
        }
        return text;
    }

    // e-mail de forma ceva@ceva.ceva
    public static void checkEmail(String email) throws BadRequestException {
        boolean valid = EMAIL.matcher(email).matches();
        if (!valid) {
            throw new BadRequestException("E-mail is not valid");
        }
    }

    // telefon optional: doar cifre, spatii, +, -, ( si )
    public static void checkPhone(String phone) throws BadRequestException {
        if (phone == null) {
            return;
        }

        boolean valid = PHONE.matcher(phone).matches();
        if (!valid) {
            throw new BadRequestException("Phone may contain only digits, spaces, +, -, ( and )");
        }
    }
}
