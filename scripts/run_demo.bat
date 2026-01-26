@echo off
REM =============================================================================
REM DEMO FUNCIONAL - SISTEMA MULTI-AGENTE ADK DEACERO
REM =============================================================================

echo.
echo ================================================================
echo   DEMO FUNCIONAL - SISTEMA MULTI-AGENTE ADK DEACERO
echo ================================================================
echo.

:MENU
echo Seleccione una opcion:
echo.
echo   1. Levantar sistema (docker-compose up)
echo   2. Verificar estado (docker-compose ps)
echo   3. Ejecutar demo completa
echo   4. Solo health checks
echo   5. Solo procesamiento de documento
echo   6. Solo investigacion profunda
echo   7. Solo colaboracion entre agentes
echo   8. Ver logs en tiempo real
echo   9. Ver metricas
echo   10. Abrir dashboards (browser)
echo   11. Detener sistema
echo   0. Salir
echo.

set /p choice="Ingrese opcion: "

if "%choice%"=="1" goto START_SYSTEM
if "%choice%"=="2" goto CHECK_STATUS
if "%choice%"=="3" goto FULL_DEMO
if "%choice%"=="4" goto HEALTH_CHECK
if "%choice%"=="5" goto DOCUMENT_TEST
if "%choice%"=="6" goto RESEARCH_TEST
if "%choice%"=="7" goto COLLABORATION_TEST
if "%choice%"=="8" goto VIEW_LOGS
if "%choice%"=="9" goto VIEW_METRICS
if "%choice%"=="10" goto OPEN_DASHBOARDS
if "%choice%"=="11" goto STOP_SYSTEM
if "%choice%"=="0" goto END

echo Opcion invalida
goto MENU

:START_SYSTEM
echo.
echo Levantando sistema...
docker-compose up -d --build
echo.
echo Esperando 30 segundos para que los servicios inicien...
timeout /t 30
docker-compose ps
echo.
pause
goto MENU

:CHECK_STATUS
echo.
docker-compose ps
echo.
pause
goto MENU

:FULL_DEMO
echo.
python demo_funcional.py --all
echo.
pause
goto MENU

:HEALTH_CHECK
echo.
echo Verificando health checks...
echo.
curl -s http://localhost:8011/health
echo.
curl -s http://localhost:8012/health
echo.
curl -s http://localhost:8013/health
echo.
pause
goto MENU

:DOCUMENT_TEST
echo.
python demo_funcional.py --document
echo.
pause
goto MENU

:RESEARCH_TEST
echo.
python demo_funcional.py --research
echo.
pause
goto MENU

:COLLABORATION_TEST
echo.
python demo_funcional.py --collaboration
echo.
pause
goto MENU

:VIEW_LOGS
echo.
echo Mostrando logs (Ctrl+C para salir)...
docker-compose logs -f --tail=100
goto MENU

:VIEW_METRICS
echo.
python demo_funcional.py --metrics
echo.
pause
goto MENU

:OPEN_DASHBOARDS
echo.
echo Abriendo dashboards en el navegador...
start http://localhost:9091
start http://localhost:3005
start http://localhost:15673
echo.
echo Prometheus: http://localhost:9091
echo Grafana: http://localhost:3005 (admin/admin)
echo RabbitMQ: http://localhost:15673 (guest/guest)
echo.
pause
goto MENU

:STOP_SYSTEM
echo.
echo Deteniendo sistema...
docker-compose down
echo.
pause
goto MENU

:END
echo.
echo Adios!
exit /b
