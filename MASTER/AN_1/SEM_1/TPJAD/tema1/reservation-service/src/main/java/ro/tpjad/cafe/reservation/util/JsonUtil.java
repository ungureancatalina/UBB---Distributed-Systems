package ro.tpjad.cafe.reservation.util;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonObject;
import com.google.gson.JsonParseException;
import com.google.gson.JsonParser;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import ro.tpjad.cafe.reservation.exception.BadRequestException;

import java.io.IOException;
import java.util.Map;

// functii mici pt json, folosite de controllere
public final class JsonUtil {
    public static final Gson GSON = new GsonBuilder().disableHtmlEscaping().create();

    private JsonUtil() {
    }

    // scriu raspunsul ca json, cu codul http dat
    public static void writeJson(HttpServletResponse resp, int status, Object body) throws IOException {
        resp.setStatus(status);
        resp.setContentType("application/json");
        resp.setCharacterEncoding("UTF-8");
        resp.getWriter().write(GSON.toJson(body));
    }

    // scriu o eroare ca json: {error, status}
    public static void writeError(HttpServletResponse resp, int status, String message) throws IOException {
        writeJson(resp, status, Map.of("error", message, "status", status));
    }

    // citesc corpul requestului ca obiect json; daca nu e json, eroare 400
    public static JsonObject readJsonObject(HttpServletRequest req) throws IOException, BadRequestException {
        try {
            return JsonParser.parseReader(req.getReader()).getAsJsonObject();
        } catch (JsonParseException | IllegalStateException e) {
            throw new BadRequestException("Request body must be a JSON object");
        }
    }

    // imparte calea de dupa servlet, ex. /DC-7K2QXF -> [DC-7K2QXF]
    public static String[] splitPath(HttpServletRequest req) {
        String path = req.getPathInfo();
        if (path == null || path.equals("/")) {
            return new String[0];
        }
        return path.substring(1).split("/");
    }
}
