package ro.tpjad.cafe.reservation.dto;

// o masa si daca e libera in intervalul cerut
public record TableAvailability(int id, String name, int seats, boolean free) {
}
