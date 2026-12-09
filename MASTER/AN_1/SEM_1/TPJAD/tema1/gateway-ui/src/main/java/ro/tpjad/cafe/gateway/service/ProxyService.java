package ro.tpjad.cafe.gateway.service;

import ro.tpjad.cafe.gateway.dto.ProxyResponse;
import ro.tpjad.cafe.gateway.exception.GatewayException;
import ro.tpjad.cafe.gateway.exception.UpstreamUnavailableException;
import ro.tpjad.cafe.gateway.model.Upstream;

import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.Map;
import java.util.Set;

// logica gateway-ului: alege serverul si trimite requestul mai departe cu HttpClient
public class ProxyService {
    private static final Set<String> ALLOWED = Set.of("GET", "POST", "DELETE");
    private static final Duration TIMEOUT = Duration.ofSeconds(10);

    private final Map<String, Upstream> upstreams;
    private final HttpClient http;

    // primeste lista de servere si HttpClient-ul (din GatewayContextListener)
    public ProxyService(Map<String, Upstream> upstreams, HttpClient http) {
        this.upstreams = upstreams;
        this.http = http;
    }

    // verific metoda si calea, fac adresa la jetty/wildfly si trimit requestul exact cum a venit
    public ProxyResponse forwardRequest(String method, String path, String query, String contentType, byte[] body)
            throws GatewayException {
        if (!ALLOWED.contains(method)) {
            throw new GatewayException(405, "Method " + method + " not supported");
        }
        if (path == null || path.length() < 2) {
            throw new GatewayException(404, "Use /api/catalog/... or /api/booking/...");
        }
        int slash = path.indexOf('/', 1);
        String route = slash < 0 ? path.substring(1) : path.substring(1, slash);
        String rest = slash < 0 ? "" : path.substring(slash);
        // aleg serverul dupa prima parte din cale: catalog -> jetty, booking -> wildfly
        Upstream target = upstreams.get(route);
        if (target == null) {
            throw new GatewayException(404, "Unknown service '" + route + "'");
        }

        String url = target.getBaseUrl() + "/api" + rest + (query == null ? "" : "?" + query);
        HttpRequest.Builder out = HttpRequest.newBuilder(URI.create(url))
                .timeout(TIMEOUT)
                .header("Accept", "application/json");
        if ("POST".equals(method)) {
            out.header("Content-Type", contentType == null ? "application/json" : contentType)
                    .POST(HttpRequest.BodyPublishers.ofByteArray(body));
        } else {
            out.method(method, HttpRequest.BodyPublishers.noBody());
        }

        long start = System.nanoTime();
        try {
            // aici tomcat face request la jetty sau wildfly si asteapta raspunsul
            HttpResponse<byte[]> answer = http.send(out.build(), HttpResponse.BodyHandlers.ofByteArray());
            return new ProxyResponse(target, url, answer.statusCode(),
                    answer.headers().firstValue("Content-Type").orElse("application/json"), answer.body(),
                    (System.nanoTime() - start) / 1_000_000);
        } catch (IOException e) {
            throw new UpstreamUnavailableException(target, e);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new UpstreamUnavailableException(target, e);
        }
    }
}
