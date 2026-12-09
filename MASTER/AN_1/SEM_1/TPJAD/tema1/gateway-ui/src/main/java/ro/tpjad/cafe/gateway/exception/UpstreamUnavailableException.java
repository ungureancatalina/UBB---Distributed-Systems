package ro.tpjad.cafe.gateway.exception;

import ro.tpjad.cafe.gateway.model.Upstream;

// eroare 503: jetty sau wildfly nu raspunde
public class UpstreamUnavailableException extends GatewayException {
    private final Upstream upstream;

    // tin minte care server n-a raspuns
    public UpstreamUnavailableException(Upstream upstream, Throwable cause) {
        super(503, upstream.getContainer() + " (" + upstream.getService() + ") is not reachable", cause);
        this.upstream = upstream;
    }

    // serverul care n-a raspuns
    public Upstream getUpstream() {
        return upstream;
    }
}
