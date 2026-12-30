# LeadFlow CRM local Windows setup. Development only; never deploy these secrets.
$ErrorActionPreference = "Stop"

function New-CryptoHex([int]$ByteCount) {
    $bytes = New-Object byte[] $ByteCount
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try {
        $rng.GetBytes($bytes)
    }
    finally {
        $rng.Dispose()
    }
    return ([BitConverter]::ToString($bytes)).Replace("-", "").ToLowerInvariant()
}

Write-Host "== LeadFlow CRM local setup ==" -ForegroundColor Cyan
Write-Host "This updates the merged CRM on main in Documents\GitHub."

$repoUrl = "https://github.com/sanjayselvam-alt/sanju-mini-project-lab.git"
$branch = "main"
$parent = Join-Path $env:USERPROFILE "Documents\GitHub"
$repoPath = Join-Path $parent "sanju-mini-project-lab"
$backendPath = Join-Path $repoPath "leadflow-automator\crm_backend"

New-Item -ItemType Directory -Force -Path $parent | Out-Null

if (Test-Path (Join-Path $repoPath ".git")) {
    Write-Host "Existing repository found. Updating the merged main branch..."
    Set-Location $repoPath
    # A single-branch clone may not create refs/remotes/origin/main even
    # when main is fetched explicitly. Use FETCH_HEAD, which git fetch sets
    # reliably, rather than assuming the remote-tracking ref exists.
    git fetch --no-tags origin main
    if ($LASTEXITCODE -ne 0) { throw "Git fetch failed. Check your internet and GitHub access." }

    $fetchedMain = git rev-parse --verify "FETCH_HEAD^{commit}"
    if ($LASTEXITCODE -ne 0 -or -not $fetchedMain) {
        throw "Could not resolve the fetched main commit."
    }

    git show-ref --verify --quiet refs/heads/main
    $hasLocalMain = ($LASTEXITCODE -eq 0)

    if ($hasLocalMain) {
        git switch main
        if ($LASTEXITCODE -ne 0) { throw "Could not switch to main. Commit or stash local changes, then retry." }
        git merge --ff-only $fetchedMain
        if ($LASTEXITCODE -ne 0) { throw "Fast-forward update failed. Local changes were not overwritten." }
    }
    else {
        git switch -c main $fetchedMain
        if ($LASTEXITCODE -ne 0) { throw "Could not create the local main branch from the fetched commit." }
    }
}
elseif (Test-Path $repoPath) {
    throw "The destination exists but is not a Git repository: $repoPath. Rename that folder or choose another destination."
}
else {
    Write-Host "Cloning the merged main branch..."
    git clone --branch $branch --single-branch $repoUrl $repoPath
    if ($LASTEXITCODE -ne 0) { throw "Git clone failed. Install Git and verify GitHub access." }
}

if (-not (Test-Path $backendPath)) {
    throw "CRM backend folder is missing from the checked-out branch: $backendPath"
}
Set-Location $backendPath

Write-Host "Checking Docker Desktop engine..."
# Run the native command through cmd.exe so Windows PowerShell does not turn
# Docker's expected stderr on an unavailable daemon into a terminating error.
& $env:ComSpec /d /s /c 'docker info >NUL 2>&1'
$dockerInfoExitCode = $LASTEXITCODE
if ($dockerInfoExitCode -ne 0) {
    $dockerContext = (& $env:ComSpec /d /s /c 'docker context show 2>NUL').Trim()
    throw "Docker Desktop engine is unavailable (context: $dockerContext). Open Docker Desktop, wait for the engine to show Running, then run this script again. If it remains unavailable, check Docker Desktop > Troubleshoot and WSL 2 status."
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
