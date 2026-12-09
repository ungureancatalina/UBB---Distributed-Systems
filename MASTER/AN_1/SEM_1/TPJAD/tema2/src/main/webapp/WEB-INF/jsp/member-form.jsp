<%-- formularul pt un membru (SQL SERVER); il afiseaza MemberController.showForm, se trimite la MemberController.save --%>
<%@ page contentType="text/html;charset=UTF-8" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<c:set var="pageName" value="members"/><c:set var="pageTitle" value="${empty member.id ? 'New member' : 'Edit member'}"/>
<%@ include file="header.jspf" %>

<div class="page-head">
    <a class="back" href="members">&larr; Members</a>
    <h1>${empty member.id ? 'New member' : ('Edit member #' += member.id)}</h1>
</div>

<c:if test="${not empty error}"><div class="alert err"><c:out value="${error}"/></div></c:if>

<form class="form-card" method="post" action="members">
    <input type="hidden" name="action" value="save">
    <c:if test="${not empty member.id}"><input type="hidden" name="id" value="${member.id}"></c:if>
    <div class="grid-2">
        <label>Full name<input name="fullName" value="<c:out value='${member.fullName}'/>" required maxlength="60"></label>
        <label>E-mail<input name="email" type="email" value="<c:out value='${member.email}'/>" required maxlength="100"></label>
        <label>Phone<input name="phone" value="<c:out value='${member.phone}'/>" maxlength="20" placeholder="optional"></label>
        <label>Member since<input name="memberSince" type="date" value="${member.memberSince}"></label>
        <label>Points<input name="points" type="number" min="0" value="${member.points}"></label>
    </div>
    <div class="form-actions">
        <a class="btn btn-secondary" href="members">Cancel</a>
        <button class="btn" type="submit">Save</button>
    </div>
</form>

<%@ include file="footer.jspf" %>
