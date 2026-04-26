param(
  [int]$Port = 3001,
  [switch]$Production
)

$ErrorActionPreference = "Stop"
$webRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $webRoot

$portPattern = ":$Port\s"
$processIds = netstat -ano |
  Select-String $portPattern |
  ForEach-Object {
    $parts = ($_ -replace "^\s+", "") -split "\s+"
    if ($parts.Length -ge 5 -and $parts[3] -eq "LISTENING") {
      [int]$parts[4]
    }
  } |
  Sort-Object -Unique

foreach ($processId in $processIds) {
  Stop-Process -Id $processId -Force -ErrorAction SilentlyContinue
}

if ($Production) {
  npm run build
  npm run start -- --port $Port
} else {
  npm run dev -- --port $Port
}
