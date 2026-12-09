package ro.tpjad.cafe.reservation.dto;

import com.google.gson.JsonObject;

// jocul primit de la jetty (doar ce imi trebuie la rezervare)
public record GameInfo(int id, String name, int minPlayers, int maxPlayers) {
    // din json-ul primit de la jetty in GameInfo
    public static GameInfo fromJson(JsonObject o) {
        return new GameInfo(o.get("id").getAsInt(), o.get("name").getAsString(),
                o.get("minPlayers").getAsInt(), o.get("maxPlayers").getAsInt());
    }

    // true daca jocul merge pt atatia jucatori
    public boolean supportsPlayers(int players) {
        return players >= minPlayers && players <= maxPlayers;
    }

    // nr. de jucatori ca text pt mesaje, ex. 2-4
    public String playersText() {
        return minPlayers == maxPlayers ? String.valueOf(minPlayers) : minPlayers + "-" + maxPlayers;
    }
}
