@echo off
setlocal
cd /d "%~dp0"
set "PY=python"
where py >nul 2>nul && set "PY=py -3"
if "%~1"=="" goto create
set "K=video"
if exist "%~1\." set "K=web"
for %%a in (.html .htm) do if /I "%~x1"=="%%a" set "K=web"
for %%a in (.apk .json) do if /I "%~x1"=="%%a" set "K=game"
for %%a in (.png .webp .jpg .jpeg .bmp .tif .tiff .gif) do if /I "%~x1"=="%%a" set "K=image"
%PY% qa.py %K% "%~f1" --out reports
goto finish
:create
set /p "NAME=New project folder name: "
if not defined NAME goto finish
%PY% qa.py init "%NAME%"
:finish
pause
