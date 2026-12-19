$ErrorActionPreference = "Stop"

$ProjectId = "sanju-projects-hub"
$SiteId = "mars-astrobiology-360"
$HostingTarget = "mars-360"

function Invoke-FirebaseCli {
    param(
        [Parameter(Mandatory = $true)]
        [string[]]$Arguments
    )
    & firebase @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Firebase CLI failed (exit code $LASTEXITCODE): firebase $($Arguments -join ' ')"
    }
}

if (-not (Get-Command firebase -ErrorAction SilentlyContinue)) {
    throw "Firebase CLI is not installed. Install it with: npm install -g firebase-tools"
}

Push-Location $PSScriptRoot
try {
    if (-not (Test-Path ".\index.html")) {
        throw "index.html was not found. Run this script from the extracted Mars Astrobiology 360 project folder."
    }

    Write-Host "Checking Firebase Hosting site '$SiteId' in project '$ProjectId'..."
    $null = & firebase hosting:sites:get $SiteId --project $ProjectId 2>$null
    $siteCheckExitCode = $LASTEXITCODE

    if ($siteCheckExitCode -ne 0) {
        Write-Host "Creating a separate Hosting site: $SiteId"
        Invoke-FirebaseCli -Arguments @("hosting:sites:create", $SiteId, "--project", $ProjectId)
    } else {
        Write-Host "The separate Hosting site already exists."
    }

    Write-Host "Applying the isolated Hosting target '$HostingTarget'..."
    Invoke-FirebaseCli -Arguments @("target:apply", "hosting", $HostingTarget, $SiteId, "--project", $ProjectId)

    Write-Host "Deploying only Hosting target '$HostingTarget'. The existing default site is not selected."
    Invoke-FirebaseCli -Arguments @("deploy", "--only", "hosting:$HostingTarget", "--project", $ProjectId)

    Write-Host ""
    Write-Host "Deployment command completed. Expected site: https://$SiteId.web.app" -ForegroundColor Green
}
finally {
    Pop-Location
}
