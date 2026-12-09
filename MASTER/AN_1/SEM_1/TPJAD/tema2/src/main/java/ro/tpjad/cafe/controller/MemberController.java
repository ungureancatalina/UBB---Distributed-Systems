package ro.tpjad.cafe.controller;

import jakarta.ejb.EJB;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import ro.tpjad.cafe.exception.CafeException;
import ro.tpjad.cafe.model.Member;
import ro.tpjad.cafe.service.MemberService;
import ro.tpjad.cafe.util.FormUtil;

import java.io.IOException;
import java.time.LocalDate;

// servlet pe /members (vezi web.xml): CRUD pt membrii din SQL SERVER; paginile members.jsp si member-form.jsp
public class MemberController extends BaseController {

    // ejb-ul cu logica membrilor, il injecteaza wildfly
    @EJB
    private MemberService memberService;

    // lista de membri, cu cautare dupa ?q=
    @Override
    protected void showList(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        String q = FormUtil.readText(req, "q");
        req.setAttribute("q", q);
        req.setAttribute("members", memberService.listMembers(q));
        render(req, resp, "members.jsp");
    }

    // formular gol (membru nou) sau completat cu membrul din baza
    @Override
    protected void showForm(HttpServletRequest req, HttpServletResponse resp, Long id)
            throws CafeException, ServletException, IOException {
        Member member;
        if (id == null) {
            // membru nou: formular gol, cu data de azi
            member = new Member("", "", "", LocalDate.now(), 0);
        } else {
            // membru existent: il iau din baza
            member = memberService.getMember(id);
        }
        req.setAttribute("member", member);
        showFormAgain(req, resp);
    }

    // citesc campurile din member-form.jsp si salvez membrul
    @Override
    protected String save(HttpServletRequest req) throws CafeException {
        Member member = new Member();
        req.setAttribute("member", member);   // daca salvarea esueaza, formularul arata ce a scris utilizatorul
        member.setId(FormUtil.readId(req, "id"));
        member.setFullName(FormUtil.readText(req, "fullName"));
        member.setEmail(FormUtil.readText(req, "email"));
        member.setPhone(FormUtil.readText(req, "phone"));
        member.setMemberSince(FormUtil.readDate(req, "memberSince", "Member since"));

        // punctele sunt optionale: daca nu e scris nimic, pun 0
        String pointsText = FormUtil.readText(req, "points");
        if (pointsText == null) {
            member.setPoints(0);
        } else {
            member.setPoints(FormUtil.readInt(req, "points", "Points"));
        }

        boolean isNew = member.getId() == null;
        Member saved = memberService.saveMember(member);

        String whatHappened;
        if (isNew) {
            whatHappened = "added";
        } else {
            whatHappened = "updated";
        }
        return "Member \"" + saved.getFullName() + "\" " + whatHappened + " (id " + saved.getId() + ")";
    }

    // sterg membrul (MemberService refuza daca are rezervari)
    @Override
    protected String delete(long id) throws CafeException {
        Member member = memberService.getMember(id);
        String name = member.getFullName();
        memberService.deleteMember(id);
        return "Member \"" + name + "\" deleted";
    }

    // afisez member-form.jsp
    @Override
    protected void showFormAgain(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        render(req, resp, "member-form.jsp");
    }
}
