package ro.tpjad.cafe.gateway.controller;

import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import ro.tpjad.cafe.gateway.config.GatewayContextListener;
import ro.tpjad.cafe.gateway.util.JsonUtil;

import java.io.IOException;

// servlet pe /api/status: arata daca merg toate cele 3 servere
public class StatusController extends HttpServlet {
    // cer starea de la StatusService si o trimit ca json
    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws IOException {
        String selfUrl = req.getRequestURL().toString().replace("/api/status", "");
        JsonUtil.writeJson(resp, 200, GatewayContextListener.getStatusService(getServletContext())
                .checkAllServices(selfUrl, getServletContext().getServerInfo()));
    }
}
