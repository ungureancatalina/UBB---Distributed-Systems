<%-- pagina de eroare (declarata in web.xml la error-page) --%>
<%@ page contentType="text/html;charset=UTF-8" isErrorPage="true" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<c:set var="pageName" value=""/><c:set var="pageTitle" value="Error"/>
<%@ include file="header.jspf" %>

<div class="page-head">
    <h1>Something went wrong</h1>
    <p class="muted">Status ${requestScope['jakarta.servlet.error.status_code']}</p>
</div>
<div class="alert err"><c:out value="${requestScope['jakarta.servlet.error.message']}"/></div>
<a class="btn" href="${pageContext.request.contextPath}/reservations">Back to the reservations</a>

<%@ include file="footer.jspf" %>
