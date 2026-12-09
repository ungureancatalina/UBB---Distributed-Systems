package ro.tpjad.cafe.model;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.NamedQuery;
import jakarta.persistence.Table;

import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;

// o rezervare = un rand din tabelul reservations din ORACLE (unitatea reservationsPU din persistence.xml)
// leaga celelalte doua baze: member_id -> members.id (sql server), game_id -> games.id (postgres)
// o cheie straina nu poate trece de pe un server pe altul, asa ca legaturile le verifica ReservationService
@Entity
@Table(name = "reservations")
@NamedQuery(name = "Reservation.all", query = "SELECT r FROM Reservation r ORDER BY r.startAt DESC")
@NamedQuery(name = "Reservation.countByMember", query = "SELECT COUNT(r) FROM Reservation r WHERE r.memberId = :id")
@NamedQuery(name = "Reservation.countByGame", query = "SELECT COUNT(r) FROM Reservation r WHERE r.gameId = :id")
@NamedQuery(name = "Reservation.overlappingTable", query = "SELECT r FROM Reservation r"
        + " WHERE r.tableNo = :tableNo AND r.status = :status AND r.startAt < :endAt AND r.endAt > :startAt"
        + " AND r.id <> :self")
@NamedQuery(name = "Reservation.overlappingGame", query = "SELECT r FROM Reservation r"
        + " WHERE r.gameId = :gameId AND r.status = :status AND r.startAt < :endAt AND r.endAt > :startAt"
        + " AND r.id <> :self")
public class Reservation {

    private static final DateTimeFormatter DAY = DateTimeFormatter.ofPattern("yyyy-MM-dd");
    private static final DateTimeFormatter HOUR = DateTimeFormatter.ofPattern("HH:mm");

    // cheia primara, o genereaza baza de date
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    // legatura spre members.id din sql server
    @Column(name = "member_id", nullable = false)
    private Long memberId;

    // legatura spre games.id din postgres
    @Column(name = "game_id", nullable = false)
    private Long gameId;

    // numarul mesei, 1-20
    @Column(name = "table_no", nullable = false)
    private int tableNo;

    @Column(name = "start_at", nullable = false)
    private LocalDateTime startAt;

    @Column(name = "end_at", nullable = false)
    private LocalDateTime endAt;

    @Column(nullable = false)
    private int players;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 10)
    private ReservationStatus status = ReservationStatus.CONFIRMED;

    @Column(length = 200)
    private String notes;

    // constructor gol, cerut de jpa
    public Reservation() {
    }

    // creez o rezervare noua (id-ul il pune baza la salvare)
    public Reservation(Long memberId, Long gameId, int tableNo, LocalDateTime startAt, LocalDateTime endAt,
                       int players, ReservationStatus status, String notes) {
        this.memberId = memberId;
        this.gameId = gameId;
        this.tableNo = tableNo;
        this.startAt = startAt;
        this.endAt = endAt;
        this.players = players;
        this.status = status;
        this.notes = notes;
    }

    // data si orele ca text, pt paginile jsp (tagurile jstl nu stiu java.time)

    // ziua, ex. "2026-11-19"
    public String getDayText() {
        if (startAt == null) {
            return "";
        }
        return startAt.format(DAY);
    }

    // ora de inceput, ex. "18:00"
    public String getStartText() {
        if (startAt == null) {
            return "";
        }
        return startAt.format(HOUR);
    }

    // ora de sfarsit, ex. "20:00"
    public String getEndText() {
        if (endAt == null) {
            return "";
        }
        return endAt.format(HOUR);
    }

    // getteri si setteri

    public Long getId() {
        return id;
    }

    public void setId(Long id) {
        this.id = id;
    }

    public Long getMemberId() {
        return memberId;
    }

    public void setMemberId(Long memberId) {
        this.memberId = memberId;
    }

    public Long getGameId() {
        return gameId;
    }

    public void setGameId(Long gameId) {
        this.gameId = gameId;
    }

    public int getTableNo() {
        return tableNo;
    }

    public void setTableNo(int tableNo) {
        this.tableNo = tableNo;
    }

    public LocalDateTime getStartAt() {
        return startAt;
    }

    public void setStartAt(LocalDateTime startAt) {
        this.startAt = startAt;
    }

    public LocalDateTime getEndAt() {
        return endAt;
    }

    public void setEndAt(LocalDateTime endAt) {
        this.endAt = endAt;
    }

    public int getPlayers() {
        return players;
    }

    public void setPlayers(int players) {
        this.players = players;
    }

    public ReservationStatus getStatus() {
        return status;
    }

    public void setStatus(ReservationStatus status) {
        this.status = status;
    }

    public String getNotes() {
        return notes;
    }

    public void setNotes(String notes) {
        this.notes = notes;
    }
}
