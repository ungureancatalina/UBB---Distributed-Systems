#!/usr/bin/env bash
# Builds the three WARs and deploys them on Tomcat, Jetty and WildFly at the same time.
#
#   ./scripts/deploy.sh [docker|local|build|stop|status]     (default: docker)
#
# local mode expects the servers in ./servers (or TOMCAT_HOME / JETTY_HOME / WILDFLY_HOME set).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SERVERS="$ROOT/servers"
MODE="${1:-docker}"

TOMCAT_WAR="$ROOT/gateway-ui/target/cafe.war"
JETTY_WAR="$ROOT/catalog-service/target/catalog.war"
WILDFLY_WAR="$ROOT/reservation-service/target/reservations.war"

HEALTH=(
  "Tomcat  (gateway + UI)|http://localhost:8081/cafe/api/status"
  "Jetty   (catalog)     |http://localhost:8082/catalog/api/health"
  "WildFly (reservations)|http://localhost:8083/reservations/api/health"
)

step() { printf '\n\033[36m==> %s\033[0m\n' "$1"; }

build_wars() {
  step "Building the WARs"
  if command -v mvn >/dev/null 2>&1; then
    mvn -q -B -f "$ROOT/pom.xml" clean package
  else
    echo "Maven not found locally -> building inside the maven:3.9 Docker image"
    MSYS_NO_PATHCONV=1 docker run --rm -v "$ROOT:/app" -v boardgame-cafe-m2:/root/.m2 -w /app \
      maven:3.9-eclipse-temurin-21 mvn -q -B clean package
  fi
  for w in "$TOMCAT_WAR" "$JETTY_WAR" "$WILDFLY_WAR"; do
    [ -f "$w" ] || { echo "Missing $w"; exit 1; }
    echo "   built $w"
  done
}

wait_ready() {
  step "Waiting for the three servers (max 180 s)"
  local deadline=$((SECONDS + 180))
  for entry in "${HEALTH[@]}"; do
    local name="${entry%%|*}" url="${entry##*|}" ok=0
    while [ $SECONDS -lt $deadline ]; do
      if curl -fs -m 3 "$url" >/dev/null; then ok=1; break; fi
      sleep 2
    done
    if [ $ok = 1 ]; then printf '   \033[32m[UP]\033[0m   %s\n' "$name"
    else printf '   \033[31m[DOWN]\033[0m %s (%s)\n' "$name" "$url"; fi
  done
}

show_status() {
  step "Service health"
  for entry in "${HEALTH[@]}"; do
    local name="${entry%%|*}" url="${entry##*|}"
    if body=$(curl -fs -m 3 "$url"); then printf '   [UP]   %s  %.110s...\n' "$name" "$body"
    else printf '   [DOWN] %s\n' "$name"; fi
  done
}

show_urls() {
  echo
  echo "Application:       http://localhost:8081/cafe/"
  echo "Catalog (Jetty):   http://localhost:8082/catalog/api/games"
  echo "Booking (WildFly): http://localhost:8083/reservations/api/tables"
}

port_open() { (exec 3<>"/dev/tcp/127.0.0.1/$1") 2>/dev/null; }

find_server() { # $1 = env var value, $2 = glob in ./servers
  if [ -n "$1" ]; then echo "$1"; return; fi
  local d; d=$(ls -d "$SERVERS"/$2 2>/dev/null | head -1 || true)
  [ -n "$d" ] || { echo "No $2 in $SERVERS - install the servers first" >&2; exit 1; }
  echo "$d"
}

deploy_docker() {
  build_wars
  step "Building images and starting containers (docker compose)"
  docker compose -f "$ROOT/docker-compose.yml" up -d --build
  wait_ready
  show_urls
  echo "WildFly console:   http://localhost:9990  (admin / Admin#2026)"
}

start_database() {
  step "PostgreSQL (container cafe-postgres, localhost:5433)"
  docker compose -f "$ROOT/docker-compose.yml" up -d postgres
  for _ in $(seq 1 30); do
    if docker exec cafe-postgres pg_isready -U rollplay -d rollplay >/dev/null 2>&1; then echo "   database ready"; return; fi
    sleep 2
  done
  echo "PostgreSQL did not become ready"; exit 1
}

deploy_local() {
  build_wars
  start_database

  step "Jetty  -> catalog.war"
  local jetty_home jetty_base
  jetty_home=$(find_server "${JETTY_HOME:-}" 'jetty-home-*')
  jetty_base="${JETTY_BASE:-$SERVERS/jetty-base}"
  if [ ! -d "$jetty_base/start.d" ]; then
    mkdir -p "$jetty_base"
    (cd "$jetty_base" && java -jar "$jetty_home/start.jar" --add-modules=server,http,ee10-deploy)
  fi
  mkdir -p "$jetty_base/webapps"
  cp "$JETTY_WAR" "$jetty_base/webapps/catalog.war"
  if port_open 8082; then echo "   already running - hot redeploy"
  else
    (cd "$jetty_base" && nohup java -jar "$jetty_home/start.jar" jetty.http.port=8082 \
      STOP.PORT=28282 STOP.KEY=cafe > "$jetty_base/jetty.log" 2>&1 &)
    echo "   started on http://localhost:8082 (log: $jetty_base/jetty.log)"
  fi

  step "WildFly -> reservations.war"
  local wildfly
  wildfly=$(find_server "${WILDFLY_HOME:-}" 'wildfly-*')
  cp "$WILDFLY_WAR" "$wildfly/standalone/deployments/reservations.war"
  if port_open 8083; then echo "   already running - deployment scanner picks it up"
  else
    nohup "$wildfly/bin/standalone.sh" -Djboss.socket.binding.port-offset=3 > "$wildfly/wildfly.log" 2>&1 &
    echo "   started on http://localhost:8083 (management 9993)"
  fi

  step "Tomcat -> cafe.war"
  local tomcat
  tomcat=$(find_server "${CATALINA_HOME:-${TOMCAT_HOME:-}}" 'apache-tomcat-*')
  sed -i.bak 's/port="8080"/port="8081"/' "$tomcat/conf/server.xml"
  cp "$TOMCAT_WAR" "$tomcat/webapps/cafe.war"
  if port_open 8081; then echo "   already running - auto deploy"
  else
    chmod +x "$tomcat"/bin/*.sh
    CATALINA_HOME="$tomcat" "$tomcat/bin/startup.sh"
  fi

  wait_ready
  show_urls
}

stop_all() {
  step "Stopping Docker containers"
  command -v docker >/dev/null && docker compose -f "$ROOT/docker-compose.yml" down || true
  step "Stopping local servers (if any)"
  if port_open 8081; then CATALINA_HOME=$(find_server "${CATALINA_HOME:-}" 'apache-tomcat-*') && "$CATALINA_HOME/bin/shutdown.sh" || true; fi
  if port_open 8082; then java -jar "$(find_server "${JETTY_HOME:-}" 'jetty-home-*')/start.jar" STOP.PORT=28282 STOP.KEY=cafe --stop || true; fi
  if port_open 9993; then "$(find_server "${WILDFLY_HOME:-}" 'wildfly-*')/bin/jboss-cli.sh" --connect --controller=localhost:9993 --command=:shutdown || true; fi
}

case "$MODE" in
  docker) deploy_docker ;;
  local)  deploy_local ;;
  build)  build_wars ;;
  stop)   stop_all ;;
  status) show_status ;;
  *) echo "usage: $0 [docker|local|build|stop|status]"; exit 1 ;;
esac
