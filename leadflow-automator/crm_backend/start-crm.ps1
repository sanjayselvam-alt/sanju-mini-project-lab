# LeadFlow CRM local Windows setup. Development only; never deploy these secrets.
$ErrorActionPreference = "Stop"

function New-CryptoHex([int]$ByteCount) {
    $bytes = New-Object byte[] $ByteCount
    [System.Security.Cryptography.RandomNumberGenerator]::Fill($bytes)
    return [Convert]::ToHexString($bytes).ToLowerInvariant()
}

Write-Host "== LeadFlow CRM local setup ==" -ForegroundColor Cyan
Write-Host "This sets up the feature branch in Documents\GitHub and does not change main."

$repoUrl = "https://github.com/sanjayselvam-alt/sanju-mini-project-lab.git"
$branch = "feat/hubspot-inspired-crm"
$parent = Join-Path $env:USERPROFILE "Documents\GitHub"
$repoPath = Join-Path $parent "sanju-mini-project-lab"
$backendPath = Join-Path $repoPath "leadflow-automator\crm_backend"

New-Item -ItemType Directory -Force -Path $parent | Out-Null

if (Test-Path (Join-Path $repoPath ".git")) {
    Write-Host "Existing repository found. Updating only the CRM feature branch..."
    Set-Location $repoPath
    git fetch origin $branch
    if ($LASTEXITCODE -ne 0) { throw "Git fetch failed. Check your internet and GitHub access." }
    git switch $branch
    if ($LASTEXITCODE -ne 0) { throw "Could not switch to $branch. Check for local changes." }
    git pull --ff-only origin $branch
    if ($LASTEXITCODE -ne 0) { throw "Fast-forward update failed. Local changes were not overwritten." }
}
elseif (Test-Path $repoPath) {
    throw "The destination exists but is not a Git repository: $repoPath. Rename that folder or choose another destination."
}
else {
    Write-Host "Cloning the CRM feature branch..."
    git clone --branch $branch --single-branch $repoUrl $repoPath
    if ($LASTEXITCODE -ne 0) { throw "Git clone failed. Install Git and verify GitHub access." }
}

if (-not (Test-Path $backendPath)) {
    throw "CRM backend folder is missing from the checked-out branch: $backendPath"
}
Set-Location $backendPath

Write-Host "Checking Docker Desktop engine..."
docker info *> $null
if ($LASTEXITCODE -ne 0) {
    throw "Docker engine is not running. Start Docker Desktop, wait until its engine is ready, then run this script again."
}

if (-not (Test-Path ".env")) {
    $postgresPassword = New-CryptoHex 32
    $jwtSecret = New-CryptoHex 64
    $envContent = @"
APP_ENV=development
POSTGRES_PASSWORD=$postgresPassword
DATABASE_URL=postgresql+psycopg://leadflow:$postgresPassword@localhost:5433/leadflow_crm
JWT_SECRET=$jwtSecret
JWT_ISSUER=leadflow-crm
ACCESS_TOKEN_MINUTES=30
CORS_ORIGINS=http://localhost:8000,http://127.0.0.1:8000
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
GOOGLE_REDIRECT_URI=http://localhost:8000/api/v1/integrations/gmail/callback
GMAIL_TOKEN_ENCRYPTION_KEY=
"@
    Set-Content -Path ".env" -Value $envContent -Encoding ascii
    Write-Host "Created .env with cryptographically random local secrets."
}
else {
    Write-Host "Keeping your existing .env file unchanged."
}

Write-Host "Validating Docker Compose configuration..."
docker compose config --quiet
if ($LASTEXITCODE -ne 0) { throw "Docker Compose configuration validation failed." }

Write-Host "Building and starting PostgreSQL + FastAPI CRM..."
docker compose up --build -d
if ($LASTEXITCODE -ne 0) {
    Write-Warning "Startup failed. Showing recent API logs:"
    docker compose logs --tail 100 api
    throw "CRM startup failed. Review the API log output above."
}

Write-Host "Checking API health..."
$ready = $false
for ($attempt = 1; $attempt -le 30; $attempt++) {
    try {
        $health = Invoke-RestMethod -Uri "http://localhost:8000/health/ready" -TimeoutSec 4
        if ($health.status -eq "ready") { $ready = $true; break }
    }
    catch {
        Start-Sleep -Seconds 2
    }
}
docker compose ps
if (-not $ready) {
    Write-Warning "The CRM did not become ready. Recent API logs:"
    docker compose logs --tail 100 api
    throw "Health check failed. Review the logs above before retrying."
}

Write-Host ""
Write-Host "LeadFlow CRM is ready." -ForegroundColor Green
Write-Host "App:    http://localhost:8000"
Write-Host "API:    http://localhost:8000/docs"
Write-Host "Health: http://localhost:8000/health/ready"
Write-Host "Folder: $backendPath"
Start-Process "http://localhost:8000"
