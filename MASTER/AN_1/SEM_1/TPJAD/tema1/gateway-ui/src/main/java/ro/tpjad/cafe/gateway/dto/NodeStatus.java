package ro.tpjad.cafe.gateway.dto;

import com.google.gson.JsonElement;

// starea unui server, pt /api/status
public record NodeStatus(String service, String container, String status, String server, String url,
                         Long latencyMs, JsonElement details, String error) {
}
