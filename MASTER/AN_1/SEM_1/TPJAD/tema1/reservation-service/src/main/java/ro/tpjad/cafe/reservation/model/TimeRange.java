package ro.tpjad.cafe.reservation.model;

import java.time.LocalDate;
import java.time.LocalTime;

// un interval deja verificat de ReservationValidator
public record TimeRange(LocalDate day, LocalTime start, LocalTime end) {
}
