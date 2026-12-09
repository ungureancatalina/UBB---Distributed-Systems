# Tema 2 application server: WildFly (full Jakarta EE: EJB, JPA/Hibernate, JTA, Servlets, JSP)
FROM quay.io/wildfly/wildfly:latest-jdk21

# Management user for the admin console (http://localhost:9991) - demo credentials only
RUN /opt/jboss/wildfly/bin/add-user.sh -u admin -p Admin#2026 --silent

# Deploying = copying the WAR into standalone/deployments ; dicecoffee.war -> /dicecoffee
# The WAR contains the JDBC drivers and the datasources (config/DatabaseConfig.java), so nothing else is configured.
COPY target/dicecoffee.war /opt/jboss/wildfly/standalone/deployments/dicecoffee.war

EXPOSE 8080 9990
CMD ["/opt/jboss/wildfly/bin/standalone.sh", "-b", "0.0.0.0", "-bmanagement", "0.0.0.0"]
