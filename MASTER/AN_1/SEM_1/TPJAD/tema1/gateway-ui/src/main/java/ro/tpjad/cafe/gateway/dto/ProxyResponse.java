package ro.tpjad.cafe.gateway.dto;

import ro.tpjad.cafe.gateway.model.Upstream;

// raspunsul primit de la jetty sau wildfly; ProxyController il trimite inapoi la browser
public record ProxyResponse(Upstream upstream, String url, int status, String contentType, byte[] body,
                            long millis) {
}
