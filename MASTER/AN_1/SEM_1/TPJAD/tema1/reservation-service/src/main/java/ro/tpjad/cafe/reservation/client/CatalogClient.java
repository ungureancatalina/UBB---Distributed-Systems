package ro.tpjad.cafe.reservation.client;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import ro.tpjad.cafe.reservation.dto.GameInfo;
import ro.tpjad.cafe.reservation.exception.ReservationException;
import ro.tpjad.cafe.reservation.exception.ServiceUnavailableException;

import java.io.IOException;
import java.net.URI;
import java.net.URLEncoder;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.Optional;

// clientul http prin care wildfly vorbeste cu jetty (catalogul de jocuri)
public class CatalogClient {
    private static final Duration TIMEOUT = Duration.ofSeconds(5);
    private static final Duration HEALTH_TIMEOUT = Duration.ofSeconds(1);

    private final String baseUrl;
    private final HttpClient http;

    // adresa lui jetty vine din ReservationContextListener (web.xml sau docker)
    public CatalogClient(String baseUrl) {
        this.baseUrl = baseUrl.endsWith("/") ? baseUrl.substring(0, baseUrl.length() - 1) : baseUrl;
        this.http = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(3)).build();
    }

    // adresa lui jetty (o arat in health)
    public String getBaseUrl() {
        return baseUrl;
    }

    // request la jetty: GET /api/games/{id} -> iau datele jocului
    public Optional<GameInfo> getGame(int gameId) throws ReservationException {
        HttpResponse<String> r = send(HttpRequest.newBuilder(uri("/api/games/" + gameId)).GET());
        if (r.statusCode() == 404) {
            return Optional.empty();
        }
        return Optional.of(GameInfo.fromJson(parse(r)));
    }

    // request la jetty: POST /api/games/{id}/holds -> tin un exemplar din joc pt rezervare
    public JsonObject holdGameCopy(int gameId, String slotKey, String code) throws ReservationException {
        JsonObject body = new JsonObject();
        body.addProperty("slot", slotKey);
        body.addProperty("code", code);
        HttpResponse<String> r = send(HttpRequest.newBuilder(uri("/api/games/" + gameId + "/holds"))
                .header("Content-Type", "application/json")
                .POST(HttpRequest.BodyPublishers.ofString(body.toString())));
        return parse(r);
    }

    // request la jetty: DELETE /api/games/{id}/holds/{cod} -> dau exemplarul inapoi
    public boolean releaseGameCopy(int gameId, String code) throws ReservationException {
        HttpResponse<String> r = send(HttpRequest.newBuilder(
                uri("/api/games/" + gameId + "/holds/" + URLEncoder.encode(code, StandardCharsets.UTF_8))).DELETE());
        return r.statusCode() == 200;
    }

    // request la jetty: GET /api/health -> vad daca jetty merge (timeout scurt)
    public JsonObject checkHealth() throws ReservationException {
        return parse(send(HttpRequest.newBuilder(uri("/api/health")).GET(), HEALTH_TIMEOUT));
    }

    // adresa completa: adresa lui jetty + calea
    private URI uri(String path) {
        return URI.create(baseUrl + path);
    }

    // trimit cu timeout-ul normal
    private HttpResponse<String> send(HttpRequest.Builder builder) throws ReservationException {
        return send(builder, TIMEOUT);
    }

    // trimit requestul; daca jetty nu raspunde, arunc eroare 503
    private HttpResponse<String> send(HttpRequest.Builder builder, Duration timeout) throws ReservationException {
        HttpRequest request = builder.timeout(timeout).header("Accept", "application/json").build();
        try {
            // aici pleaca efectiv requestul de la wildfly la jetty (toate cele 3 de mai sus ajung aici)
            return http.send(request, HttpResponse.BodyHandlers.ofString());
        } catch (IOException e) {
            throw new ServiceUnavailableException("Catalog service (Jetty) is unreachable at " + baseUrl, e);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new ServiceUnavailableException("Interrupted while calling the catalog service", e);
        }
    }

    // citesc raspunsul json; daca jetty a raspuns cu eroare, o arunc mai departe cu acelasi cod
    private static JsonObject parse(HttpResponse<String> r) throws ReservationException {
        JsonObject json;
        try {
            json = JsonParser.parseString(r.body()).getAsJsonObject();
        } catch (RuntimeException e) {
            throw new ReservationException(502, "Catalog service returned an invalid answer (HTTP " + r.statusCode() + ")");
        }
        if (r.statusCode() >= 300) {
            String msg = json.has("error") ? json.get("error").getAsString() : "Catalog error " + r.statusCode();
            throw new ReservationException(r.statusCode(), msg);
        }
        return json;
    }
}
