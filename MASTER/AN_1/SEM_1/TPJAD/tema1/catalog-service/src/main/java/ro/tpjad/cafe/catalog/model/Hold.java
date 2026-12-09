package ro.tpjad.cafe.catalog.model;

// un exemplar dintr-un joc tinut pt o rezervare (un rand din catalog.holds)
public class Hold {
    private final String code;
    private final int gameId;
    private final TimeSlot slot;

    // creez exemplarul tinut: codul rezervarii, jocul si intervalul
    public Hold(String code, int gameId, TimeSlot slot) {
        this.code = code;
        this.gameId = gameId;
        this.slot = slot;
    }

    // getteri
    public String getCode() { return code; }
    public int getGameId() { return gameId; }
    public TimeSlot getSlot() { return slot; }
}
