# Catalog service on Eclipse Jetty 12 (EE10 environment = Jakarta Servlet 6.0)
FROM jetty:12.0-jdk21

# Make sure the EE10 deployer is enabled in JETTY_BASE (/var/lib/jetty)
RUN java -jar "$JETTY_HOME/start.jar" --add-modules=ee10-deploy

# Deploying = copying the WAR into $JETTY_BASE/webapps ; catalog.war -> /catalog
COPY catalog-service/target/catalog.war /var/lib/jetty/webapps/catalog.war

EXPOSE 8080
