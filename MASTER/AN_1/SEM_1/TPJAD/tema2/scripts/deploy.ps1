<#
.SYNOPSIS
    Tema 2: builds dicecoffee.war and runs it on WildFly together with PostgreSQL, SQL Server and Oracle.

.DESCRIPTION
    -Mode docker  (default) build the WAR, build the WildFly image, start the 3 databases + WildFly
    -Mode build   only build the WAR (and run the unit tests)
    -Mode stop    stop the containers (data is kept in Docker volumes)
    -Mode reset   stop the containers AND delete the data (the tables start empty again)
    -Mode status  show the containers and check the application

    Completely separate from Tema 1: other containers (tema2-*), ports and volumes.
    If Maven is not installed, the WAR is built inside a maven:3.9 Docker container.

.EXAMPLE
    .\scripts\deploy.ps1
    .\scripts\deploy.ps1 -Mode stop
#>
param(
    [ValidateSet('docker', 'build', 'stop', 'reset', 'status')]
    [string]$Mode = 'docker',
    [switch]$NoBuild
)

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$Compose = Join-Path $Root 'docker-compose.yml'
$AppUrl = 'http://localhost:8090/dicecoffee/'
$CheckUrl = 'http://localhost:8090/dicecoffee/reservations'   # page with data from all 3 databases

function Step($text) { Write-Host "`n==> $text" -ForegroundColor Cyan }

function Build-War {
    $ErrorActionPreference = 'Continue'      # native tools write progress to stderr
    Step 'Building dicecoffee.war (+ unit tests)'
    if (Get-Command mvn -ErrorAction SilentlyContinue) {
        & mvn -q -B -f "$Root\pom.xml" clean package
    } else {
        Write-Host 'Maven not found locally -> building inside the maven:3.9 Docker image'
        & docker run --rm -v "${Root}:/app" -v dicecoffee-tema2-m2:/root/.m2 -w /app `
            maven:3.9-eclipse-temurin-21 mvn -q -B clean package
    }
    if ($LASTEXITCODE -ne 0) { throw 'Maven build failed' }
    Write-Host "   built $Root\target\dicecoffee.war"
}

function Wait-App([int]$TimeoutSec = 300) {
    Step "Waiting for the application (first start of Oracle can take 1-2 minutes, max $TimeoutSec s)"
    $deadline = (Get-Date).AddSeconds($TimeoutSec)
    while ((Get-Date) -lt $deadline) {
        try {
            $r = Invoke-WebRequest -UseBasicParsing -TimeoutSec 5 $CheckUrl
            if ($r.StatusCode -eq 200) {
                Write-Host "   [UP] $AppUrl  (reservations page reads all 3 databases)" -ForegroundColor Green
                return
            }
        } catch { Start-Sleep -Seconds 3 }
    }
    Write-Host "   [DOWN] $AppUrl - see: docker logs tema2-wildfly" -ForegroundColor Red
}

switch ($Mode) {
    'build' { Build-War }
    'docker' {
        if (-not $NoBuild) { Build-War }
        $ErrorActionPreference = 'Continue'
        Step 'Starting PostgreSQL, SQL Server, Oracle and WildFly (docker compose)'
        & docker compose -f $Compose up -d --build
        if ($LASTEXITCODE -ne 0) { throw 'docker compose failed' }
        Wait-App
        Write-Host ''
        Write-Host "Application:      $AppUrl" -ForegroundColor Yellow
        Write-Host 'WildFly console:  http://localhost:9991  (admin / Admin#2026)'
        Write-Host 'PostgreSQL:       localhost:5434  dicecoffee / dicecoffee'
        Write-Host 'SQL Server:       localhost:1435  sa / DiceCoffee#2026'
        Write-Host 'Oracle:           localhost:1522/FREEPDB1  dicecoffee / dicecoffee'
    }
    'stop' {
        Step 'Stopping the Tema 2 containers'
        & docker compose -f $Compose down
    }
    'reset' {
        Step 'Stopping the Tema 2 containers and deleting their data'
        & docker compose -f $Compose down -v
    }
    'status' {
        & docker compose -f $Compose ps
        Wait-App -TimeoutSec 5
    }
}
