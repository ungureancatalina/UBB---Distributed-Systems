package ro.tpjad.cafe.reservation.config;

import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;

// conexiunea la postgresql prin JDBC, folosita de servicii si de DatabaseInitializer
public class DatabaseConnection {
    private final String url;
    private final String user;
    private final String password;

    // pastreaza datele de conectare si incarca driverul postgres (e in WEB-INF/lib)
    public DatabaseConnection(String url, String user, String password) {
        this.url = url;
        this.user = user;
        this.password = password;
        try {
            Class.forName("org.postgresql.Driver");
        } catch (ClassNotFoundException e) {
            throw new IllegalStateException("PostgreSQL JDBC driver missing from the WAR", e);
        }
    }

    // deschide o conexiune noua la baza de date (serviciile o inchid dupa ce termina)
    public Connection openConnection() throws SQLException {
        return DriverManager.getConnection(url, user, password);
    }

    // la pornire astept baza de date: incerc de mai multe ori pana raspunde
    public void waitUntilReady(int attempts, long delayMillis) throws SQLException {
        for (int i = 1; ; i++) {
            try (Connection ignored = openConnection()) {
                return;
            } catch (SQLException e) {
                if (i >= attempts) throw e;
                try {
                    Thread.sleep(delayMillis);
                } catch (InterruptedException ie) {
                    Thread.currentThread().interrupt();
                    throw e;
                }
            }
        }
    }

    // adresa bazei de date, o scriu in log
    public String getUrl() {
        return url;
    }
}
