# Starts the VietBrief server (with CORS for GitHub Pages and the Hugging Face Space) and a
# Cloudflare quick tunnel, then prints / copies / opens the links that use this machine's mT5/ViT5.
# -Test: exit right after the links are ready and stop what this script started (no publishing).
# -Port: local port for the server (default 8765).
# -NoPublish: do not update the plain links. By default the tunnel URL is saved as the GitHub
#   variable VIETBRIEF_API_BASE and GitHub Pages + the static Space are redeployed (needs gh
#   logged in), so the links without ?api= also use mT5/ViT5; pressing Enter clears it again.
param([switch]$Test, [int]$Port = 8765, [switch]$NoPublish)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$port = $Port
$pagesUrl = 'https://tangngocphung.github.io/vietbrief-demo/'
$spaceUrl = 'https://ngocphung-nlp.static.hf.space/'
$origins = @('https://tangngocphung.github.io', 'https://ngocphung-nlp.static.hf.space')
$env:CORS_ALLOW_ORIGINS = $origins -join ','

$py = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path $py)) {
    Write-Host 'Khong tim thay .venv\Scripts\python.exe. Cai thu vien theo muc "Noi mo hinh that" trong README.' -ForegroundColor Red
    exit 1
}

$cf = 'C:\Program Files (x86)\cloudflared\cloudflared.exe'
if (-not (Test-Path $cf)) {
    $cmd = Get-Command cloudflared -ErrorAction SilentlyContinue
    if (-not $cmd) {
        Write-Host 'Khong tim thay cloudflared. Cai bang: winget install Cloudflare.cloudflared' -ForegroundColor Red
        exit 1
    }
    $cf = $cmd.Source
}

function Test-Cors {
    # Origins the already-running server does not accept (it was started without this script's CORS).
    $origins | Where-Object {
        try {
            $r = Invoke-WebRequest "http://127.0.0.1:$port/api/status" -UseBasicParsing -TimeoutSec 2 -Headers @{ Origin = $_ }
            $r.Headers['Access-Control-Allow-Origin'] -ne $_
        } catch { $true }
    }
}

$repo = 'TangNgocPhung/vietbrief-demo'
$deployWorkflows = @('pages.yml', 'hf-static-space.yml')

# Runs gh quietly and returns its exit code. Stderr redirection of a native command under
# ErrorActionPreference=Stop throws in Windows PowerShell 5.1, so relax it locally.
function Invoke-Gh {
    $ErrorActionPreference = 'Continue'
    & gh @args *> $null
    return $LASTEXITCODE
}

function Test-Gh {
    if (-not (Get-Command gh -ErrorAction SilentlyContinue)) {
        Write-Host 'Khong tim thay GitHub CLI (gh): bo qua cap nhat link thuong. Van dung duoc link co ?api=.' -ForegroundColor Yellow
        return $false
    }
    if ((Invoke-Gh auth status) -ne 0) {
        Write-Host 'gh chua dang nhap (gh auth login): bo qua cap nhat link thuong. Van dung duoc link co ?api=.' -ForegroundColor Yellow
        return $false
    }
    return $true
}

# Saves (or clears, with an empty value) VIETBRIEF_API_BASE and redeploys the sites.
function Publish-ApiBase([string]$value) {
    if ($value) {
        $code = Invoke-Gh variable set VIETBRIEF_API_BASE --repo $repo --body $value
    } else {
        $code = Invoke-Gh variable delete VIETBRIEF_API_BASE --repo $repo
    }
    if ($value -and $code -ne 0) {
        Write-Host 'Khong cap nhat duoc bien VIETBRIEF_API_BASE tren GitHub.' -ForegroundColor Yellow
        return $false
    }
    foreach ($wf in $deployWorkflows) {
        if ((Invoke-Gh workflow run $wf --repo $repo --ref main) -ne 0) { Write-Host "Khong chay duoc workflow $wf." -ForegroundColor Yellow }
    }
    return $true
}

# Waits until the deployed config.js carries the expected API base.
function Wait-Deployed([string]$siteUrl, [string]$value, [int]$timeoutSec = 420) {
    $deadline = (Get-Date).AddSeconds($timeoutSec)
    while ((Get-Date) -lt $deadline) {
        try {
            $js = (Invoke-WebRequest "$($siteUrl)config.js?t=$([DateTime]::UtcNow.Ticks)" -UseBasicParsing -TimeoutSec 10).Content
            if ($js -match [regex]::Escape("API_BASE_URL = `"$value`"")) { return $true }
        } catch { }
        Start-Sleep -Seconds 10
    }
    return $false
}

function Test-Server {
    try {
        Invoke-WebRequest "http://127.0.0.1:$port/api/status" -UseBasicParsing -TimeoutSec 2 | Out-Null
        return $true
    } catch { return $false }
}

$server = $null
$tunnel = $null
$published = $false
try {
    if (Test-Server) {
        Write-Host "May chu da chay san o cong $port, dung lai may chu do." -ForegroundColor Yellow
        $missing = @(Test-Cors)
        if ($missing.Count) {
            Write-Host "May chu nay chua cho phep: $($missing -join ', ')" -ForegroundColor Yellow
            Write-Host 'Link tu cac trang tren se bao loi ket noi. Tat cua so python cu roi chay lai file nay.' -ForegroundColor Yellow
        }
    } else {
        Write-Host 'Dang khoi dong may chu VietBrief...'
        $server = Start-Process -FilePath $py -ArgumentList 'server.py', '--port', $port -WorkingDirectory $root -PassThru -WindowStyle Minimized
        for ($i = 0; $i -lt 60 -and -not (Test-Server); $i++) { Start-Sleep -Seconds 1 }
        if (-not (Test-Server)) { throw 'May chu khong khoi dong duoc. Xem cua so "python" de biet loi.' }
    }

    $log = Join-Path $env:TEMP 'vietbrief-tunnel.log'
    Remove-Item $log -ErrorAction SilentlyContinue
    Write-Host 'Dang mo tunnel Cloudflare...'
    $tunnel = Start-Process -FilePath $cf -PassThru -WindowStyle Hidden -ArgumentList @(
        'tunnel', '--no-autoupdate', '--url', "http://127.0.0.1:$port", '--logfile', "`"$log`"")

    $url = $null
    for ($i = 0; $i -lt 60 -and -not $url; $i++) {
        Start-Sleep -Seconds 1
        if ($tunnel.HasExited) { throw 'cloudflared da dung bat thuong. Kiem tra ket noi mang.' }
        if (Test-Path $log) {
            $m = Select-String -Path $log -Pattern 'https://[a-z0-9-]+\.trycloudflare\.com' | Select-Object -First 1
            if ($m) { $url = $m.Matches[0].Value }
        }
    }
    if (-not $url) { throw "Khong lay duoc dia chi tunnel sau 60 giay. Xem log: $log" }

    # Wait until the tunnel actually reaches the server.
    for ($i = 0; $i -lt 30; $i++) {
        try { Invoke-WebRequest "$url/api/status" -UseBasicParsing -TimeoutSec 5 | Out-Null; break } catch { Start-Sleep -Seconds 2 }
    }

    $link = "$pagesUrl" + "?api=$url"
    $spaceLink = "$spaceUrl" + "?api=$url"
    Write-Host ''
    Write-Host 'Link dung mT5/ViT5 tren may nay:' -ForegroundColor Green
    Write-Host "  GitHub Pages:       $link" -ForegroundColor Cyan
    Write-Host "  Hugging Face Space: $spaceLink" -ForegroundColor Cyan
    Write-Host ''
    if ($Test) { Write-Output "LINK=$link"; Write-Output "SPACE_LINK=$spaceLink"; return }

    Set-Clipboard -Value "GitHub Pages: $link`r`nHugging Face Space: $spaceLink"
    Write-Host '(Da sao chep ca hai link vao clipboard va mo link GitHub Pages.)'
    Start-Process $link

    if (-not $NoPublish -and (Test-Gh)) {
        Write-Host ''
        Write-Host 'Dang cap nhat link thuong (khong can ?api=) tren GitHub Pages va Hugging Face Space...'
        if (Publish-ApiBase $url) {
            $published = $true
            Write-Host '  Cho dang lai trang (thuong 1-3 phut)...'
            foreach ($site in @($pagesUrl, $spaceUrl)) {
                if (Wait-Deployed $site $url) { Write-Host "  San sang: $site" -ForegroundColor Green }
                else { Write-Host "  Chua thay ban moi o $site sau 7 phut. Xem tab Actions tren GitHub." -ForegroundColor Yellow }
            }
            Write-Host '  Trinh duyet da mo trang trong 10 phut qua co the can tai lai (Ctrl+F5).'
        }
    }

    Write-Host ''
    Write-Host 'Giu cua so nay mo trong luc demo. Link chi chay khi may bat va cua so nay con mo.'
    Read-Host 'Nhan Enter de TAT tunnel va may chu' | Out-Null
} catch {
    Write-Host $_ -ForegroundColor Red
} finally {
    if ($published) {
        Write-Host 'Dang dua link thuong ve che do Trich xuat cau...'
        Publish-ApiBase '' | Out-Null
    }
    if ($tunnel -and -not $tunnel.HasExited) { Stop-Process -Id $tunnel.Id -Force -ErrorAction SilentlyContinue }
    if ($server -and -not $server.HasExited) { Stop-Process -Id $server.Id -Force -ErrorAction SilentlyContinue }
    if (-not $Test) { Write-Host 'Da tat tunnel va may chu do file nay mo.' }
}
