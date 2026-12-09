package ro.tpjad.cafe.reservation.model;

// o masa din cafenea (un rand din booking.cafe_tables)
public class CafeTable {
    private final int id;
    private final String name;
    private final int seats;

    // creez masa
    public CafeTable(int id, String name, int seats) {
        this.id = id;
        this.name = name;
        this.seats = seats;
    }

    // getteri
    public int getId() { return id; }
    public String getName() { return name; }
    public int getSeats() { return seats; }
}
