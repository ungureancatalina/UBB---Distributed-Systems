package ro.tpjad.cafe.gateway.service;

import com.google.gson.JsonElement;
import com.google.gson.JsonParser;
import ro.tpjad.cafe.gateway.dto.NodeStatus;
import ro.tpjad.cafe.gateway.model.Upstream;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

// verifica daca merg jetty si wildfly (cere /api/health de la fiecare)
public class StatusService {
    private final Map<String, Upstream> upstreams;
    private final HttpClient http;

    // primeste lista de servere si HttpClient-ul (din GatewayContextListener)
    public StatusService(Map<String, Upstream> upstreams, HttpClient http) {
        this.upstreams = upstreams;
        this.http = http;
    }

    // starea lui tomcat (merge, altfel n-ar raspunde) + starea fiecarui server din spate
    public List<NodeStatus> checkAllServices(String selfUrl, String serverInfo) {
        List<NodeStatus> nodes = new ArrayList<>();
        nodes.add(new NodeStatus("gateway-ui", "Tomcat", "UP", serverInfo, selfUrl, null, null, null));
        for (Upstream u : upstreams.values()) {
            nodes.add(checkService(u));
        }
        return nodes;
    }

    // request la /api/health al unui server; daca nu raspunde, e DOWN
    private NodeStatus checkService(Upstream u) {
        long start = System.nanoTime();
        try {
            HttpResponse<String> r = http.send(
                    HttpRequest.newBuilder(URI.create(u.getBaseUrl() + "/api/health"))
                            .timeout(Duration.ofSeconds(3)).GET().build(),
                    HttpResponse.BodyHandlers.ofString());
            long ms = (System.nanoTime() - start) / 1_000_000;
            JsonElement health = JsonParser.parseString(r.body());
            return new NodeStatus(u.getService(), u.getContainer(), r.statusCode() == 200 ? "UP" : "DOWN",
                    health.getAsJsonObject().get("server").getAsString(), u.getBaseUrl(), ms, health, null);
        } catch (Exception e) {
            if (e instanceof InterruptedException) {
                Thread.currentThread().interrupt();
            }
            return new NodeStatus(u.getService(), u.getContainer(), "DOWN", null, u.getBaseUrl(), null, null,
                    e.getClass().getSimpleName());
        }
    }
}
