package ro.tpjad.cafe.repository;

import jakarta.ejb.Stateless;
import jakarta.persistence.EntityManager;
import jakarta.persistence.PersistenceContext;
import ro.tpjad.cafe.model.Member;

import java.util.List;

// operatiile pe tabelul members din SQL SERVER; il folosesc MemberService si ReservationService
// ejb @Stateless: fiecare metoda ruleaza in tranzactia ei (REQUIRED), doar pe baza sql server
@Stateless
public class MemberRepository {

    // EntityManager-ul unitatii membersPU (persistence.xml) -> datasource-ul MembersDS (config/DatabaseConfig)
    @PersistenceContext(unitName = "membersPU")
    private EntityManager em;

    // toti membrii, sau doar cei care contin text in nume sau e-mail
    public List<Member> findAll(String text) {
        if (text == null || text.isBlank()) {
            return em.createNamedQuery("Member.all", Member.class).getResultList();
        }
        String pattern = "%" + text.trim().toLowerCase() + "%";
        return em.createNamedQuery("Member.search", Member.class)
                .setParameter("text", pattern)
                .getResultList();
    }

    // membrul cu id-ul dat sau null
    public Member findById(long id) {
        return em.find(Member.class, id);
    }

    // membrul cu e-mailul dat (fara diferenta mari/mici) sau null; il folosesc ca sa verific ca e-mailul e unic
    public Member findByEmail(String email) {
        String cleanEmail = email.trim().toLowerCase();
        List<Member> found = em.createNamedQuery("Member.byEmail", Member.class)
                .setParameter("email", cleanEmail)
                .getResultList();
        if (found.isEmpty()) {
            return null;
        }
        return found.get(0);
    }

    // INSERT; baza genereaza id-ul si il pune in obiect
    public Member insert(Member member) {
        member.setId(null);
        em.persist(member);
        return member;
    }

    // UPDATE pe toate coloanele
    public Member update(Member member) {
        return em.merge(member);
    }

    // adaug (sau scad, cu valoare negativa) puncte; nu cobor sub 0. false daca membrul nu exista
    public boolean addPoints(long id, int points) {
        Member member = em.find(Member.class, id);
        if (member == null) {
            return false;
        }
        int newPoints = member.getPoints() + points;
        if (newPoints < 0) {
            newPoints = 0;
        }
        member.setPoints(newPoints);
        return true;
    }

    // DELETE; false daca membrul nu exista
    public boolean delete(long id) {
        Member member = em.find(Member.class, id);
        if (member == null) {
            return false;
        }
        em.remove(member);
        return true;
    }
}
