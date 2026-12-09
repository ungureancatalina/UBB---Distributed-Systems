package ro.tpjad.cafe.service;

import ro.tpjad.cafe.config.BookingRules;
import ro.tpjad.cafe.exception.BadRequestException;

import java.time.Duration;
import java.time.LocalDateTime;

// verifica intervalul si masa unei rezervari dupa regulile din BookingRules (fara baza de date, are teste junit)
public final class ReservationValidator {
    private ReservationValidator() {
    }

    // cate locuri are masa; eroare daca nu e intre 1 si 20
    public static int seatsAt(int tableNo) throws BadRequestException {
        if (tableNo < 1 || tableNo > BookingRules.TABLE_COUNT) {
            throw new BadRequestException("Table must be between 1 and " + BookingRules.TABLE_COUNT);
        }
        return BookingRules.seatsOfTable(tableNo);
    }

    // verific intervalul: aceeasi zi, din 30 in 30 min, intre 10 si 23, sfarsit dupa inceput, max 4 ore
    public static void checkInterval(LocalDateTime start, LocalDateTime end) throws BadRequestException {
        if (start == null || end == null) {
            throw new BadRequestException("Date, start and end time are required");
        }
        // aceeasi zi
        boolean sameDay = start.toLocalDate().equals(end.toLocalDate());
        if (!sameDay) {
            throw new BadRequestException("A reservation must start and end on the same day");
        }

        // ore fixe sau si jumatate (minutele 00 sau 30, fara secunde)
        boolean startOnStep = start.getMinute() % BookingRules.STEP_MINUTES == 0 && start.getSecond() == 0;
        boolean endOnStep = end.getMinute() % BookingRules.STEP_MINUTES == 0 && end.getSecond() == 0;
        if (!startOnStep || !endOnStep) {
            throw new BadRequestException("Times must be on the hour or half hour");
        }

        // in programul cafenelei (10:00 - 23:00)
        boolean startsTooEarly = start.toLocalTime().isBefore(BookingRules.OPENS);
        boolean endsTooLate = end.toLocalTime().isAfter(BookingRules.CLOSES);
        if (startsTooEarly || endsTooLate) {
            throw new BadRequestException("We are open from " + BookingRules.OPENS + " to " + BookingRules.CLOSES);
        }

        // sfarsitul dupa inceput
        if (!end.isAfter(start)) {
            throw new BadRequestException("End time must be after start time");
        }

        // cel mult 4 ore
        long minutes = Duration.between(start, end).toMinutes();
        if (minutes > BookingRules.MAX_MINUTES) {
            int maxHours = BookingRules.MAX_MINUTES / 60;
            throw new BadRequestException("A reservation can last at most " + maxHours + " hours");
        }
    }

    // grupul trebuie sa aiba cel putin un om si sa incapa la masa
    public static void checkSeats(int tableNo, int players) throws BadRequestException {
        int seats = seatsAt(tableNo);
        if (players < 1) {
            throw new BadRequestException("There must be at least one player");
        }
        if (players > seats) {
            throw new BadRequestException("Table " + tableNo + " has " + seats + " seats, not enough for "
                    + players + " players");
        }
    }
}
