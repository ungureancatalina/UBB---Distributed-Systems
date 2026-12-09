<%-- lista de jocuri (POSTGRESQL); o afiseaza GameController.showList (/games) --%>
<%@ page contentType="text/html;charset=UTF-8" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<c:set var="pageName" value="games"/><c:set var="pageTitle" value="Games"/>
<%@ include file="header.jspf" %>

<div class="page-head row">
    <div>
        <h1>Games</h1>
        <p class="muted">The games on the shelf.</p>
    </div>
    <a class="btn" href="?action=new">+ New game</a>
</div>

<form class="toolbar" method="get">
    <label>Search<input name="q" value="<c:out value='${q}'/>" placeholder="Name or category"></label>
    <div class="toolbar-actions">
        <button class="btn btn-secondary" type="submit">Search</button>
        <c:if test="${not empty q}"><a class="btn btn-secondary" href="games">Clear</a></c:if>
    </div>
</form>

<div class="table-wrap">
    <table class="data">
        <thead><tr><th>ID</th><th>Game</th><th>Category</th><th>Players</th><th>Time</th><th>Difficulty</th><th>Copies</th><th></th></tr></thead>
        <tbody>
        <c:forEach var="g" items="${games}">
            <tr>
                <td class="num muted">${g.id}</td>
                <td><b><c:out value="${g.name}"/></b><span class="sub"><c:out value="${g.description}"/></span></td>
                <td><c:out value="${g.category}"/></td>
                <td class="num">${g.playersText}</td>
                <td class="num">${g.playTime} min</td>
                <td><span class="badge ${g.difficulty}">${g.difficulty}</span></td>
                <td class="num">${g.copies}</td>
                <td class="actions">
                    <a class="btn btn-secondary btn-small" href="?action=edit&amp;id=${g.id}">Edit</a>
                    <form class="inline confirm" method="post" data-confirm="Delete <c:out value='${g.name}'/>?">
                        <input type="hidden" name="action" value="delete"><input type="hidden" name="id" value="${g.id}">
                        <button class="btn btn-danger btn-small">Delete</button>
                    </form>
                </td>
            </tr>
        </c:forEach>
        <c:if test="${empty games}"><tr><td colspan="8" class="empty">No games found.</td></tr></c:if>
        </tbody>
    </table>
</div>

<%@ include file="footer.jspf" %>
