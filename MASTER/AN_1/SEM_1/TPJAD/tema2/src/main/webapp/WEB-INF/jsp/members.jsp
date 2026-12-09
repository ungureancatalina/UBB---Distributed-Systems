<%-- lista de membri (SQL SERVER); o afiseaza MemberController.showList (/members) --%>
<%@ page contentType="text/html;charset=UTF-8" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<c:set var="pageName" value="members"/><c:set var="pageTitle" value="Members"/>
<%@ include file="header.jspf" %>

<div class="page-head row">
    <div>
        <h1>Members</h1>
        <p class="muted">A member earns 10 points for every completed reservation.</p>
    </div>
    <a class="btn" href="?action=new">+ New member</a>
</div>

<form class="toolbar" method="get">
    <label>Search<input name="q" value="<c:out value='${q}'/>" placeholder="Name or e-mail"></label>
    <div class="toolbar-actions">
        <button class="btn btn-secondary" type="submit">Search</button>
        <c:if test="${not empty q}"><a class="btn btn-secondary" href="members">Clear</a></c:if>
    </div>
</form>

<div class="table-wrap">
    <table class="data">
        <thead><tr><th>ID</th><th>Name</th><th>E-mail</th><th>Phone</th><th>Member since</th><th>Points</th><th></th></tr></thead>
        <tbody>
        <c:forEach var="m" items="${members}">
            <tr>
                <td class="num muted">${m.id}</td>
                <td><b><c:out value="${m.fullName}"/></b></td>
                <td><c:out value="${m.email}"/></td>
                <td class="num"><c:out value="${empty m.phone ? '-' : m.phone}"/></td>
                <td class="num">${m.memberSince}</td>
                <td class="num"><span class="points">${m.points}</span></td>
                <td class="actions">
                    <a class="btn btn-secondary btn-small" href="?action=edit&amp;id=${m.id}">Edit</a>
                    <form class="inline confirm" method="post" data-confirm="Delete <c:out value='${m.fullName}'/>?">
                        <input type="hidden" name="action" value="delete"><input type="hidden" name="id" value="${m.id}">
                        <button class="btn btn-danger btn-small">Delete</button>
                    </form>
                </td>
            </tr>
        </c:forEach>
        <c:if test="${empty members}"><tr><td colspan="7" class="empty">No members found.</td></tr></c:if>
        </tbody>
    </table>
</div>

<%@ include file="footer.jspf" %>
