package ro.tpjad.cafe.reservation.service;

import java.security.SecureRandom;

// face coduri de rezervare, ex. DC-7K2QXF
public class CodeGenerator {
    private static final String PREFIX = "DC-";
    private static final String ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
    private static final int LENGTH = 6;

    private final SecureRandom random = new SecureRandom();

    // DC- + 6 caractere alese la intamplare
    public String generateCode() {
        StringBuilder sb = new StringBuilder(PREFIX);
        for (int i = 0; i < LENGTH; i++) {
            sb.append(ALPHABET.charAt(random.nextInt(ALPHABET.length())));
        }
        return sb.toString();
    }
}
