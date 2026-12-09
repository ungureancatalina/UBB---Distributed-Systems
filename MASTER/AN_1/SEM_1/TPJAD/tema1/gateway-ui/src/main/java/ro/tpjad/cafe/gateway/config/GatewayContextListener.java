package ro.tpjad.cafe.gateway.config;

import jakarta.servlet.ServletContext;
import jakarta.servlet.ServletContextEvent;
import jakarta.servlet.ServletContextListener;
import ro.tpjad.cafe.gateway.model.Upstream;
import ro.tpjad.cafe.gateway.service.ProxyService;
import ro.tpjad.cafe.gateway.service.StatusService;

import java.net.http.HttpClient;
import java.time.Duration;
import java.util.LinkedHashMap;
import java.util.Map;

// porneste o singura data cand tomcat incarca cafe.war (e declarat in web.xml ca listener)
public class GatewayContextListener implements ServletContextListener {
    private static final String PROXY_SERVICE = "proxyService";
    private static final String STATUS_SERVICE = "statusService";

    // la pornire: citesc adresele lui jetty si wildfly, fac un HttpClient si serviciile
    @Override
    public void contextInitialized(ServletContextEvent event) {
        ServletContext ctx = event.getServletContext();
        // adresele lui jetty si wildfly (din web.xml cand rulez manual, din docker-compose in docker)
        Map<String, Upstream> upstreams = new LinkedHashMap<>();
        upstreams.put("catalog", new Upstream("catalog", "catalog-service", "Jetty",
                AppConfig.readSetting(ctx, "catalog.url", "CATALOG_URL")));
        upstreams.put("booking", new Upstream("booking", "reservation-service", "WildFly",
                AppConfig.readSetting(ctx, "reservation.url", "RESERVATION_URL")));
        HttpClient http = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(3)).build();

        ctx.setAttribute(PROXY_SERVICE, new ProxyService(upstreams, http));
        ctx.setAttribute(STATUS_SERVICE, new StatusService(upstreams, http));
        upstreams.values().forEach(u ->
                ctx.log("Gateway route /api/" + u.getRoute() + "/* -> " + u.getBaseUrl() + " (" + u.getContainer() + ")"));
    }

    // de aici iau controllerele serviciile (din contextul aplicatiei)
    public static ProxyService getProxyService(ServletContext ctx) {
        return (ProxyService) ctx.getAttribute(PROXY_SERVICE);
    }

    public static StatusService getStatusService(ServletContext ctx) {
        return (StatusService) ctx.getAttribute(STATUS_SERVICE);
    }
}
