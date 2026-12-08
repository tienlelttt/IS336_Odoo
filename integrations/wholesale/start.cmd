@echo off
cd /d "%~dp0"
node connector.mjs
if errorlevel 1 pause
