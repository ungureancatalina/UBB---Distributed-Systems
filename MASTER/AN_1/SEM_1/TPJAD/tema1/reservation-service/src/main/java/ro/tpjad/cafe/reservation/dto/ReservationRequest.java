package ro.tpjad.cafe.reservation.dto;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import ro.tpjad.cafe.reservation.exception.BadRequestException;

// datele unei rezervari noi, venite din browser ca json
public class ReservationRequest {
    private final String customerName;
    private final String date;
    private final String start;
    private final String end;
    private final int players;
    private final int tableId;
    private final int gameId;
    private final String ownerId;

    // creez cererea cu toate datele
    public ReservationRequest(String customerName, String date, String start, String end,
                              int players, int tableId, int gameId, String ownerId) {
        this.customerName = customerName;
        this.date = date;
        this.start = start;
        this.end = end;
        this.players = players;
        this.tableId = tableId;
        this.gameId = gameId;
        this.ownerId = ownerId;
    }

    // citesc campurile din json; daca lipseste ceva, eroare 400
    public static ReservationRequest fromJson(JsonObject o) throws BadRequestException {
        return new ReservationRequest(str(o, "customerName"), str(o, "date"), str(o, "start"), str(o, "end"),
                num(o, "players"), num(o, "tableId"), num(o, "gameId"), str(o, "ownerId"));
    }

    // un camp text obligatoriu
    private static String str(JsonObject o, String field) throws BadRequestException {
        JsonElement e = o.get(field);
        if (e == null || e.isJsonNull() || !e.isJsonPrimitive() || e.getAsString().isBlank()) {
            throw new BadRequestException("Field '" + field + "' is required");
        }
        return e.getAsString().trim();
    }

    // un camp numar obligatoriu
    private static int num(JsonObject o, String field) throws BadRequestException {
        try {
            return Integer.parseInt(str(o, field));
        } catch (NumberFormatException ex) {
            throw new BadRequestException("Field '" + field + "' must be a whole number");
        }
    }

    // getteri
    public String getCustomerName() { return customerName; }
    public String getDate() { return date; }
    public String getStart() { return start; }
    public String getEnd() { return end; }
    public int getPlayers() { return players; }
    public int getTableId() { return tableId; }
    public int getGameId() { return gameId; }
    public String getOwnerId() { return ownerId; }
}
