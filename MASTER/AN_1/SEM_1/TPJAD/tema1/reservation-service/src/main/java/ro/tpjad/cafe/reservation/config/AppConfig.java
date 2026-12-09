package ro.tpjad.cafe.reservation.config;

import jakarta.servlet.ServletContext;

// citeste setarile aplicatiei (adresa bazei de date, adresele celorlalte servere)
public final class AppConfig {
    private AppConfig() {
    }

    // intoarce valoarea unei setari, ex. db.url; o cheama ContextListener-ul la pornire
    public static String readSetting(ServletContext ctx, String key, String envName) {
        // prima valoare gasita castiga: -Dkey=..., apoi variabila de mediu, apoi web.xml
        String[] candidates = {System.getProperty(key), System.getenv(envName), ctx.getInitParameter(key)};
        for (String v : candidates) {
            if (v != null && !v.isBlank()) {
                return v.trim();
            }
        }
        throw new IllegalStateException("No value configured for " + key);
    }
}
