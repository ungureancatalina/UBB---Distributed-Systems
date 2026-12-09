package ro.tpjad.cafe.config;

import java.time.LocalTime;

// regulile cafenelei: program, pas de 30 min, durata maxima, cate mese, puncte de fidelitate
public final class BookingRules {
    public static final LocalTime OPENS = LocalTime.of(10, 0);
    public static final LocalTime CLOSES = LocalTime.of(23, 0);
    public static final int STEP_MINUTES = 30;
    public static final int MAX_MINUTES = 240;
    public static final int TABLE_COUNT = 20;
    // cate puncte primeste membrul cand rezervarea lui trece in COMPLETED
    public static final int POINTS_PER_VISIT = 10;

    private BookingRules() {
    }

    // cate locuri are masa i: 1-6 -> 2, 7-14 -> 4, 15-18 -> 6, 19-20 -> 8
    public static int seatsOfTable(int i) {
        if (i <= 6) {
            return 2;
        } else if (i <= 14) {
            return 4;
        } else if (i <= 18) {
            return 6;
        } else {
            return 8;
        }
    }
}
