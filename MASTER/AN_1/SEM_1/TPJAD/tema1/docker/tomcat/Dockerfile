# Gateway + UI on Apache Tomcat 10.1 (Jakarta Servlet 6.0)
FROM tomcat:10.1-jdk21-temurin

# Deploying = copying the WAR into webapps/ ; cafe.war -> http://host:8080/cafe/
COPY gateway-ui/target/cafe.war /usr/local/tomcat/webapps/cafe.war

EXPOSE 8080
CMD ["catalina.sh", "run"]
