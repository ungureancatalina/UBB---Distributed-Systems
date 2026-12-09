package ro.tpjad.cafe.catalog.model;

import java.time.LocalDate;
import java.time.LocalTime;
import java.time.format.DateTimeParseException;

// un interval dintr-o zi, ex. 2026-11-10 18:00-20:00
public final class TimeSlot {
    private final LocalDate date;
    private final LocalTime start;
    private final LocalTime end;

    // creez intervalul; sfarsitul trebuie sa fie dupa inceput
    public TimeSlot(LocalDate date, LocalTime start, LocalTime end) {
        if (!end.isAfter(start)) {
            throw new IllegalArgumentException("End time must be after start time");
        }
        this.date = date;
        this.start = start;
        this.end = end;
    }

    // din text in TimeSlot (asa vine intervalul de la wildfly si din pagina)
    public static TimeSlot parse(String text) {
        if (text == null || text.isBlank()) {
            return null;
        }
        try {
            String[] dateAndTimes = text.trim().split(" ");
            String[] times = dateAndTimes[1].split("-");
            return new TimeSlot(LocalDate.parse(dateAndTimes[0]), LocalTime.parse(times[0]), LocalTime.parse(times[1]));
        } catch (ArrayIndexOutOfBoundsException | DateTimeParseException e) {
            throw new IllegalArgumentException("Slot must look like 2026-11-05 18:00-20:30");
        }
    }

    // true daca doua intervale se suprapun
    public boolean overlaps(TimeSlot other) {
        return date.equals(other.date) && start.isBefore(other.end) && other.start.isBefore(end);
    }

    // true daca ora t e in interval
    public boolean containsMoment(LocalTime t) {
        return !t.isBefore(start) && t.isBefore(end);
    }

    // getteri
    public LocalDate getDate() { return date; }
    public LocalTime getStart() { return start; }
    public LocalTime getEnd() { return end; }

    // intervalul inapoi ca text
    @Override
    public String toString() {
        return date + " " + start + "-" + end;
    }
}
