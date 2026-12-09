package ro.tpjad.cafe.gateway.model;

// un server din spate cu adresa lui: catalog -> jetty, booking -> wildfly
public class Upstream {
    private final String route;
    private final String service;
    private final String container;
    private final String baseUrl;

    // creez serverul; scot / de la finalul adresei
    public Upstream(String route, String service, String container, String baseUrl) {
        this.route = route;
        this.service = service;
        this.container = container;
        this.baseUrl = baseUrl.endsWith("/") ? baseUrl.substring(0, baseUrl.length() - 1) : baseUrl;
    }

    // getteri
    public String getRoute() { return route; }
    public String getService() { return service; }
    public String getContainer() { return container; }
    public String getBaseUrl() { return baseUrl; }
}
