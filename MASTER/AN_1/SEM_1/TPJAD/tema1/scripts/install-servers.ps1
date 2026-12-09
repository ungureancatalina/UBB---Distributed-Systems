<#
.SYNOPSIS
    Downloads and unpacks Tomcat, Jetty and WildFly into <project>\servers (for -Mode local).

.DESCRIPTION
    Official sources only: archive.apache.org (Tomcat), Maven Central (Jetty), GitHub releases (WildFly).
    Already-unpacked servers are skipped.
#>
param(
    [string]$TomcatVersion = '10.1.34',
    [string]$JettyVersion = '12.0.16',
    [string]$WildFlyVersion = '35.0.0.Final'
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'   # makes Invoke-WebRequest much faster on PS 5.1
$Servers = Join-Path (Split-Path -Parent $PSScriptRoot) 'servers'
New-Item -ItemType Directory -Force $Servers | Out-Null

$downloads = @(
    @{ Name = "apache-tomcat-$TomcatVersion"
       Url  = "https://archive.apache.org/dist/tomcat/tomcat-10/v$TomcatVersion/bin/apache-tomcat-$TomcatVersion.zip" },
    @{ Name = "jetty-home-$JettyVersion"
       Url  = "https://repo1.maven.org/maven2/org/eclipse/jetty/jetty-home/$JettyVersion/jetty-home-$JettyVersion.zip" },
    @{ Name = "wildfly-$WildFlyVersion"
       Url  = "https://github.com/wildfly/wildfly/releases/download/$WildFlyVersion/wildfly-$WildFlyVersion.zip" }
)

foreach ($d in $downloads) {
    $target = Join-Path $Servers $d.Name
    if (Test-Path $target) {
        Write-Host "[skip] $($d.Name) already present"
        continue
    }
    $zip = Join-Path $Servers "$($d.Name).zip"
    Write-Host "[download] $($d.Url)"
    Invoke-WebRequest -UseBasicParsing -Uri $d.Url -OutFile $zip
    Write-Host "[unzip] $zip"
    Expand-Archive -Path $zip -DestinationPath $Servers -Force
    Remove-Item $zip
}

Write-Host "`nServers installed in $Servers"
Get-ChildItem -Directory $Servers | ForEach-Object { Write-Host "   $($_.Name)" }
Write-Host "`nNext: .\scripts\deploy.ps1 -Mode local"
