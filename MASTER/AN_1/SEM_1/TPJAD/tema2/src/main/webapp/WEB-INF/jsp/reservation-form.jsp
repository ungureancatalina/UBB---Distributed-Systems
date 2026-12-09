<%-- formularul pt o rezervare (ORACLE), cu membrii din SQL SERVER si jocurile din POSTGRES; il afiseaza ReservationController.showForm, se trimite la ReservationController.save --%>
<%@ page contentType="text/html;charset=UTF-8" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<c:set var="pageName" value="reservations"/>
<c:set var="pageTitle" value="${empty reservation.id ? 'New reservation' : 'Edit reservation'}"/>
<%-- after a failed save, show exactly what the user typed --%>
<c:set var="dateValue" value="${not empty param.date ? param.date : reservation.dayText}"/>
<c:set var="startValue" value="${not empty param.start ? param.start : reservation.startText}"/>
<c:set var="endValue" value="${not empty param.end ? param.end : reservation.endText}"/>
<%@ include file="header.jspf" %>

<div class="page-head">
    <a class="back" href="reservations">&larr; Reservations</a>
    <h1>${empty reservation.id ? 'New reservation' : ('Edit reservation #' += reservation.id)}</h1>
    <p class="muted">Open 10:00-23:00, half-hour steps, at most 4 hours.</p>
</div>

<c:if test="${not empty error}"><div class="alert err"><c:out value="${error}"/></div></c:if>

<form class="form-card" method="post" action="reservations">
    <input type="hidden" name="action" value="save">
    <c:if test="${not empty reservation.id}"><input type="hidden" name="id" value="${reservation.id}"></c:if>
    <div class="grid-2">
        <label><span>Member</span>
            <select name="memberId" required>
                <option value="">- choose -</option>
                <c:forEach var="m" items="${members}">
                    <option value="${m.id}" ${m.id == reservation.memberId ? 'selected' : ''}><c:out value="${m.fullName}"/> (<c:out value="${m.email}"/>)</option>
                </c:forEach>
            </select>
        </label>
        <label><span>Game</span>
            <select name="gameId" required>
                <option value="">- choose -</option>
                <c:forEach var="g" items="${games}">
                    <option value="${g.id}" ${g.id == reservation.gameId ? 'selected' : ''}><c:out value="${g.name}"/> · ${g.playersText} players · ${g.copies} cop.</option>
                </c:forEach>
            </select>
        </label>
        <label>Date<input name="date" type="date" value="${dateValue}" required></label>
        <label>Table
            <select name="tableNo">
                <c:forEach var="t" items="${tables}">
                    <option value="${t.key}" ${t.key == reservation.tableNo ? 'selected' : ''}>Table ${t.key} · ${t.value} seats</option>
                </c:forEach>
            </select>
        </label>
        <label>Start
            <select name="start">
                <c:forEach var="t" items="${times}"><option ${t == startValue ? 'selected' : ''}>${t}</option></c:forEach>
            </select>
        </label>
        <label>End
            <select name="end">
                <c:forEach var="t" items="${times}"><option ${t == endValue ? 'selected' : ''}>${t}</option></c:forEach>
            </select>
        </label>
        <label>Players<input name="players" type="number" min="1" max="8" value="${reservation.players}" required></label>
        <%-- starea se alege doar la Edit; o rezervare noua e mereu CONFIRMED (vezi ReservationController.save) --%>
        <c:if test="${not empty reservation.id}">
            <label>Status
                <select name="status">
                    <c:forEach var="s" items="${statuses}">
                        <option value="${s}" ${s == reservation.status ? 'selected' : ''}>${s}</option>
                    </c:forEach>
                </select>
            </label>
        </c:if>
    </div>
    <label>Notes<input name="notes" value="<c:out value='${reservation.notes}'/>" maxlength="200" placeholder="optional"></label>
    <div class="form-actions">
        <a class="btn btn-secondary" href="reservations">Cancel</a>
        <button class="btn" type="submit">Save</button>
    </div>
</form>

<%@ include file="footer.jspf" %>
