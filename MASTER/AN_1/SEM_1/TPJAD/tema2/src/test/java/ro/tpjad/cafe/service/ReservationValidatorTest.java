package ro.tpjad.cafe.service;

import org.junit.jupiter.api.Test;
import ro.tpjad.cafe.exception.CafeException;

import java.time.LocalDate;
import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.assertDoesNotThrow;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

// teste junit pt regulile care nu au nevoie de baza de date (ReservationValidator, FieldValidator)
// ruleaza automat la "mvn package"
class ReservationValidatorTest {

    private static final LocalDate DAY = LocalDate.of(2026, 11, 5);

    private static LocalDateTime at(int h, int m) {
        return DAY.atTime(h, m);
    }

    // intervale bune: 18:00-20:30, exact 4 ore, pana la inchidere
    @Test
    void validIntervalIsAccepted() {
        assertDoesNotThrow(() -> ReservationValidator.checkInterval(at(18, 0), at(20, 30)));
        assertDoesNotThrow(() -> ReservationValidator.checkInterval(at(10, 0), at(14, 0)));
        assertDoesNotThrow(() -> ReservationValidator.checkInterval(at(22, 30), at(23, 0)));
    }

    // inainte de 10:00 sau dupa 23:00 -> eroare
    @Test
    void intervalOutsideOpeningHoursIsRejected() {
        CafeException e = assertThrows(CafeException.class,
                () -> ReservationValidator.checkInterval(at(9, 30), at(11, 0)));
        assertTrue(e.getMessage().contains("open"));
        assertThrows(CafeException.class, () -> ReservationValidator.checkInterval(at(22, 0), at(23, 30)));
    }

    // sfarsit inainte de inceput, peste 4 ore, minute care nu sunt 00/30, ora lipsa -> eroare
    @Test
    void endBeforeStartTooLongOrNotOnHalfHourIsRejected() {
        assertThrows(CafeException.class, () -> ReservationValidator.checkInterval(at(18, 0), at(18, 0)));
        assertThrows(CafeException.class, () -> ReservationValidator.checkInterval(at(20, 0), at(18, 0)));
        assertThrows(CafeException.class, () -> ReservationValidator.checkInterval(at(12, 0), at(16, 30)));
        assertThrows(CafeException.class, () -> ReservationValidator.checkInterval(at(12, 15), at(13, 0)));
        assertThrows(CafeException.class, () -> ReservationValidator.checkInterval(at(12, 0), null));
    }

    // locurile meselor: 1 -> 2, 7 -> 4, 18 -> 6, 20 -> 8; 0 si 21 nu exista
    @Test
    void seatsDependOnTheTable() throws CafeException {
        assertEquals(2, ReservationValidator.seatsAt(1));
        assertEquals(4, ReservationValidator.seatsAt(7));
        assertEquals(6, ReservationValidator.seatsAt(18));
        assertEquals(8, ReservationValidator.seatsAt(20));
        assertThrows(CafeException.class, () -> ReservationValidator.seatsAt(0));
        assertThrows(CafeException.class, () -> ReservationValidator.seatsAt(21));
    }

    // grupul trebuie sa incapa la masa si sa aiba cel putin un om
    @Test
    void groupMustFitAtTheTable() {
        assertDoesNotThrow(() -> ReservationValidator.checkSeats(7, 4));
        assertThrows(CafeException.class, () -> ReservationValidator.checkSeats(1, 3));
        assertThrows(CafeException.class, () -> ReservationValidator.checkSeats(20, 0));
    }

    // campuri text: obligatoriu, optional, e-mail
    @Test
    void textFieldsAreChecked() throws CafeException {
        assertEquals("Catan", FieldValidator.required("  Catan ", "Name", 2, 80));
        assertThrows(CafeException.class, () -> FieldValidator.required("C", "Name", 2, 80));
        assertEquals(null, FieldValidator.optional("   ", "Phone", 20));
        assertDoesNotThrow(() -> FieldValidator.checkEmail("ana@example.com"));
        assertThrows(CafeException.class, () -> FieldValidator.checkEmail("ana.example.com"));
    }
}
