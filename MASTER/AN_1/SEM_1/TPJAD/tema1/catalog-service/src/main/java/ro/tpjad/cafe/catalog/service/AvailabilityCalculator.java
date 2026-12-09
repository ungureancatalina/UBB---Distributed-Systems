package ro.tpjad.cafe.catalog.service;

import ro.tpjad.cafe.catalog.model.TimeSlot;

import java.util.ArrayList;
import java.util.List;

// calculez cate exemplare sunt ocupate in acelasi timp; il folosesc GameService si HoldService
final class AvailabilityCalculator {
    private AvailabilityCalculator() {
    }

    // cate exemplare sunt folosite in momentul cel mai aglomerat din interval. numarul se schimba
    // doar cand incepe un hold, deci e destul sa verific inceputul intervalului si inceputul fiecarui hold
    static int maxHoldsAtSameTime(List<TimeSlot> overlapping, TimeSlot slot) {
        int busiest = 0;
        List<TimeSlot> probes = new ArrayList<>(overlapping);
        probes.add(slot);
        for (TimeSlot p : probes) {
            if (!slot.containsMoment(p.getStart())) continue;
            int running = 0;
            for (TimeSlot h : overlapping) {
                if (h.containsMoment(p.getStart())) running++;
            }
            busiest = Math.max(busiest, running);
        }
        return busiest;
    }
}
