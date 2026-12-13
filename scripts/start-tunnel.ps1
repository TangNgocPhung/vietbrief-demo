# Starts the VietBrief server (with CORS for GitHub Pages) and a Cloudflare quick tunnel,
# then prints / copies / opens the GitHub Pages link that uses this machine's mT5/ViT5.
# -Test: exit right after the link is ready and stop what this script started.
param([switch]$Test)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$port = 8765
$pagesUrl = 'https://tangngocphung.github.io/vietbrief-demo/'
$env:CORS_ALLOW_ORIGINS = 'https://tangngocphung.github.io'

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

function Test-Server {
    try {
        Invoke-WebRequest "http://127.0.0.1:$port/api/status" -UseBasicParsing -TimeoutSec 2 | Out-Null
        return $true
    } catch { return $false }
}

$server = $null
$tunnel = $null
try {
    if (Test-Server) {
        Write-Host "May chu da chay san o cong $port, dung lai may chu do." -ForegroundColor Yellow
        Write-Host 'Neu GitHub Pages bao loi ket noi, tat may chu cu roi chay lai file nay (can CORS cho github.io).' -ForegroundColor Yellow
    } else {
        Write-Host 'Dang khoi dong may chu VietBrief...'
        $server = Start-Process -FilePath $py -ArgumentList 'server.py' -WorkingDirectory $root -PassThru -WindowStyle Minimized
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
    Write-Host ''
    Write-Host 'Link GitHub Pages dung mT5/ViT5 tren may nay:' -ForegroundColor Green
    Write-Host "  $link" -ForegroundColor Cyan
    Write-Host ''
    if ($Test) { Write-Output "LINK=$link"; return }

    Set-Clipboard -Value $link
    Write-Host '(Da sao chep link vao clipboard va mo trinh duyet.)'
    Start-Process $link
    Write-Host ''
    Write-Host 'Giu cua so nay mo trong luc demo. Link chi chay khi may bat va cua so nay con mo.'
    Read-Host 'Nhan Enter de TAT tunnel va may chu' | Out-Null
} catch {
    Write-Host $_ -ForegroundColor Red
} finally {
    if ($tunnel -and -not $tunnel.HasExited) { Stop-Process -Id $tunnel.Id -Force -ErrorAction SilentlyContinue }
    if ($server -and -not $server.HasExited) { Stop-Process -Id $server.Id -Force -ErrorAction SilentlyContinue }
    if (-not $Test) { Write-Host 'Da tat tunnel va may chu do file nay mo.' }
}
