package ro.tpjad.cafe.model;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.NamedQuery;
import jakarta.persistence.Table;

import java.time.LocalDate;

// un membru al clubului = un rand din tabelul members din SQL SERVER (unitatea membersPU din persistence.xml)
// reservations.member_id (oracle) arata spre id-ul de aici
@Entity
@Table(name = "members")
@NamedQuery(name = "Member.all", query = "SELECT m FROM Member m ORDER BY m.fullName")
@NamedQuery(name = "Member.search", query = "SELECT m FROM Member m WHERE LOWER(m.fullName) LIKE :text"
        + " OR LOWER(m.email) LIKE :text ORDER BY m.fullName")
@NamedQuery(name = "Member.byEmail", query = "SELECT m FROM Member m WHERE LOWER(m.email) = :email")
public class Member {

    // cheia primara, o genereaza baza de date
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "full_name", nullable = false, length = 60)
    private String fullName;

    // unic in tabel (UNIQUE)
    @Column(nullable = false, unique = true, length = 100)
    private String email;

    @Column(length = 20)
    private String phone;

    @Column(name = "member_since", nullable = false)
    private LocalDate memberSince;

    // puncte de fidelitate: +10 pt fiecare rezervare COMPLETED
    @Column(nullable = false)
    private int points;

    // constructor gol, cerut de jpa
    public Member() {
    }

    // creez un membru nou (id-ul il pune baza la salvare)
    public Member(String fullName, String email, String phone, LocalDate memberSince, int points) {
        this.fullName = fullName;
        this.email = email;
        this.phone = phone;
        this.memberSince = memberSince;
        this.points = points;
    }

    // getteri si setteri

    public Long getId() {
        return id;
    }

    public void setId(Long id) {
        this.id = id;
    }

    public String getFullName() {
        return fullName;
    }

    public void setFullName(String fullName) {
        this.fullName = fullName;
    }

    public String getEmail() {
        return email;
    }

    public void setEmail(String email) {
        this.email = email;
    }

    public String getPhone() {
        return phone;
    }

    public void setPhone(String phone) {
        this.phone = phone;
    }

    public LocalDate getMemberSince() {
        return memberSince;
    }

    public void setMemberSince(LocalDate memberSince) {
        this.memberSince = memberSince;
    }

    public int getPoints() {
        return points;
    }

    public void setPoints(int points) {
        this.points = points;
    }
}
