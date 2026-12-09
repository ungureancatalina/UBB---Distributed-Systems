<%-- lista de rezervari (ORACLE) cu numele membrului (SQL SERVER) si al jocului (POSTGRES) = pagina cu date din toate 3 bazele; o afiseaza ReservationController.showList (/reservations) --%>
<%@ page contentType="text/html;charset=UTF-8" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<c:set var="pageName" value="reservations"/><c:set var="pageTitle" value="Reservations"/>
<%@ include file="header.jspf" %>

<div class="page-head row">
    <div>
        <h1>Reservations</h1>
        <p class="muted">Who booked which table and game, and when.</p>
    </div>
    <a class="btn" href="?action=new">+ New reservation</a>
</div>

<form class="toolbar" method="get">
    <label>Status
        <select name="status" onchange="this.form.submit()">
            <option value="">All</option>
            <c:forEach var="s" items="${statuses}">
                <option value="${s}" ${s == status ? 'selected' : ''}>${s}</option>
            </c:forEach>
        </select>
    </label>
</form>

<div class="table-wrap">
    <table class="data">
        <thead><tr><th>#</th><th>Date</th><th>Time</th><th>Member</th>
            <th>Game</th><th>Table</th><th>Players</th><th>Status</th><th></th></tr></thead>
        <tbody>
        <c:forEach var="v" items="${reservations}">
            <c:set var="r" value="${v.reservation}"/>
            <tr>
                <td class="num muted">${r.id}</td>
                <td class="num">${r.dayText}</td>
                <td class="num">${r.startText}-${r.endText}</td>
                <td><c:out value="${v.memberName}"/></td>
                <td><c:out value="${v.gameName}"/><c:if test="${not empty r.notes}"><span class="sub"><c:out value="${r.notes}"/></span></c:if></td>
                <td class="num">Table ${r.tableNo}</td>
                <td class="num">${r.players}</td>
                <td><span class="badge ${r.status}">${r.status}</span></td>
                <td class="actions">
                    <a class="btn btn-secondary btn-small" href="?action=edit&amp;id=${r.id}">Edit</a>
                    <form class="inline confirm" method="post" data-confirm="Delete reservation #${r.id}?">
                        <input type="hidden" name="action" value="delete"><input type="hidden" name="id" value="${r.id}">
                        <button class="btn btn-danger btn-small">Delete</button>
                    </form>
                </td>
            </tr>
        </c:forEach>
        <c:if test="${empty reservations}"><tr><td colspan="9" class="empty">No reservations.</td></tr></c:if>
        </tbody>
    </table>
</div>

<%@ include file="footer.jspf" %>
