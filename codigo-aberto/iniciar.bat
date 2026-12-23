@echo off
cd /d "%~dp0"
title Comparsa
rem Caminho curto: o onnxruntime nao carrega se passar de 260 caracteres.
set "AMBIENTE=%USERPROFILE%\.tradutor-voz"
rem pronto.txt guarda a lista do que foi instalado: se ela mudar numa atualizacao, instala de novo.
fc /b requirements.txt "%AMBIENTE%\pronto.txt" >nul 2>&1 && goto abrir
echo Preparando o Comparsa. Na primeira vez, isso leva alguns minutos...
rem O pip fica pronto por ultimo: sem ele, a preparacao parou no meio.
if not exist "%AMBIENTE%\venv\Scripts\pip.exe" py -3.12 -m venv "%AMBIENTE%\venv" || goto erro
"%AMBIENTE%\venv\Scripts\python" -m pip install -q -r requirements.txt || goto erro
copy /y requirements.txt "%AMBIENTE%\pronto.txt" >nul || goto erro
:abrir
"%AMBIENTE%\venv\Scripts\python" servidor.py || goto erro
exit /b 0
:erro
echo.
echo O Comparsa parou por causa do erro acima.
echo Na primeira vez, confira se o Python 3.12 esta instalado e se ha internet.
pause
