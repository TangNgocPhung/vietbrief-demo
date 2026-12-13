@echo off
rem Mo may chu VietBrief + tunnel Cloudflare de GitHub Pages dung mT5/ViT5 tren may nay.
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\start-tunnel.ps1"
pause
