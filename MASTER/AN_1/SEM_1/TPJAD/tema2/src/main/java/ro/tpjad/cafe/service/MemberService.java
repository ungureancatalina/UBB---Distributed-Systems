package ro.tpjad.cafe.service;

import jakarta.ejb.EJB;
import jakarta.ejb.Stateless;
import jakarta.ejb.TransactionAttribute;
import jakarta.ejb.TransactionAttributeType;
import ro.tpjad.cafe.exception.BadRequestException;
import ro.tpjad.cafe.exception.CafeException;
import ro.tpjad.cafe.exception.ConflictException;
import ro.tpjad.cafe.exception.NotFoundException;
import ro.tpjad.cafe.model.Member;
import ro.tpjad.cafe.repository.MemberRepository;
import ro.tpjad.cafe.repository.ReservationRepository;

import java.time.LocalDate;
import java.util.List;

// logica pt membri (sql server); o foloseste MemberController
// NOT_SUPPORTED: serviciul nu are tranzactie, fiecare apel de repository are tranzactia lui pe o singura baza
@Stateless
@TransactionAttribute(TransactionAttributeType.NOT_SUPPORTED)
public class MemberService {

    @EJB
    private MemberRepository members;
    @EJB
    private ReservationRepository reservations;

    // lista de membri, cu filtru optional pe nume sau e-mail
    public List<Member> listMembers(String text) {
        return members.findAll(text);
    }

    // membrul cu id-ul dat; 404 daca nu exista
    public Member getMember(long id) throws CafeException {
        Member member = members.findById(id);
        if (member == null) {
            throw new NotFoundException("Member " + id + " does not exist");
        }
        return member;
    }

    // verific campurile si adaug membrul (id == null) sau il modific; e-mailul trebuie sa fie unic
    public Member saveMember(Member member) throws CafeException {
        // numele
        String fullName = FieldValidator.required(member.getFullName(), "Name", 2, 60);
        member.setFullName(fullName);

        // e-mailul (il salvez cu litere mici)
        String email = FieldValidator.required(member.getEmail(), "E-mail", 5, 100).toLowerCase();
        FieldValidator.checkEmail(email);
        member.setEmail(email);

        // telefonul (optional)
        String phone = FieldValidator.optional(member.getPhone(), "Phone", 20);
        FieldValidator.checkPhone(phone);
        member.setPhone(phone);

        // data inscrierii: daca lipseste pun azi; nu poate fi in viitor
        LocalDate today = LocalDate.now();
        if (member.getMemberSince() == null) {
            member.setMemberSince(today);
        }
        if (member.getMemberSince().isAfter(today)) {
            throw new BadRequestException("'Member since' cannot be in the future");
        }

        // punctele
        if (member.getPoints() < 0) {
            throw new BadRequestException("Points cannot be negative");
        }

        // alt membru are deja e-mailul asta?
        Member sameEmail = members.findByEmail(email);
        if (sameEmail != null) {
            boolean isSameMember = sameEmail.getId().equals(member.getId());
            if (!isSameMember) {
                throw new ConflictException("E-mail " + email + " is already used by " + sameEmail.getFullName());
            }
        }

        // fara id = membru nou (INSERT); cu id = membru existent (UPDATE)
        if (member.getId() == null) {
            return members.insert(member);
        } else {
            getMember(member.getId());   // verific ca membrul exista (altfel 404)
            return members.update(member);
        }
    }

    // sterg membrul; refuz (409) daca mai are rezervari in oracle
    public void deleteMember(long id) throws CafeException {
        Member member = getMember(id);
        long usedBy = reservations.countByMember(id);
        if (usedBy > 0) {
            throw new ConflictException("Cannot delete " + member.getFullName() + ": " + usedBy
                    + " reservation(s) belong to this member. Delete those first.");
        }
        members.delete(id);
    }
}
