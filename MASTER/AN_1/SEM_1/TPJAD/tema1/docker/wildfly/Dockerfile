# Reservation service on WildFly (Jakarta EE 10)
FROM quay.io/wildfly/wildfly:latest-jdk21

# Management user for the admin console (http://localhost:9990) - demo credentials only
RUN /opt/jboss/wildfly/bin/add-user.sh -u admin -p Admin#2026 --silent

# Deploying = copying the WAR into standalone/deployments ; reservations.war -> /reservations
COPY reservation-service/target/reservations.war /opt/jboss/wildfly/standalone/deployments/reservations.war

EXPOSE 8080 9990
CMD ["/opt/jboss/wildfly/bin/standalone.sh", "-b", "0.0.0.0", "-bmanagement", "0.0.0.0"]
