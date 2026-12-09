<%-- pagina de start (welcome-file in web.xml): trimit browserul la lista de rezervari --%>
<% response.sendRedirect(request.getContextPath() + "/reservations"); %>
