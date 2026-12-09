package ro.tpjad.cafe.reservation.model;

// o rezervare (un rand din booking.reservations); asa se trimite si ca json
public class Reservation {
    private final String code;
    private final String customerName;
    private final String date;
    private final String start;
    private final String end;
    private final int players;
    private final int tableId;
    private final String tableName;
    private final int gameId;
    private final String gameName;
    private final String createdAt;
    // transient: gson nu il pune in json, deci id-ul browserului nu se trimite inapoi
    private final transient String ownerId;

    // creez rezervarea cu toate datele
    public Reservation(String code, String customerName, String date, String start, String end, int players,
                       int tableId, String tableName, int gameId, String gameName, String createdAt, String ownerId) {
        this.code = code;
        this.customerName = customerName;
        this.date = date;
        this.start = start;
        this.end = end;
        this.players = players;
        this.tableId = tableId;
        this.tableName = tableName;
        this.gameId = gameId;
        this.gameName = gameName;
        this.createdAt = createdAt;
        this.ownerId = ownerId;
    }

    // intervalul ca text, in forma pe care o intelege jetty
    public String toSlotText() {
        return date + " " + start + "-" + end;
    }

    // getteri
    public String getCode() { return code; }
    public String getCustomerName() { return customerName; }
    public String getDate() { return date; }
    public String getStart() { return start; }
    public String getEnd() { return end; }
    public int getPlayers() { return players; }
    public int getTableId() { return tableId; }
    public String getTableName() { return tableName; }
    public int getGameId() { return gameId; }
    public String getGameName() { return gameName; }
    public String getCreatedAt() { return createdAt; }
    public String getOwnerId() { return ownerId; }
}
