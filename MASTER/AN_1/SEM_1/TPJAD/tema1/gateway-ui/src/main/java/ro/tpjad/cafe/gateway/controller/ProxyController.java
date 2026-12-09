package ro.tpjad.cafe.gateway.controller;

import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import ro.tpjad.cafe.gateway.config.GatewayContextListener;
import ro.tpjad.cafe.gateway.dto.ProxyResponse;
import ro.tpjad.cafe.gateway.exception.GatewayException;
import ro.tpjad.cafe.gateway.exception.UpstreamUnavailableException;
import ro.tpjad.cafe.gateway.util.JsonUtil;

import java.io.IOException;
import java.io.InputStream;

// servlet pe /api/* (vezi web.xml): prin el trec toate cererile din browser
public class ProxyController extends HttpServlet {
    // primeste orice request din browser, il trimite mai departe si scrie raspunsul primit
    // folosesc service() in loc de doGet/doPost ca GET, POST si DELETE sa treaca prin acelasi cod
    @Override
    protected void service(HttpServletRequest req, HttpServletResponse resp) throws IOException {
        byte[] body = new byte[0];
        if ("POST".equals(req.getMethod())) {
            try (InputStream in = req.getInputStream()) {
                body = in.readAllBytes();
            }
        }
        try {
            // cererea venita din browser o dau la ProxyService, care o trimite la jetty sau wildfly
            ProxyResponse answer = GatewayContextListener.getProxyService(getServletContext())
                    .forwardRequest(req.getMethod(), req.getPathInfo(), req.getQueryString(), req.getContentType(), body);
            log(req.getMethod() + " " + answer.url() + " -> " + answer.status() + " (" + answer.millis() + " ms)");
            resp.setStatus(answer.status());
            resp.setHeader("X-Upstream", answer.upstream().getService() + "@" + answer.upstream().getContainer());
            resp.setHeader("X-Upstream-Time", String.valueOf(answer.millis()));
            resp.setContentType(answer.contentType());
            resp.getOutputStream().write(answer.body());
        } catch (UpstreamUnavailableException e) {
            log("Upstream " + e.getUpstream().getService() + " unreachable: " + e.getCause());
            resp.setHeader("X-Upstream", e.getUpstream().getService() + "@" + e.getUpstream().getContainer());
            JsonUtil.writeError(resp, e.getStatus(), e.getMessage());
        } catch (GatewayException e) {
            JsonUtil.writeError(resp, e.getStatus(), e.getMessage());
        }
    }
}
