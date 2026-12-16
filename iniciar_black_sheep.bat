@echo off
title Black Sheep Ranking Collector

cd /d "C:\Users\marti\Downloads\blacksheep_ranking_history_starter\blacksheep_ranking_history"

echo ==========================================
echo BLACK SHEEP - INICIO AUTOMATICO
echo ==========================================

echo.
echo Cargando configuracion de Neon...

if not exist ".env" (
    echo ERROR: No se encuentra el archivo .env
    pause
    exit /b 1
)

for /f "usebackq tokens=1,* delims==" %%A in (".env") do (
    if "%%A"=="DATABASE_URL" set "DATABASE_URL=%%B"
)

if not defined DATABASE_URL (
    echo ERROR: DATABASE_URL no esta configurada.
    pause
    exit /b 1
)

echo Conexion configurada correctamente.

echo.
echo Comprobando Chrome con depuracion remota...

curl -s http://127.0.0.1:9222/json/version >nul 2>&1
if errorlevel 1 (
    echo Iniciando Chrome...
    start "" "C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir="C:\VOOBLY_NILIZZ" https://blacksheep.voobly.com/teamratings
    timeout /t 15 /nobreak >nul
) else (
    echo Chrome ya esta disponible. Se reutilizara la sesion abierta.
)

echo.
echo Ejecutando recolector Neon...

python collector_neon.py
if errorlevel 1 (
    echo.
    echo ERROR: No se pudo guardar la captura.
    echo No se generaran imagenes.
    goto terminado
)

echo.
echo Captura guardada. Generando imagenes de las tablas...

python generar_imagenes_ranking.py
if errorlevel 1 (
    echo.
    echo ADVERTENCIA: La captura se guardo, pero no se pudieron generar las imagenes.
)

:terminado
echo.
echo ==========================================
echo PROCESO FINALIZADO
echo ==========================================

pause
