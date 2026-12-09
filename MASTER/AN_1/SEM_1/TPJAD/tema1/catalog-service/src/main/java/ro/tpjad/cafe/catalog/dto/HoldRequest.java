package ro.tpjad.cafe.catalog.dto;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import ro.tpjad.cafe.catalog.exception.BadRequestException;
import ro.tpjad.cafe.catalog.model.TimeSlot;

// json-ul primit de la wildfly cand cere un exemplar: {slot, code}
public record HoldRequest(TimeSlot slot, String code) {
    // citesc slot si code din json
    public static HoldRequest fromJson(JsonObject body) throws BadRequestException {
        return new HoldRequest(TimeSlot.parse(required(body, "slot")), required(body, "code"));
    }

    // iau un camp obligatoriu; daca lipseste, eroare 400
    private static String required(JsonObject body, String field) throws BadRequestException {
        JsonElement e = body.get(field);
        if (e == null || e.isJsonNull() || e.getAsString().isBlank()) {
            throw new BadRequestException("Field '" + field + "' is required");
        }
        return e.getAsString().trim();
    }
}
