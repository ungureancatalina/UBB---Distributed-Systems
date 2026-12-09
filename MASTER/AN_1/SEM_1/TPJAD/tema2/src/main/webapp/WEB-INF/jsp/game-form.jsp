<%-- formularul pt un joc (POSTGRESQL); il afiseaza GameController.showForm, se trimite la GameController.save --%>
<%@ page contentType="text/html;charset=UTF-8" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<c:set var="pageName" value="games"/><c:set var="pageTitle" value="${empty game.id ? 'New game' : 'Edit game'}"/>
<%@ include file="header.jspf" %>

<div class="page-head">
    <a class="back" href="games">&larr; Games</a>
    <h1>${empty game.id ? 'New game' : ('Edit game #' += game.id)}</h1>
</div>

<c:if test="${not empty error}"><div class="alert err"><c:out value="${error}"/></div></c:if>

<form class="form-card" method="post" action="games">
    <input type="hidden" name="action" value="save">
    <c:if test="${not empty game.id}"><input type="hidden" name="id" value="${game.id}"></c:if>
    <div class="grid-2">
        <label>Name<input name="name" value="<c:out value='${game.name}'/>" required maxlength="80"></label>
        <label>Category<input name="category" value="<c:out value='${game.category}'/>" required maxlength="30"
                              list="categories"></label>
        <label>Min. players<input name="minPlayers" type="number" min="1" max="20" value="${game.minPlayers}" required></label>
        <label>Max. players<input name="maxPlayers" type="number" min="1" max="20" value="${game.maxPlayers}" required></label>
        <label>Play time (min)<input name="playTime" type="number" min="5" max="600" step="5" value="${game.playTime}" required></label>
        <label>Copies on the shelf<input name="copies" type="number" min="0" max="50" value="${game.copies}" required></label>
        <label>Difficulty
            <select name="difficulty">
                <c:forEach var="d" items="${difficulties}">
                    <option value="${d}" ${d == game.difficulty ? 'selected' : ''}>${d}</option>
                </c:forEach>
            </select>
        </label>
    </div>
    <label>Description<input name="description" value="<c:out value='${game.description}'/>" maxlength="255"></label>
    <datalist id="categories">
        <option value="Strategy"><option value="Family"><option value="Party"><option value="Abstract"><option value="Cooperative">
    </datalist>
    <div class="form-actions">
        <a class="btn btn-secondary" href="games">Cancel</a>
        <button class="btn" type="submit">Save</button>
    </div>
</form>

<%@ include file="footer.jspf" %>
