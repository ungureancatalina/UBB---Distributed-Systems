package ro.tpjad.cafe.reservation.config;

import java.time.LocalTime;

// regulile cafenelei: program, pas de 30 min, durata maxima, cate zile inainte, cate mese
public final class BookingRules {
    public static final LocalTime OPENS = LocalTime.of(10, 0);
    public static final LocalTime CLOSES = LocalTime.of(23, 0);
    public static final int STEP_MINUTES = 30;
    public static final int MAX_MINUTES = 240;
    public static final int MAX_DAYS_AHEAD = 30;
    public static final int TABLE_COUNT = 20;

    private BookingRules() {
    }

    // cate locuri are masa i: 1-6 -> 2, 7-14 -> 4, 15-18 -> 6, 19-20 -> 8
    public static int seatsOfTable(int i) {
        return i <= 6 ? 2 : i <= 14 ? 4 : i <= 18 ? 6 : 8;
    }
}
