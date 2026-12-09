<#
.SYNOPSIS
    Builds the three WARs and deploys them on Tomcat, Jetty and WildFly at the same time.

.DESCRIPTION
    -Mode docker  (default) build WARs, build images, start PostgreSQL + the 3 servers with docker compose
    -Mode local   build WARs, start only the PostgreSQL container, copy the WARs into the locally
                  installed servers (see install-servers.ps1) and start every server not already running
    -Mode build   only build the WARs
    -Mode stop    stop the Docker containers and the local servers
    -Mode status  show the health of the three services

    If Maven is not installed, the WARs are built inside a maven:3.9 Docker container.

.EXAMPLE
    .\scripts\deploy.ps1
    .\scripts\deploy.ps1 -Mode local
    .\scripts\deploy.ps1 -Mode stop
#>
param(
    [ValidateSet('docker', 'local', 'build', 'stop', 'status')]
    [string]$Mode = 'docker',
    [switch]$NoBuild
)

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$Servers = Join-Path $Root 'servers'

$Wars = @{
    tomcat  = Join-Path $Root 'gateway-ui\target\cafe.war'
    jetty   = Join-Path $Root 'catalog-service\target\catalog.war'
    wildfly = Join-Path $Root 'reservation-service\target\reservations.war'
}
$Health = [ordered]@{
    'Tomcat  (gateway + UI)' = 'http://localhost:8081/cafe/api/status'
    'Jetty   (catalog)     ' = 'http://localhost:8082/catalog/api/health'
    'WildFly (reservations)' = 'http://localhost:8083/reservations/api/health'
}

function Step($text) { Write-Host "`n==> $text" -ForegroundColor Cyan }

# ------------------------------------------------------------------ build
function Build-Wars {
    # native tools write progress to stderr; PS 5.1 would treat that as a terminating error
    $ErrorActionPreference = 'Continue'
    Step 'Building the WARs'
    if (Get-Command mvn -ErrorAction SilentlyContinue) {
        & mvn -q -B -f "$Root\pom.xml" clean package
    } else {
        Write-Host 'Maven not found locally -> building inside the maven:3.9 Docker image'
        & docker run --rm -v "${Root}:/app" -v boardgame-cafe-m2:/root/.m2 -w /app `
            maven:3.9-eclipse-temurin-21 mvn -q -B clean package
    }
    if ($LASTEXITCODE -ne 0) { throw 'Maven build failed' }
    foreach ($w in $Wars.Values) {
        if (-not (Test-Path $w)) { throw "Missing $w" }
        Write-Host "   built $w"
    }
}

# ------------------------------------------------------------------ health
function Wait-Ready([int]$TimeoutSec = 180) {
    Step "Waiting for the three servers (max $TimeoutSec s)"
    $deadline = (Get-Date).AddSeconds($TimeoutSec)
    foreach ($name in $Health.Keys) {
        $ok = $false
        while (-not $ok -and (Get-Date) -lt $deadline) {
            try {
                $null = Invoke-WebRequest -UseBasicParsing -TimeoutSec 3 $Health[$name]
                $ok = $true
            } catch { Start-Sleep -Seconds 2 }
        }
        if ($ok) { Write-Host "   [UP]   $name" -ForegroundColor Green }
        else { Write-Host "   [DOWN] $name  ($($Health[$name]))" -ForegroundColor Red }
    }
}

function Show-Status {
    Step 'Service health'
    foreach ($name in $Health.Keys) {
        try {
            $r = Invoke-WebRequest -UseBasicParsing -TimeoutSec 3 $Health[$name]
            Write-Host "   [UP]   $name  $($r.Content.Substring(0, [Math]::Min(110, $r.Content.Length)))..." -ForegroundColor Green
        } catch {
            Write-Host "   [DOWN] $name" -ForegroundColor Red
        }
    }
}

function Show-Urls {
    Write-Host ''
    Write-Host 'Application:      http://localhost:8081/cafe/' -ForegroundColor Yellow
    Write-Host 'Catalog (Jetty):  http://localhost:8082/catalog/api/games'
    Write-Host 'Booking (WildFly) http://localhost:8083/reservations/api/tables'
}

# ------------------------------------------------------------------ docker
function Deploy-Docker {
    if (-not $NoBuild) { Build-Wars }
    $ErrorActionPreference = 'Continue'
    Step 'Building images and starting containers (docker compose)'
    & docker compose -f "$Root\docker-compose.yml" up -d --build
    if ($LASTEXITCODE -ne 0) { throw 'docker compose failed' }
    Wait-Ready
    Show-Urls
    Write-Host 'WildFly console:  http://localhost:9990  (admin / Admin#2026)'
    Write-Host "Logs:             docker compose -f `"$Root\docker-compose.yml`" logs -f"
}

# ------------------------------------------------------------------ local
function Get-JavaHome {
    if ($env:JAVA_HOME -and (Test-Path "$env:JAVA_HOME\bin\java.exe")) { return $env:JAVA_HOME }
    $line = (& java -XshowSettings:properties -version 2>&1 | Out-String) -split "`n" |
        Where-Object { $_ -match 'java\.home' } | Select-Object -First 1
    return ($line -split '=', 2)[1].Trim()
}

function Test-Port([int]$Port) {
    try {
        $c = New-Object Net.Sockets.TcpClient
        $c.Connect('127.0.0.1', $Port); $c.Close(); return $true
    } catch { return $false }
}

function Find-Server($envName, $pattern) {
    $fromEnv = [Environment]::GetEnvironmentVariable($envName)
    if ($fromEnv) { return $fromEnv }
    $dir = Get-ChildItem -Directory $Servers -Filter $pattern -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $dir) { throw "$envName not set and no $pattern folder in $Servers. Run scripts\install-servers.ps1 first." }
    return $dir.FullName
}

function Start-Database {
    Step 'PostgreSQL (container cafe-postgres, localhost:5433)'
    & docker compose -f "$Root\docker-compose.yml" up -d postgres
    if ($LASTEXITCODE -ne 0) { throw 'Could not start the PostgreSQL container' }
    for ($i = 0; $i -lt 30; $i++) {
        & docker exec cafe-postgres pg_isready -U rollplay -d rollplay *> $null
        if ($LASTEXITCODE -eq 0) { Write-Host '   database ready'; return }
        Start-Sleep -Seconds 2
    }
    throw 'PostgreSQL did not become ready'
}

function Deploy-Local {
    if (-not $NoBuild) { Build-Wars }
    $ErrorActionPreference = 'Continue'
    Start-Database
    $env:JAVA_HOME = Get-JavaHome
    Write-Host "JAVA_HOME = $env:JAVA_HOME"

    # ---- Jetty: catalog on 8082 (JETTY_HOME = distribution, JETTY_BASE = our instance)
    Step 'Jetty  -> catalog.war'
    $jettyHome = Find-Server 'JETTY_HOME' 'jetty-home-*'
    $jettyBase = if ($env:JETTY_BASE) { $env:JETTY_BASE } else { Join-Path $Servers 'jetty-base' }
    if (-not (Test-Path "$jettyBase\start.d")) {
        New-Item -ItemType Directory -Force $jettyBase | Out-Null
        Push-Location $jettyBase
        & "$env:JAVA_HOME\bin\java.exe" -jar "$jettyHome\start.jar" --add-modules=server,http,ee10-deploy
        Pop-Location
    }
    New-Item -ItemType Directory -Force "$jettyBase\webapps" | Out-Null
    Copy-Item $Wars.jetty "$jettyBase\webapps\catalog.war" -Force
    if (Test-Port 8082) { Write-Host '   already running - Jetty hot-redeploys the new WAR' }
    else {
        Start-Process -FilePath "$env:JAVA_HOME\bin\java.exe" -WorkingDirectory $jettyBase -ArgumentList @(
            '-jar', "`"$jettyHome\start.jar`"", 'jetty.http.port=8082', 'STOP.PORT=28282', 'STOP.KEY=cafe')
        Write-Host '   started on http://localhost:8082'
    }

    # ---- WildFly: reservations on 8083 (port offset 3 -> 8083 http, 9993 management)
    Step 'WildFly -> reservations.war'
    $wildfly = Find-Server 'WILDFLY_HOME' 'wildfly-*'
    Copy-Item $Wars.wildfly "$wildfly\standalone\deployments\reservations.war" -Force
    if (Test-Port 8083) { Write-Host '   already running - the deployment scanner picks up the new WAR' }
    else {
        Start-Process -FilePath "$wildfly\bin\standalone.bat" -ArgumentList '-Djboss.socket.binding.port-offset=3'
        Write-Host '   started on http://localhost:8083 (management 9993)'
    }

    # ---- Tomcat: gateway + UI on 8081
    Step 'Tomcat -> cafe.war'
    $tomcat = Find-Server 'CATALINA_HOME' 'apache-tomcat-*'
    $serverXml = "$tomcat\conf\server.xml"
    $xml = Get-Content $serverXml -Raw
    if ($xml -match 'port="8080"') {
        [IO.File]::WriteAllText($serverXml, ($xml -replace 'port="8080"', 'port="8081"'))
        Write-Host '   HTTP connector moved from 8080 to 8081 in conf/server.xml'
    }
    Copy-Item $Wars.tomcat "$tomcat\webapps\cafe.war" -Force
    if (Test-Port 8081) { Write-Host '   already running - Tomcat auto-deploys the new WAR' }
    else {
        $env:CATALINA_HOME = $tomcat
        Start-Process -FilePath "$tomcat\bin\startup.bat" -WorkingDirectory "$tomcat\bin"
        Write-Host '   started on http://localhost:8081'
    }

    Wait-Ready
    Show-Urls
}

function Stop-All {
    $ErrorActionPreference = 'Continue'
    Step 'Stopping Docker containers'
    if (Get-Command docker -ErrorAction SilentlyContinue) {
        & docker compose -f "$Root\docker-compose.yml" down 2>$null
    }
    Step 'Stopping local servers (if any)'
    $env:JAVA_HOME = Get-JavaHome
    try {
        $tomcat = Find-Server 'CATALINA_HOME' 'apache-tomcat-*'
        if (Test-Port 8081) { $env:CATALINA_HOME = $tomcat; & "$tomcat\bin\shutdown.bat" | Out-Null; Write-Host '   Tomcat stopped' }
    } catch { }
    try {
        $jettyHome = Find-Server 'JETTY_HOME' 'jetty-home-*'
        if (Test-Port 8082) { & "$env:JAVA_HOME\bin\java.exe" -jar "$jettyHome\start.jar" STOP.PORT=28282 STOP.KEY=cafe --stop; Write-Host '   Jetty stopped' }
    } catch { }
    try {
        $wildfly = Find-Server 'WILDFLY_HOME' 'wildfly-*'
        if (Test-Port 9993) { & "$wildfly\bin\jboss-cli.bat" --connect --controller=localhost:9993 --command=:shutdown | Out-Null; Write-Host '   WildFly stopped' }
    } catch { }
}

switch ($Mode) {
    'docker' { Deploy-Docker }
    'local'  { Deploy-Local }
    'build'  { Build-Wars }
    'stop'   { Stop-All }
    'status' { Show-Status }
}
