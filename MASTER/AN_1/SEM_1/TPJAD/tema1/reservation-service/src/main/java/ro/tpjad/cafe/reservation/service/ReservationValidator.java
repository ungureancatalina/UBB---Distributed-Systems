package ro.tpjad.cafe.reservation.service;

import ro.tpjad.cafe.reservation.config.BookingRules;
import ro.tpjad.cafe.reservation.exception.BadRequestException;
import ro.tpjad.cafe.reservation.model.TimeRange;

import java.time.Duration;
import java.time.LocalDate;
import java.time.LocalTime;
import java.time.format.DateTimeParseException;

// verifica datele unei rezervari dupa regulile din BookingRules
public final class ReservationValidator {
    private ReservationValidator() {
    }

    // numele trebuie sa aiba intre 2 si 60 de caractere
    public static String validateCustomerName(String name) throws BadRequestException {
        if (name == null || name.length() < 2 || name.length() > 60) {
            throw new BadRequestException("Name must have between 2 and 60 characters");
        }
        return name;
    }

    // verific data si orele: format, max 30 de zile inainte, din 30 in 30 min, intre 10 si 23, max 4 ore
    public static TimeRange validateTimeRange(String date, String start, String end) throws BadRequestException {
        LocalDate d;
        LocalTime from;
        LocalTime to;
        try {
            d = LocalDate.parse(date == null ? "" : date);
        } catch (DateTimeParseException e) {
            throw new BadRequestException("Date must have the format yyyy-MM-dd");
        }
        try {
            from = LocalTime.parse(start == null ? "" : start);
            to = LocalTime.parse(end == null ? "" : end);
        } catch (DateTimeParseException e) {
            throw new BadRequestException("Start and end must have the format HH:mm");
        }
        LocalDate today = LocalDate.now();
        if (d.isBefore(today) || d.isAfter(today.plusDays(BookingRules.MAX_DAYS_AHEAD))) {
            throw new BadRequestException("Date must be between today and " + BookingRules.MAX_DAYS_AHEAD + " days ahead");
        }
        if (from.getMinute() % BookingRules.STEP_MINUTES != 0 || to.getMinute() % BookingRules.STEP_MINUTES != 0
                || from.getSecond() != 0 || to.getSecond() != 0) {
            throw new BadRequestException("Times must be on the hour or half hour");
        }
        if (from.isBefore(BookingRules.OPENS) || to.isAfter(BookingRules.CLOSES)) {
            throw new BadRequestException("We are open from " + BookingRules.OPENS + " to " + BookingRules.CLOSES);
        }
        if (!to.isAfter(from)) {
            throw new BadRequestException("End time must be after start time");
        }
        if (Duration.between(from, to).toMinutes() > BookingRules.MAX_MINUTES) {
            throw new BadRequestException("A reservation can last at most " + BookingRules.MAX_MINUTES / 60 + " hours");
        }
        if (d.equals(today) && from.isBefore(LocalTime.now())) {
            throw new BadRequestException("This start time has already passed");
        }
        return new TimeRange(d, from, to);
    }
}
